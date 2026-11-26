#!/usr/bin/env python3
"""Install the PT-BR overlay without overwriting deployment configuration."""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def copy_tree(source: Path, destination: Path, dry_run: bool) -> None:
    for item in source.rglob("*"):
        if not item.is_file() or item.name.endswith("~"):
            continue
        target = destination / item.relative_to(source)
        print(f"{item} -> {target}")
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--series", choices=("5.1.x",), default="5.1.x")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    addon = Path(__file__).resolve().parents[1]
    django = addon / "django" / "geonode" / "locale" / "pt_BR"
    mapstore = addon / "mapstore" / "static" / "mapstore"
    client = args.project_root / "geonode_mapstore_client"
    geonode = args.project_root / "geonode"

    copy_tree(django, geonode / "locale" / "pt_BR", args.dry_run)
    copy_tree(mapstore, client / "static" / "mapstore", args.dry_run)
    print("Não alterado: .env, settings.py e arquivos de build/static/dist.")
    print("Aplique a configuração documentada e execute collectstatic/build após revisar.")


if __name__ == "__main__":
    main()
