#!/usr/bin/env python3
"""Validate JSON syntax and placeholder parity in MapStore translations."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

# ICU plural/select labels such as ``{Red}`` are literal text, not
# placeholders. Application variables are conventionally lowercase.
TOKEN = re.compile(
    r"https?://[^\s<>\"']+|%\([^)]*\)[#0 +\-\d.]*(?:[diouxXeEfFgGcrs])|%(?:[#0+\-\d.]*)[diouxXeEfFgGcrs]|\{[a-z_][\w.-]*\}"
)


def flatten(value: object, prefix: str = "") -> dict[str, str]:
    if isinstance(value, dict):
        result: dict[str, str] = {}
        for key, child in value.items():
            result.update(flatten(child, f"{prefix}.{key}" if prefix else key))
        return result
    return {prefix: value} if isinstance(value, str) else {}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("english", type=Path)
    parser.add_argument("portuguese", type=Path)
    args = parser.parse_args()
    english = flatten(json.loads(args.english.read_text(encoding="utf-8")))
    portuguese = flatten(json.loads(args.portuguese.read_text(encoding="utf-8")))
    missing = sorted(set(english) - set(portuguese))
    mismatch = [
        key for key in english.keys() & portuguese.keys()
        if sorted(TOKEN.findall(english[key])) != sorted(TOKEN.findall(portuguese[key]))
    ]
    if missing or mismatch:
        raise SystemExit(f"falha: {len(missing)} chaves ausentes; {len(mismatch)} placeholders divergentes")
    print(f"OK: {len(english)} chaves e placeholders compatíveis")


if __name__ == "__main__":
    main()
