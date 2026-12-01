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
PORTUGUESE = r'/^pt(?:-|$)/i'
SHORT_DATE = 'DD/MM/YYYY'
DATE_TIME = f'{SHORT_DATE} HH:mm'
DEFAULT_SELECT = '"queryform.comboField.default_placeholder"'
DETAILS_REPLACEMENTS = (
    (
        'null!=F&&F.abstract?o().createElement(d.A,{className:"ms-text _padding-sm",'
        'html:null==F?void 0:F.abstract}):null',
        r'null!=F&&F.abstract?/^(?:<p>\s*)?No abstract provided(?:\s*<\/p>)?$/.test(F.abstract.trim())'
        '?o().createElement("div",{className:"ms-text _padding-sm"},'
        'o().createElement(p.A,{msgId:"gnviewer.noAbstractProvided",defaultMessage:"No abstract provided"}))'
        ':o().createElement(d.A,{className:"ms-text _padding-sm",html:F.abstract}):null',
    ),
    (
        'V()(F.date).format("MMMM Do YYYY")',
        f'V()(F.date).format({PORTUGUESE}.test(V().locale())?"{SHORT_DATE}":"MMMM Do YYYY")',
    ),
)
ENTRYPOINT_LOCALIZATION = (
    ('placeholder:u.placeholderId,', f'placeholder:u.placeholderId||{DEFAULT_SELECT},'),
    (
        'a=e.format||"MMMM Do YYYY"',
        'a=gnResourceDateFormat(e.format)',
    ),
    (
        'c()(t).format(e.format||"MMMM Do YYYY")',
        'c()(t).format(gnResourceDateFormat(e.format))',
    ),
    (
        'var F={tab:function(e){var t=e.fields',
        f'function gnResourceDateFormat(e){{return {PORTUGUESE}.test(c().locale())'
        f'?({{"YYYY-MM-DD HH:mm":"{DATE_TIME}",LLL:"{DATE_TIME}"}}[e]||e||"{SHORT_DATE}")'
        ':e||"MMMM Do YYYY"}var F = {tab:function(e){var t=e.fields',
    ),
    (
        '"date"===f.type&&f.format&&v.value?a()(v.value).format(f.format):v.label',
        f'"date"===f.type&&v.value?{PORTUGUESE}.test(a().locale())'
        f'?a()(v.value).format(f.format==="MMM Do YY, h:mm:ss a"?"{DATE_TIME}:ss":f.format||"{SHORT_DATE}")'
        ':f.format?a()(v.value).format(f.format):v.label:v.label',
    ),
    (
        'time:!1,onChange:function(e){u(H({},l,h(e,"T00:00:00")))',
        'time:!1,format:gnDateFilterFormat,editFormat:gnDateFilterFormat,'
        'parse:gnDateFilterParse,onChange:function(e){u(H({},l,h(e,"T00:00:00")))',
    ),
    (
        'time:!1,onChange:function(e){u(H({},c,h(e,"T23:59:59")))',
        'time:!1,format:gnDateFilterFormat,editFormat:gnDateFilterFormat,'
        'parse:gnDateFilterParse,onChange:function(e){u(H({},c,h(e,"T23:59:59")))',
    ),
)
HEADER_ABSTRACT = 'className:"ms-text _padding-sm",html:null==F?void 0:F.abstract'
FILTER_DATE_MOMENT = re.compile(
    r'function h\(e,t\)\{var r=([\w$]+)\(\)\(e\);return r.isValid\(\)\?""\.concat'
    r'\(r.format\("YYYY-MM-DD"\)\)\.concat\(t\):null\}'
)
EDITOR_DATE_MOMENT = re.compile(
    r'time:!1,calendar:!0,value:s,onChange:function\(e\)\{var t=([\w$]+)\(\)'
)
PLUGIN_ID = re.compile(r'(\d+):"plugins/resource-details-plugin"')
CHUNK_LOADER = re.compile(
    r'(\[e\]\|\|e\)\+"\."\+[A-Za-z_$][\w$]*\.h\(\)\+"\.chunk\.js")'
    r'(?:\+\((?:e===\d+|\[\d+,\d+\]\.includes\(e\))\?"\?ptbr=[0-9a-f]{12}":""\))?'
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

    entrypoints = sorted(dist.glob("gn-*.js"))
    if not entrypoints:
        raise SystemExit("falha: nenhum ponto de entrada do MapStore encontrado")

    details = []
    for path in dist.glob("*.chunk.js"):
        text = path.read_text(encoding="utf-8")
        if HEADER_ABSTRACT in text or 'defaultMessage:"No abstract provided"' in text:
            details.append((path, text))
    if len(details) != 1:
        raise SystemExit(f"falha: esperado 1 bundle do painel, encontrados {len(details)}")
    panel, panel_text = details[0]
    for old, new in DETAILS_REPLACEMENTS:
        panel_text = replace_once(panel_text, old, new, panel)

    updates = {plugin: plugin_text, panel: panel_text}
    for entrypoint in entrypoints:
        text = entrypoint.read_text(encoding="utf-8")
        for old, new in (*entrypoint_replacements, *ENTRYPOINT_LOCALIZATION):
            text = replace_once(text, old, new, entrypoint)
        if entrypoint.name in ("gn-catalogue.js", "gn-components.js", "gn-map.js"):
            text = replace_once(text, 'placeholder:P,onChange',
                                f'placeholder:P||{DEFAULT_SELECT},onChange', entrypoint)

        matches = list(FILTER_DATE_MOMENT.finditer(text))
        if len(matches) != 1:
            raise SystemExit(f"falha: formatador de filtro ausente ou duplicado em {entrypoint.name}")
        match = matches[0]
        date_options = (
            f'var gnDateFilterFormat={PORTUGUESE}.test({match[1]}().locale())?'
            f'"{SHORT_DATE}":void 0,gnDateFilterParse=gnDateFilterFormat?function(e){{'
            f'var t={match[1]}()(e,gnDateFilterFormat,!0);return t.isValid()?t.toDate():null'
            '}:void 0;'
        )
        if date_options not in text:
            text = text[:match.start()] + date_options + text[match.start():]

        # Change the displayed format while keeping the field's configured serialization.
        matches = list(EDITOR_DATE_MOMENT.finditer(text))
        if len(matches) != 1:
            raise SystemExit(f"falha: formatador do editor ausente ou duplicado em {entrypoint.name}")
        match = matches[0]
        is_portuguese = f'{PORTUGUESE}.test({match[1]}().locale())'
        text = replace_once(
            text, "format:i," + match[0],
            f'format:{is_portuguese}?"{SHORT_DATE}":i,'
            f'editFormat:{is_portuguese}?"{SHORT_DATE}":void 0,'
            f'parse:{is_portuguese}?function(e){{var t={match[1]}()(e,"{SHORT_DATE}",!0);'
            'return t.isValid()?t.toDate():null}:void 0,' + match[0],
            entrypoint,
        )

        # Strip the previous cache suffix before hashing so reapplying is stable.
        text, count = CHUNK_LOADER.subn(r'\1', text)
        if count != 1:
            raise SystemExit(f"falha: encontrado(s) {count} carregador(es) em {entrypoint.name}")
        updates[entrypoint] = text

    digest = hashlib.sha256()
    for text in updates.values():
        digest.update(text.encode("utf-8"))
    for name in ("gn-translations", "ms-translations"):
        digest.update((mapstore / name / "data.pt-BR.json").read_bytes())
    suffix = f"ptbr={digest.hexdigest()[:12]}"
    panel_id = panel.name.split(".", 1)[0]
    for entrypoint in entrypoints:
        text = updates[entrypoint]
        plugin_ids = PLUGIN_ID.findall(text)
        if len(plugin_ids) != 1:
            raise SystemExit(f"falha: ID do plugin ausente ou duplicado em {entrypoint.name}")
        versioned = f'+([{plugin_ids[0]},{panel_id}].includes(e)?"?{suffix}":"")'
        updates[entrypoint] = CHUNK_LOADER.sub(lambda match: match[1] + versioned, text)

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
    from patch_resource_details_bundle import PERMISSION_REPLACEMENT

    upload_date = (
        's()(e.created).format("MMMM Do YYYY, h:mm:ss a")',
        f's()(e.created).format({PORTUGUESE}.test(s().locale())'
        f'?"{DATE_TIME}:ss":"MMMM Do YYYY, h:mm:ss a")',
    )
    patch_mapstore(args.package_root, (PERMISSION_REPLACEMENT, upload_date))


if __name__ == "__main__":
    main()
