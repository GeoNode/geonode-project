#!/usr/bin/env python3
"""Patch the GeoNode MapStore 5.1.0 resource-details bundle for PT-BR.

The 5.1.0 wheel does not ship the JavaScript source tree, so the regular source
patch cannot be applied inside the final GeoNode image. This script performs
the equivalent, narrowly-scoped transformation on the distributed chunk and
fails if the expected upstream code is not found exactly once.
"""
from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path


MARKER = "gnLocalizeDefault"
REPLACEMENTS = (
    (
        "he=function(e,t){if(Array.isArray(e))",
        "gnLocalizeDefault=function(e,t){var n={"
        '"No abstract provided":"gnviewer.noAbstractProvided",'
        '"No information provided":"gnviewer.noInformationProvided"'
        "}[e],r=n&&t?(0,se.kA)(t,n):null;return r&&r!==n?r:e},"
        "he=function(e,t){if(Array.isArray(e))",
    ),
    (
        '}(e,fe)),n?{value:(0,se.kA)(t,n)}:{}),r?{items:he(r,t)}:{})',
        '}(e,fe)),n?{value:(0,se.kA)(t,n)}:'
        'Object.prototype.hasOwnProperty.call(e,"value")?'
        '{value:gnLocalizeDefault(e.value,t)}:{}),r?{items:he(r,t)}:{})',
    ),
    (
        "U=(0,C.R7)(f),F=",
        "U=(0,C.R7)(f),U=de(de({},U),{},{"
        "abstract:gnLocalizeDefault(null==U?void 0:U.abstract,null==t?void 0:t.messages),"
        "supplemental_information:gnLocalizeDefault("
        "null==U?void 0:U.supplemental_information,null==t?void 0:t.messages)"
        "}),F=",
    ),
    (
        'o().createElement(oe.A,{href:q({query:{f:U.resource_type}})},U.resource_type)'
        ':o().createElement(v.A,{component:"span",strong:!0},U.resource_type)',
        'o().createElement(oe.A,{href:q({query:{f:U.resource_type}})},'
        'o().createElement(p.A,{msgId:"gnviewer.".concat(U.resource_type)}))'
        ':o().createElement(v.A,{component:"span",strong:!0},'
        'o().createElement(p.A,{msgId:"gnviewer.".concat(U.resource_type)}))',
    ),
    (
        'B()(U.date).format("MMMM Do YYYY")',
        'B()(U.date).format("DD [de] MMMM [de] YYYY")',
    ),
)

PERMISSION_REPLACEMENT = (
    'createElement(f.Ay,{clearable:v,disabled:u||(null==s?void 0:s.length)<2,'
    'options:s.map(function(e){var t=e.value,r=e.labelId,n=e.label;'
    'return{value:t,label:n?o().createElement("span",null,n):o().createElement(a.A,{msgId:r})}})',
    'createElement(f.Ay,{clearable:v,disabled:u||(null==s?void 0:s.length)<2,'
    'placeholder:o().createElement(a.A,{msgId:"queryform.comboField.default_placeholder"}),'
    'options:s.map(function(e){var t=e.value,r=e.labelId,n=e.label;'
    'return{value:t,label:n&&!(n==="view"&&r==="gnviewer.viewPermission")?'
    'o().createElement("span",null,n):o().createElement(a.A,{msgId:r})}})',
)

UPLOAD_DATE_REPLACEMENT = (
    's()(e.created).format("MMMM Do YYYY, h:mm:ss a")',
    's()(e.created).format(/^pt(?:-|$)/i.test(s().locale())'
    '?"D [de] MMMM [de] YYYY, h:mm:ss a":"MMMM Do YYYY, h:mm:ss a")',
)

ENTRYPOINT_REPLACEMENTS = (PERMISSION_REPLACEMENT, UPLOAD_DATE_REPLACEMENT)


def version_bundle_urls(path: Path) -> None:
    """Give the patched chunk and its entrypoints a distinct browser URL."""
    chunk_id = path.name.split(".", 1)[0]
    catalog = path.parents[2] / "gn-translations" / "data.pt-BR.json"
    digest = hashlib.sha256(path.read_bytes())
    for _old, new in ENTRYPOINT_REPLACEMENTS:
        digest.update(new.encode("utf-8"))
    digest.update(catalog.read_bytes())
    revision = digest.hexdigest()[:12]
    loader = re.compile(
        r'(\[e\]\|\|e\)\+"\."\+[A-Za-z_$][\w$]*\.h\(\)\+"\.chunk\.js")'
        rf'(?:\+\(e==={chunk_id}\?"\?ptbr=[0-9a-f]{{12}}":""\))?'
    )
    suffix = f"ptbr={revision}"
    entrypoints = sorted(path.parent.glob("gn-*.js"))
    if not entrypoints:
        raise SystemExit("falha: nenhum ponto de entrada do MapStore encontrado")
    for entrypoint in entrypoints:
        text = entrypoint.read_text(encoding="utf-8")
        for old, new in ENTRYPOINT_REPLACEMENTS:
            if text.count(old) == 1:
                text = text.replace(old, new)
            elif text.count(new) != 1:
                raise SystemExit(f"falha: trecho esperado ausente ou duplicado em {entrypoint.name}: {old}")
        versioned = f'+(e==={chunk_id}?"?{suffix}":"")'
        updated, count = loader.subn(lambda match: match[1] + versioned, text)
        if count != 1:
            raise SystemExit(f"falha: encontrado(s) {count} carregador(es) em {entrypoint.name}")
        entrypoint.write_text(updated, encoding="utf-8")
    version_file = path.parents[2] / "version.txt"
    base_version = version_file.read_text(encoding="utf-8").strip().split("&ptbr=", 1)[0]
    version_file.write_text(f"{base_version}&{suffix}", encoding="utf-8")


def patch_bundle(package_root: Path) -> Path:
    dist = package_root / "static" / "mapstore" / "dist" / "js"
    candidates = []
    already_patched = []
    for path in dist.glob("*.chunk.js"):
        text = path.read_text(encoding="utf-8")
        if all(old in text for old, _new in REPLACEMENTS):
            candidates.append((path, text))
        elif text.count(MARKER) == 4 and all(
            new in text for _old, new in REPLACEMENTS
        ):
            already_patched.append(path)

    if already_patched and not candidates:
        if len(already_patched) != 1:
            raise SystemExit(
                f"falha: {len(already_patched)} bundles parecem previamente corrigidos"
            )
        return already_patched[0]

    if len(candidates) != 1:
        raise SystemExit(
            f"falha: esperado 1 bundle compatível, encontrados {len(candidates)}"
        )

    path, text = candidates[0]
    for old, new in REPLACEMENTS:
        count = text.count(old)
        if count != 1:
            raise SystemExit(f"falha: trecho esperado {count} vezes em {path.name}")
        text = text.replace(old, new)

    if text.count(MARKER) != 4:
        raise SystemExit("falha: transformação incompleta do bundle")
    path.write_text(text, encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package_root", type=Path)
    args = parser.parse_args()
    patched = patch_bundle(args.package_root)
    version_bundle_urls(patched)
    print(f"OK: bundle de propriedades corrigido: {patched}")


if __name__ == "__main__":
    main()
