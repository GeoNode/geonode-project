#!/usr/bin/env python3
"""Instala e valida os catálogos PT-BR do projeto GeoNode."""

from __future__ import annotations

import argparse
import ast
import json
import shutil
import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SETTINGS_FILE = PROJECT_ROOT / "src" / "geonode_project" / "settings.py"
ENV_FILE = PROJECT_ROOT / ".env"
TARGET_LOCALE = (
    PROJECT_ROOT / "src" / "geonode_project" / "locale" / "pt_BR" / "LC_MESSAGES"
)
DEFAULT_SOURCE = (
    PROJECT_ROOT
    / "addons"
    / "geonode_pt_br"
    / "django"
    / "geonode"
    / "locale"
    / "pt_BR"
    / "LC_MESSAGES"
)
CATALOGS = ("django.po", "django.mo", "djangojs.po", "djangojs.mo")
LANGUAGE_CODE = "pt"
LANGUAGES = (
    ("en-us", "English"),
    ("pt-br", "Português (Brasil)"),
    ("it-it", "Italiano"),
    ("de-de", "Deutsch"),
    ("es-es", "Español"),
)
LANGUAGES_ENV = repr(LANGUAGES)


def replace_env_value(lines: list[str], key: str, value: str) -> list[str]:
    replacement = f"{key}={value}"
    output: list[str] = []
    replaced = False
    for line in lines:
        candidate = line.lstrip("# ")
        if candidate.startswith(f"{key}="):
            if not replaced:
                output.append(replacement)
                replaced = True
            continue
        output.append(line)
    if not replaced:
        output.append(replacement)
    return output


def update_env() -> None:
    if not ENV_FILE.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {ENV_FILE}")
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    lines = replace_env_value(lines, "LANGUAGE_CODE", LANGUAGE_CODE)
    lines = replace_env_value(lines, "LANGUAGES", LANGUAGES_ENV)
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[OK] Ambiente atualizado: {ENV_FILE}")


def copy_catalogs(source: Path) -> None:
    for filename in CATALOGS:
        if not (source / filename).is_file():
            raise FileNotFoundError(f"Catálogo fonte não encontrado: {source / filename}")
    TARGET_LOCALE.mkdir(parents=True, exist_ok=True)
    for filename in CATALOGS:
        origin = source / filename
        destination = TARGET_LOCALE / filename
        if origin.resolve() != destination.resolve():
            shutil.copy2(origin, destination)
        print(f"[OK] Catálogo disponível: {destination.relative_to(PROJECT_ROOT)}")


def compile_catalogs(locale: Path) -> None:
    msgfmt = shutil.which("msgfmt")
    if not msgfmt:
        raise RuntimeError("msgfmt não encontrado; instale o pacote gettext")
    for domain in ("django", "djangojs"):
        source = locale / f"{domain}.po"
        target = locale / f"{domain}.mo"
        subprocess.run(
            [msgfmt, "--check", "-o", str(target), str(source)],
            check=True,
        )
        print(f"[OK] Catálogo compilado: {target.relative_to(PROJECT_ROOT)}")


def validate_settings() -> None:
    text = SETTINGS_FILE.read_text(encoding="utf-8")
    required = {
        "LANGUAGE_CODE interno pt": 'os.getenv("LANGUAGE_CODE", "pt")',
        "catálogo local": "LOCALE_PATHS =",
        "idiomas do perfil": "PROFILE_LANGUAGE_CHOICES =",
        "opção pt-br": "('pt-br','Português (Brasil)')",
    }
    missing = [description for description, snippet in required.items() if snippet not in text]
    if missing:
        raise RuntimeError("Configuração ausente em settings.py: " + ", ".join(missing))


def validate_env() -> None:
    if not ENV_FILE.exists():
        return
    values: dict[str, str] = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    if values.get("LANGUAGE_CODE") != LANGUAGE_CODE:
        raise RuntimeError(".env deve conter LANGUAGE_CODE=pt")
    configured = ast.literal_eval(values.get("LANGUAGES", "()"))
    if configured != LANGUAGES:
        raise RuntimeError(f"LANGUAGES divergente no .env: {configured!r}")


def validate_assets() -> None:
    for locale in (TARGET_LOCALE, DEFAULT_SOURCE):
        for filename in CATALOGS:
            path = locale / filename
            if not path.is_file() or path.stat().st_size == 0:
                raise RuntimeError(f"Catálogo ausente ou vazio: {path}")
    for root in (
        PROJECT_ROOT / "src" / "geonode_project" / "static" / "mapstore",
        PROJECT_ROOT / "addons" / "geonode_pt_br" / "mapstore" / "static" / "mapstore",
    ):
        for catalog in ("gn-translations", "ms-translations"):
            path = root / catalog / "data.pt-BR.json"
            with path.open(encoding="utf-8") as stream:
                data = json.load(stream)
            if data.get("locale") != "pt-BR" or not data.get("messages"):
                raise RuntimeError(f"Catálogo PT-BR inválido: {path}")


def validate() -> None:
    validate_settings()
    validate_env()
    validate_assets()
    print("[OK] Configuração, catálogos gettext e JSONs PT-BR validados")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        help="Importa explicitamente um diretório LC_MESSAGES para o catálogo local",
    )
    parser.add_argument(
        "--update-env",
        action="store_true",
        help="Atualiza LANGUAGE_CODE e LANGUAGES no .env",
    )
    parser.add_argument(
        "--compile",
        action="store_true",
        help="Recompila os arquivos .mo com msgfmt",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Apenas valida a instalação atual",
    )
    args = parser.parse_args()
    if args.check_only and (args.source or args.compile or args.update_env):
        parser.error("--check-only deve ser usado separadamente")
    return args


def main() -> None:
    args = parse_args()
    if not args.check_only:
        if args.source:
            copy_catalogs(args.source.resolve())
        if args.compile:
            compile_catalogs(TARGET_LOCALE)
            compile_catalogs(DEFAULT_SOURCE)
        if args.update_env:
            update_env()
    validate()
    if not args.check_only:
        print("[INFO] Para publicar: docker compose build django && docker compose up -d --no-build django celery")


if __name__ == "__main__":
    main()
