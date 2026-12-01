#!/usr/bin/env python3
"""Create review-only pt-BR gettext or JSON drafts with DeepL.

The script never edits its input and never removes gettext fuzzy flags. Set
DEEPL_API_KEY in the environment; do not pass keys on the command line.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

from i18n_common import dump_json, flatten_json, get_json_path, load_json, parse_po, replace_msgstr, set_json_path


TOKEN = re.compile(r'https?://[^\s<>"\']+|%\([^)]+\)[#0 +\-]*\d*(?:\.\d+)?[diouxXeEfFgGcrs]|%(?:[#0 +\-]*\d*(?:\.\d+)?[diouxXeEfFgGcrs])|\{[A-Za-z_][\w.-]*\}')
COMPLEX = re.compile(r'<[^>]+>|\{[^{}]+,\s*(?:plural|select|selectordinal)\s*,', re.IGNORECASE)


def protect(text: str) -> tuple[str, list[str], bool]:
    tokens: list[str] = []

    def replace(match: re.Match[str]) -> str:
        tokens.append(match.group(0))
        return f'[[GN_TOKEN_{len(tokens) - 1}]]'

    return TOKEN.sub(replace, text), tokens, bool(COMPLEX.search(text))


def restore(text: str, tokens: list[str]) -> tuple[str | None, str | None]:
    for index, token in enumerate(tokens):
        marker = f'[[GN_TOKEN_{index}]]'
        if text.count(marker) != 1:
            return None, f'token {marker} was altered or duplicated by DeepL'
        text = text.replace(marker, token)
    if '[[GN_TOKEN_' in text:
        return None, 'unexpected protected token in DeepL result'
    return text, None


def deepl(text: str, api_key: str, endpoint: str) -> str:
    data = json.dumps({
        'text': [text],
        'target_lang': 'PT-BR',
        'source_lang': 'EN',
        'preserve_formatting': True,
    }).encode('utf-8')
    request = urllib.request.Request(
        endpoint,
        data=data,
        headers={'Authorization': f'DeepL-Auth-Key {api_key}', 'Content-Type': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = json.loads(response.read().decode('utf-8'))
    try:
        return payload['translations'][0]['text']
    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError(f'Resposta DeepL inesperada: {payload!r}') from error


def translate_one(text: str, api_key: str, endpoint: str) -> tuple[str | None, list[str]]:
    protected, tokens, complex_format = protect(text)
    warnings: list[str] = ['HTML/ICU complexo: revisão manual obrigatória'] if complex_format else []
    try:
        translated = deepl(protected, api_key, endpoint)
    except Exception as error:  # report and continue rather than publish partial output
        return None, [f'erro DeepL: {error}']
    restored, error = restore(translated, tokens)
    if error:
        return None, [error]
    return restored, warnings


def translate_po(source: Path, output: Path, report_path: Path, api_key: str, endpoint: str) -> None:
    entries = parse_po(source)
    revised: list[str] = []
    report: list[dict] = []
    for entry in entries:
        raw = entry.raw
        if not entry.msgid or entry.obsolete or 'fuzzy' in entry.flags or any(entry.msgstr.values()):
            revised.append(raw)
            continue
        translations: dict[int, str] = {}
        source_forms = [entry.msgid] + ([entry.msgid_plural] if entry.msgid_plural is not None else [])
        warnings: list[str] = []
        for index, source_form in enumerate(source_forms):
            translated, notes = translate_one(source_form, api_key, endpoint)
            warnings.extend(notes)
            if translated is None:
                report.append({'msgid': entry.msgid, 'line': entry.line, 'status': 'failed', 'notes': warnings})
                translations = {}
                break
            translations[index] = translated
            time.sleep(0.05)
        if translations:
            raw = replace_msgstr(raw, translations)
            report.append({'msgid': entry.msgid, 'line': entry.line, 'status': 'draft_requires_review', 'notes': warnings})
        revised.append(raw)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text('\n\n'.join(revised) + '\n', encoding='utf-8')
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def translate_json(source_en: Path, target_ptbr: Path, output: Path, report_path: Path, api_key: str, endpoint: str, include_identical: bool) -> None:
    english, portuguese = load_json(source_en), load_json(target_ptbr)
    report: list[dict] = []
    for dotted, english_text in flatten_json(english).items():
        current = get_json_path(portuguese, dotted)
        pending = current is None or not current.strip() or (include_identical and current == english_text)
        if not pending:
            continue
        translated, notes = translate_one(english_text, api_key, endpoint)
        if translated is None:
            report.append({'key': dotted, 'status': 'failed', 'notes': notes})
            continue
        set_json_path(portuguese, dotted, translated)
        report.append({'key': dotted, 'status': 'draft_requires_review', 'notes': notes})
        time.sleep(0.05)
    output.parent.mkdir(parents=True, exist_ok=True)
    dump_json(output, portuguese)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=('po', 'json'))
    parser.add_argument('--source', type=Path, required=True, help='PO input, or English MapStore JSON input')
    parser.add_argument('--target', type=Path, help='Existing pt-BR JSON input; required for kind=json')
    parser.add_argument('--output', type=Path, required=True, help='New draft file; input is never modified')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--endpoint', default='https://api-free.deepl.com/v2/translate', help='Use api.deepl.com for a paid DeepL key')
    parser.add_argument('--include-identical', action='store_true', help='For JSON only, draft values identical to English')
    args = parser.parse_args()
    if args.kind == 'json' and not args.target:
        parser.error('--target é obrigatório para kind=json')
    inputs = {path.resolve() for path in (args.source, args.target) if path}
    outputs = {args.output.resolve(), args.report.resolve()}
    if len(outputs) != 2 or inputs & outputs:
        parser.error('Rascunho e relatório devem usar caminhos distintos dos arquivos de entrada')
    api_key = os.environ.get('DEEPL_API_KEY')
    if not api_key:
        sys.exit('DEEPL_API_KEY não definida. Exporte a chave antes de executar; não a grave em arquivos.')
    if args.kind == 'po':
        translate_po(args.source, args.output, args.report, api_key, args.endpoint)
    else:
        translate_json(args.source, args.target, args.output, args.report, api_key, args.endpoint, args.include_identical)
    print(f'Rascunho criado: {args.output}\nRelatório de revisão: {args.report}')


if __name__ == '__main__':
    main()
