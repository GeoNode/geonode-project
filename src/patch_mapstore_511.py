#!/usr/bin/env python3
"""Apply the PT-BR bundle changes to the MapStore 5.1.1 wheel."""
import argparse
import hashlib
import re
from pathlib import Path
import sys


DETAILS_DATE = (
    'type:"date",format:"YYYY-MM-DD HH:mm",labelId:"{getDateTypeLabelId',
    'type:"date",format:"LLL",labelId:"{getDateTypeLabelId',
)
PLUGIN_ID = re.compile(r'(\d+):"plugins/resource-details-plugin"')
CHUNK_LOADER = re.compile(
    r'(\[e\]\|\|e\)\+"\."\+[A-Za-z_$][\w$]*\.h\(\)\+"\.chunk\.js")'
    r'(?:\+\(e===\d+\?"\?ptbr=[0-9a-f]{12}":""\))?'
)


def replace_once(text, old, new, path):
    if text.count(old) == 1:
        return text.replace(old, new)
    if text.count(new) == 1:
        return text
    raise SystemExit(f"falha: assinatura ausente ou duplicada em {path.name}: {old}")


def patch_mapstore(package_root, entrypoint_replacements):
    mapstore = package_root / "static" / "mapstore"
    dist = mapstore / "dist" / "js"
    plugins = list((dist / "plugins").glob("resource-details-plugin.*.chunk.js"))
    if len(plugins) != 1:
        raise SystemExit(f"falha: esperado 1 plugin de propriedades, encontrados {len(plugins)}")
    plugin = plugins[0]
    plugin_text = replace_once(plugin.read_text(encoding="utf-8"), *DETAILS_DATE, plugin)

    digest = hashlib.sha256(plugin_text.encode("utf-8"))
    for _, new in entrypoint_replacements:
        digest.update(new.encode("utf-8"))
    digest.update((mapstore / "gn-translations" / "data.pt-BR.json").read_bytes())
    suffix = f"ptbr={digest.hexdigest()[:12]}"

    entrypoints = sorted(dist.glob("gn-*.js"))
    if not entrypoints:
        raise SystemExit("falha: nenhum ponto de entrada do MapStore encontrado")

    updates = {plugin: plugin_text}
    for entrypoint in entrypoints:
        text = entrypoint.read_text(encoding="utf-8")
        for old, new in entrypoint_replacements:
            text = replace_once(text, old, new, entrypoint)

        plugin_ids = PLUGIN_ID.findall(text)
        if len(plugin_ids) != 1:
            raise SystemExit(f"falha: ID do plugin ausente ou duplicado em {entrypoint.name}")
        versioned = f'+(e==={plugin_ids[0]}?"?{suffix}":"")'
        text, count = CHUNK_LOADER.subn(lambda match: match[1] + versioned, text)
        if count != 1:
            raise SystemExit(f"falha: encontrado(s) {count} carregador(es) em {entrypoint.name}")
        updates[entrypoint] = text

    version_file = mapstore / "version.txt"
    base_version = version_file.read_text(encoding="utf-8").strip().split("&ptbr=", 1)[0]
    updates[version_file] = f"{base_version}&{suffix}"
    for path, text in updates.items():
        path.write_text(text, encoding="utf-8")
    print(f"OK: plugin de propriedades corrigido: {plugin.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package_root", type=Path)
    parser.add_argument("patches_dir", type=Path)
    args = parser.parse_args()

    sys.path.insert(0, str(args.patches_dir.resolve()))
    from patch_resource_details_bundle import ENTRYPOINT_REPLACEMENTS

    patch_mapstore(args.package_root, ENTRYPOINT_REPLACEMENTS)


if __name__ == "__main__":
    main()
