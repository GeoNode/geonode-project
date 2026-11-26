#!/usr/bin/env python3
"""Patch the GeoNode MapStore 5.1.0 resource-details bundle for PT-BR.

The 5.1.0 wheel does not ship the JavaScript source tree, so the regular source
patch cannot be applied inside the final GeoNode image. This script performs
the equivalent, narrowly-scoped transformation on the distributed chunk and
fails if the expected upstream code is not found exactly once.
"""
from __future__ import annotations

import argparse
from pathlib import Path


MARKER = "gnLocalizeDefault"
REPLACEMENTS = (
    (
        "he=function(e,t){if(Array.isArray(e))",
        "gnLocalizeDefault=function(e,t){var n={"
        '"No abstract provided":"gnviewer.noAbstractProvided",'
        '"No information provided":"gnviewer.noInformationProvided"'
        "}[e];return n?(0,se.kA)(t,n):e},"
        "he=function(e,t){if(Array.isArray(e))",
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


def patch_bundle(package_root: Path) -> Path:
    dist = package_root / "static" / "mapstore" / "dist" / "js"
    candidates = []
    already_patched = []
    for path in dist.glob("*.chunk.js"):
        text = path.read_text(encoding="utf-8")
        if all(old in text for old, _new in REPLACEMENTS):
            candidates.append((path, text))
        elif text.count(MARKER) == 3 and all(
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

    if text.count(MARKER) != 3:
        raise SystemExit("falha: transformação incompleta do bundle")
    path.write_text(text, encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package_root", type=Path)
    args = parser.parse_args()
    patched = patch_bundle(args.package_root)
    print(f"OK: bundle de propriedades corrigido: {patched}")


if __name__ == "__main__":
    main()
