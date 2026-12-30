"""Write the template library: one rule template for every check, and composites.

The Model Checking Specification lists the checks an engine has, with their
parameters and what each means, in `contract/checks.json`. This writes a
definition package from it. The library states no policy: its templates have no
defaults, and a rule set that uses one states the values.

The composites are checks made of expressions, written in `scripts/composites`.
What a rule may leave out of one has a default that is no policy.

    python3 scripts/templates.py CHECKS.json VERSION          write the package
    python3 scripts/templates.py CHECKS.json VERSION --check  fail if it differs
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent / "composites"))
import build  # noqa: E402

PACKAGE = Path(__file__).resolve().parents[1] / "packages/templates/definitions.json"
#: The parameters whose names abbreviate something a reader may not know.
WORDS = {"id": "id", "ids": "ids", "cad": "CAD", "si": "SI"}


def text(entry: dict[str, str]) -> dict[str, Any]:
    return {"default": entry["en"], "translations": {"de": entry["de"]}}


def label(name: str) -> dict[str, str]:
    """A parameter's name in words; what it means is in its description."""
    words = [WORDS.get(word, word) for word in name.split("_")]
    if words[-1] == "metres" and len(words) > 1:
        words = [*words[:-1], "in metres"]
    joined = " ".join(words)
    return {"default": joined[0].upper() + joined[1:]}


def parameter(stated: dict[str, Any]) -> dict[str, Any]:
    out = {
        "id": stated["name"],
        "name": label(stated["name"]),
        "description": text(stated["help"]),
        "kind": stated["kind"],
    }
    if not stated["required"]:
        out["required"] = False
    if columns := stated.get("columns"):
        out["columns"] = [
            {"id": c["id"], "name": label(c["id"]), "kind": c["kind"]}
            | ({} if c["required"] else {"required": False})
            for c in columns
        ]
    return out


def library(checks: list[dict[str, Any]], version: str) -> dict[str, Any]:
    definitions = {}
    for check in checks:
        name = check["id"].rsplit(".", 1)[1]
        template = f"axioval:template.{name}"
        definitions[template] = {
            "id": template,
            "name": text(check["label"]),
            "description": text(check["help"]),
            "capability": check["id"],
            "parameters": {p["name"]: parameter(p) for p in check["parameters"]},
        }
    for template, composite in build.composites().items():
        assert template not in definitions, template
        definitions[template] = composite
    return {
        "schemaVersion": "0.3.0",
        "package": {
            "id": "axioval:library.templates",
            "name": {
                "default": "Axioval template library",
                "translations": {"de": "Axioval-Vorlagenbibliothek"},
            },
            "version": version,
            "description": {
                "default": "One rule template for every check of the Axioval engine, and composites made of its measurements.",
                "translations": {"de": "Eine Regelvorlage für jede Prüfung der Axioval-Engine und Prüfungen, die aus ihren Messungen zusammengesetzt sind."},
            },
            "repository": "https://github.com/axioval/library",
            "license": "Apache-2.0",
            "authors": ["Axioval contributors"],
        },
        "definitions": definitions,
    }


def main(arguments: list[str]) -> int:
    source, version = arguments[:2]
    checks = json.loads(Path(source).read_text(encoding="utf-8"))["checks"]
    written = json.dumps(library(checks, version), indent=2, ensure_ascii=False) + "\n"
    if "--check" in arguments:
        if PACKAGE.read_text(encoding="utf-8") != written:
            print("packages/templates is not what scripts/templates.py writes", file=sys.stderr)
            return 1
        return 0
    PACKAGE.write_text(written, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
