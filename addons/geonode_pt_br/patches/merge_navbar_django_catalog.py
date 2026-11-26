#!/usr/bin/env python3
"""Merge the PT-BR navbar messages into GeoNode's Django gettext catalog."""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path


def merge_catalog(locale_dir: Path) -> None:
    source = Path(__file__).with_name("navbar-django.pt-BR.po")
    target_po = locale_dir / "django.po"
    target_mo = locale_dir / "django.mo"

    if not source.is_file() or not target_po.is_file():
        raise SystemExit("falha: fragmento ou catálogo Django PT-BR não encontrado")

    with tempfile.NamedTemporaryFile(
        prefix="django-navbar-", suffix=".po", dir=locale_dir, delete=False
    ) as temporary:
        merged_po = Path(temporary.name)

    try:
        subprocess.run(
            [
                "msgcat",
                "--use-first",
                "--no-location",
                "--output-file",
                str(merged_po),
                str(source),
                str(target_po),
            ],
            check=True,
        )
        subprocess.run(
            ["msgfmt", "--check", "--output-file", str(target_mo), str(merged_po)],
            check=True,
        )
        merged_po.replace(target_po)
    finally:
        merged_po.unlink(missing_ok=True)

    print(f"OK: catálogo Django do cabeçalho corrigido: {target_mo}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("locale_dir", type=Path)
    args = parser.parse_args()
    merge_catalog(args.locale_dir)


if __name__ == "__main__":
    main()
