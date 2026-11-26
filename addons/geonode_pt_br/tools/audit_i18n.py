#!/usr/bin/env python3
"""Audit untranslated GeoNode PO files and MapStore locale JSON files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from i18n_common import flatten_json, load_json, parse_po


DEFAULT_ALLOWED = {"GeoNode", "GeoServer", "MapStore", "WMS", "WFS", "WMTS", "URL", "JSON", "HTML", "CSV", "PDF", "PNG", "JPEG", "SVG", "API"}


def audit_po(path: Path) -> dict:
    entries = parse_po(path)
    active = [entry for entry in entries if entry.msgid and not entry.obsolete]
    return {
        "file": str(path),
        "messages": len(active),
        "empty": [{"msgid": e.msgid, "line": e.line} for e in active if not any(e.msgstr.values())],
        "fuzzy": [{"msgid": e.msgid, "line": e.line} for e in active if "fuzzy" in e.flags],
        "obsolete": [{"msgid": e.msgid, "line": e.line} for e in entries if e.obsolete],
    }


def audit_json(source: Path, target: Path, allowed: set[str]) -> dict:
    source_flat, target_flat = flatten_json(load_json(source)), flatten_json(load_json(target))
    missing = sorted(set(source_flat) - set(target_flat))
    extra = sorted(set(target_flat) - set(source_flat))
    empty = sorted(key for key in source_flat if key in target_flat and not target_flat[key].strip())
    identical = sorted(key for key in source_flat if key in target_flat and source_flat[key] == target_flat[key] and source_flat[key] not in allowed)
    return {"source": str(source), "target": str(target), "source_messages": len(source_flat), "target_messages": len(target_flat), "missing": missing, "extra": extra, "empty": empty, "identical_to_english": identical}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--django-po', type=Path, required=True)
    parser.add_argument('--djangojs-po', type=Path, required=True)
    parser.add_argument('--gn-en', type=Path, required=True)
    parser.add_argument('--gn-ptbr', type=Path, required=True)
    parser.add_argument('--ms-en', type=Path, required=True)
    parser.add_argument('--ms-ptbr', type=Path, required=True)
    parser.add_argument('--allow-identical', type=Path, help='JSON array of technical terms allowed to equal English')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    allowed = DEFAULT_ALLOWED | (set(json.loads(args.allow_identical.read_text(encoding='utf-8'))) if args.allow_identical else set())
    report = {"django": audit_po(args.django_po), "djangojs": audit_po(args.djangojs_po), "mapstore_geonode": audit_json(args.gn_en, args.gn_ptbr, allowed), "mapstore_core": audit_json(args.ms_en, args.ms_ptbr, allowed)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Relatório criado: {args.output}')
    for name in ('django', 'djangojs'):
        print(f"{name}: {len(report[name]['empty'])} vazias; {len(report[name]['fuzzy'])} fuzzy; {len(report[name]['obsolete'])} obsoletas")
    for name in ('mapstore_geonode', 'mapstore_core'):
        item = report[name]
        print(f"{name}: {len(item['missing'])} ausentes; {len(item['empty'])} vazias; {len(item['identical_to_english'])} iguais ao inglês")


if __name__ == '__main__':
    main()
