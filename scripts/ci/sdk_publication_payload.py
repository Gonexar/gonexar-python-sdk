#!/usr/bin/env python3
"""Monta o payload da página do SDK no site (contrato gonexar-android-sdk-ux-payload v1.1).

Junta três fontes, sem inventar valores:
  - o pacote `gonexar` instalado: versão e assinatura de cada análise de `Operations`;
  - pyproject.toml: canal da versão e versões do Python;
  - publication/sdk-page.json (versionado): textos, traduções e links.

Uso: sdk_publication_payload.py OUT [--published-at INSTANTE]
--published-at é a hora do envio ao PyPI e só vem na release: sem ela, o payload é de um dry run.
Falha (exit 1) com todas as inconsistências de uma vez. Veja docs/PUBLISHING.md.
"""

from __future__ import annotations

import argparse
import inspect
import json
import os
import pathlib
import re
import subprocess
import sys
from collections.abc import Mapping
from typing import Any

import gonexar
from gonexar import OperationNames, Operations

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHANNELS = {
    "Development Status :: 3 - Alpha": "ALPHA",
    "Development Status :: 4 - Beta": "BETA",
    "Development Status :: 5 - Production/Stable": "STABLE",
}


def analyses() -> dict[str, inspect.Signature]:
    """Os construtores públicos de `Operations`, cada um uma análise que o SDK oferece."""
    return {
        name: inspect.signature(getattr(Operations, name))
        for name in vars(Operations)
        if not name.startswith("_")
    }


def compatibility(classifiers: list[str]) -> dict[str, Any]:
    """Das versões que a CI testa, declaradas em pyproject.toml."""
    versions = sorted(
        (int(match[1]), int(match[2]))
        for match in (
            re.fullmatch(r"Programming Language :: Python :: (\d+)\.(\d+)", c) for c in classifiers
        )
        if match
    )
    lowest, highest = versions[0], versions[-1]
    return {
        "python": {
            "minVersion": f"{lowest[0]}.{lowest[1]}",
            "maxTestedVersion": f"{highest[0]}.{highest[1]}",
        }
    }


def capability(
    method: str, signature: inspect.Signature, text: Mapping[str, Any]
) -> dict[str, Any]:
    # Com `from __future__ import annotations`, cada anotação chega como o texto do código.
    parameters = [
        {
            "name": p.name,
            "type": str(p.annotation),
            "nullable": "None" in str(p.annotation).split(" | "),
            "required": p.default is p.empty,
            "hasDefault": p.default is not p.empty,
            "description": text["parameters"].get(p.name, {}).get("en"),
        }
        for p in signature.parameters.values()
    ]
    declared = ", ".join(f"{p['name']}: {p['type']}" for p in parameters)
    return {
        "id": text["id"],
        "name": text["name"],
        "description": text["description"]["en"],
        "category": text["category"],
        "implementation": {
            "class": f"gonexar.{Operations.__name__}",
            "method": method,
            "signature": f"{method}({declared}) -> {signature.return_annotation}",
        },
        "api": {"operationId": text["name"]},
        "parameters": parameters,
        "returns": {
            "type": str(signature.return_annotation),
            "description": text["returns"]["en"],
        },
        "localized": {key: text[key] for key in ("description", "parameters", "returns")},
    }


def build(
    page: Mapping[str, Any],
    classifiers: list[str],
    version: str,
    commit: str,
    published_at: str | None,
) -> dict[str, Any]:
    errors = []
    texts = page["capabilities"]
    signatures = analyses()
    for method in sorted(signatures.keys() - texts.keys()):
        errors.append(f"sdk-page.json: no texts for Operations.{method}")
    for method in sorted(texts.keys() - signatures.keys()):
        errors.append(f"sdk-page.json: Operations.{method} does not exist")
    known = {value for key, value in vars(OperationNames).items() if not key.startswith("_")}
    for method in sorted(signatures.keys() & texts.keys()):
        described, declared = set(texts[method]["parameters"]), set(signatures[method].parameters)
        if described != declared:
            errors.append(
                f"sdk-page.json: {method} describes {sorted(described)}, not {sorted(declared)}"
            )
        if texts[method]["name"] not in known:
            errors.append(f"sdk-page.json: {texts[method]['name']} is not in OperationNames")
    channels = [CHANNELS[c] for c in classifiers if c in CHANNELS]
    if len(channels) != 1:
        errors.append("pyproject.toml: needs exactly one Development Status (3, 4 or 5)")
    if errors:
        raise ValueError(errors)

    released = published_at is not None
    return {
        "payloadSchemaVersion": page["payloadSchemaVersion"],
        "sdk": {**page["sdk"], "version": version},
        "api": page["api"],
        "compatibility": compatibility(classifiers),
        "publication": {
            "artifactId": "gonexar",
            "version": version,
            "repository": "PYPI" if released else "LOCAL",
            "dependency": f"pip install gonexar=={version}",
        },
        "release": {
            "version": version,
            "channel": channels[0],
            "tag": f"v{version}" if released else None,
            "commit": commit,
            "publishedAt": published_at,
            # O repositório é privado: a página pública da versão é a do PyPI.
            "releaseUrl": f"https://pypi.org/project/gonexar/{version}/" if released else None,
        },
        "capabilities": [
            capability(method, signature, texts[method]) for method, signature in signatures.items()
        ],
        "localization": page["localization"],
        "links": page["links"],
    }


def read_classifiers(pyproject: str) -> list[str]:
    # tomllib só existe a partir do Python 3.11, e os testes rodam também no 3.10.
    block = re.search(r"^classifiers = \[(.*?)^\]", pyproject, re.MULTILINE | re.DOTALL)
    return re.findall(r'"([^"]+)"', block[1]) if block else []


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Monta o payload da página do SDK no site.")
    parser.add_argument("out")
    parser.add_argument("--published-at")
    args = parser.parse_args(argv)
    commit = os.environ.get("GITHUB_SHA") or subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    )
    try:
        payload = build(
            json.loads((ROOT / "publication/sdk-page.json").read_text(encoding="utf-8")),
            read_classifiers((ROOT / "pyproject.toml").read_text(encoding="utf-8")),
            gonexar.__version__,
            commit.strip(),
            args.published_at,
        )
    except ValueError as error:
        for message in error.args[0]:
            print(f"::error::{message}")
        return 1
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    pathlib.Path(args.out).write_text(text, encoding="utf-8")
    release = payload["release"]
    print(f"{args.out}: {payload['sdk']['id']} {release['version']} ({release['channel']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
