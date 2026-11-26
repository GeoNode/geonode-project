"""Small dependency-free helpers for auditing GeoNode gettext and MapStore JSON."""
from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class PoEntry:
    raw: str
    msgid: str
    msgid_plural: str | None
    msgstr: dict[int, str]
    flags: set[str]
    obsolete: bool
    line: int


_FIELD = re.compile(r'^(msgid_plural|msgid|msgstr(?:\[(\d+)\])?)\s+(".*")$')


def _quoted(lines: list[str], start: int) -> tuple[str, int]:
    match = _FIELD.match(lines[start])
    if not match:
        raise ValueError(f"Campo PO inválido: {lines[start]!r}")
    values = [ast.literal_eval(match.group(3))]
    index = start + 1
    while index < len(lines) and lines[index].startswith('"'):
        values.append(ast.literal_eval(lines[index]))
        index += 1
    return ''.join(values), index


def parse_po(path: Path) -> list[PoEntry]:
    """Parse the gettext fields needed here while retaining every raw entry."""
    text = path.read_text(encoding='utf-8')
    entries: list[PoEntry] = []
    cursor = 0
    for block in re.split(r'\n\s*\n', text):
        lines = block.splitlines()
        if not lines:
            cursor += len(block) + 1
            continue
        # Obsolete entries keep their PO syntax after a '#~ ' prefix. Parse a
        # normalized view for reporting while preserving the original raw text.
        parse_lines = [line[3:] if line.startswith('#~ ') else line for line in lines]
        msgid = None
        msgid_plural = None
        msgstr: dict[int, str] = {}
        flags: set[str] = set()
        obsolete = any(line.startswith('#~') for line in lines)
        index = 0
        while index < len(parse_lines):
            line = parse_lines[index]
            if line.startswith('#,'):
                flags.update(part.strip() for part in line[2:].split(','))
            match = _FIELD.match(line)
            if not match:
                index += 1
                continue
            value, index = _quoted(parse_lines, index)
            field, plural_index = match.group(1), match.group(2)
            if field == 'msgid':
                msgid = value
            elif field == 'msgid_plural':
                msgid_plural = value
            elif field.startswith('msgstr'):
                msgstr[int(plural_index or 0)] = value
        if msgid is not None:
            entries.append(PoEntry(block, msgid, msgid_plural, msgstr, flags, obsolete, cursor + 1))
        cursor += len(block) + 2
    return entries


def po_quote(value: str) -> list[str]:
    escaped = value.replace('\\', '\\\\').replace('"', '\\"').replace('\t', '\\t').replace('\r', '\\r')
    if '\n' not in escaped:
        return [f'"{escaped}"']
    parts = escaped.split('\n')
    return ['""'] + [f'"{part}\\n"' for part in parts[:-1]] + ([f'"{parts[-1]}"'] if parts[-1] else [])


def replace_msgstr(raw: str, translations: dict[int, str]) -> str:
    """Replace only msgstr fields in an entry, preserving comments and source text."""
    lines = raw.splitlines()
    output: list[str] = []
    index = 0
    while index < len(lines):
        match = _FIELD.match(lines[index])
        if match and match.group(1).startswith('msgstr'):
            field, plural_index = match.group(1), int(match.group(2) or 0)
            output.append(f'{field} {po_quote(translations.get(plural_index, ""))[0]}')
            output.extend(po_quote(translations.get(plural_index, ""))[1:])
            index += 1
            while index < len(lines) and lines[index].startswith('"'):
                index += 1
            continue
        output.append(lines[index])
        index += 1
    return '\n'.join(output)


def flatten_json(value: Any, prefix: str = '') -> dict[str, str]:
    result: dict[str, str] = {}
    if isinstance(value, dict):
        for key, nested in value.items():
            result.update(flatten_json(nested, f'{prefix}.{key}' if prefix else key))
    elif isinstance(value, str):
        result[prefix] = value
    return result


def get_json_path(value: dict[str, Any], dotted: str) -> Any:
    current: Any = value
    for segment in dotted.split('.'):
        if not isinstance(current, dict) or segment not in current:
            return None
        current = current[segment]
    return current


def set_json_path(value: dict[str, Any], dotted: str, replacement: str) -> None:
    parts = dotted.split('.')
    current: dict[str, Any] = value
    for segment in parts[:-1]:
        current = current.setdefault(segment, {})
    current[parts[-1]] = replacement


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8'))


def dump_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
