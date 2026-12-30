"""Write the composites and the packages that test them.

    python3 scripts/composites/build.py [--check] [SUBJECT ...]

Every module beside this one but `kit` is a subject. It lists its `COMPOSITES`,
and with `SCENE` and `CASES` what tests them. The templates go into the template
library by `scripts/templates.py`; the tests into `tests/composites/<subject>`.
With `--check` nothing is written, and what differs is named.
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import kit  # noqa: E402

TESTS = ROOT / "tests/composites"
FORMAT = "0.3.0"
_IFC = "https://identifier.buildingsmart.org/uri/buildingsmart/ifc/"
SYSTEMS = (_IFC + "4.3", _IFC + "4")


def subjects() -> list[str]:
    here = Path(__file__).resolve().parent
    return sorted(path.stem for path in here.glob("*.py") if path.stem not in ("kit", "build", "__init__"))


def composites() -> dict[str, Any]:
    """Every composite as a definition, by its id."""
    found: dict[str, Any] = {}
    for subject in subjects():
        for composite in importlib.import_module(subject).COMPOSITES:
            stated = composite.json()
            assert stated["id"] not in found, stated["id"]
            found[stated["id"]] = stated
    return found


def _package(subject: str, kind: str) -> dict[str, Any]:
    return {
        "id": f"axioval:test.{subject}{kind}",
        "name": {"default": f"Test of the composites for {subject}"},
        "version": "0.0.0",
        "authors": [],
    }


def _external(name: str) -> list[dict[str, str]]:
    return [{"typeSystem": system, "name": name} for system in SYSTEMS]


#: Properties the test models state, with their kind and, of a quantity, its
#: dimension. A subject adds its own in `PROPERTIES`.
STATED = {"name": ("string", None)}


def vocabulary(subject: str, module: Any) -> dict[str, Any]:
    properties = {
        "axioval:test.name": {
            "id": "axioval:test.name",
            "name": {"default": "Name"},
            "valueKind": "string",
            "externalNames": _external("Name"),
        }
    }
    for name, (kind, dimension) in getattr(module, "PROPERTIES", {}).items():
        identity = f"axioval:test.{name}"
        properties[identity] = {
            "id": identity,
            "name": {"default": name},
            "valueKind": kind,
            "externalNames": _external(name),
        } | ({"unitDimension": dimension} if dimension else {})
    return {
        "schemaVersion": FORMAT,
        "package": _package(subject, ".definitions"),
        "properties": properties,
        "propertySets": {
            "axioval:test.set": {
                "id": "axioval:test.set",
                "name": {"default": "Example"},
                "externalNames": _external("Example"),
            }
        },
    }


def test_package(subject: str) -> dict[str, str | bytes]:
    """The files of a subject's test, by their path in its folder."""
    module = importlib.import_module(subject)
    scene: kit.Scene = module.SCENE
    rules, expect, used = [], {}, {}
    for case in module.CASES:
        used[case.composite] = used.get(case.composite, 0) + 1
        rule = f"{case.composite}-{used[case.composite]}"
        for name in (*case.fails, *case.open):
            assert name in scene.ids, (rule, name)
        rules.append(
            {
                "id": rule,
                "definitionId": f"axioval:template.{case.composite}",
                "name": {"default": rule},
                "applicability": kit.named(case.on),
                "parameters": case.states,
            }
        )
        expect[rule] = {
            key: sorted(scene.guid(name) for name in found)
            for key, found in (("failed", case.fails), ("notEvaluated", case.open))
            if found
        }
    known = {composite.id for composite in module.COMPOSITES}
    assert set(used) == known, (subject, known ^ set(used))
    for composite in known:
        cases = [case for case in module.CASES if case.composite == composite]
        assert any(case.fails for case in cases), f"{composite}: nothing fails"
        assert any(set(case.on) - set(case.fails) - set(case.open) for case in cases), f"{composite}: nothing holds"
    ruleset = {
        "schemaVersion": FORMAT,
        "package": _package(subject, ""),
        "definitionPackages": ["axioval:library.templates", f"axioval:test.{subject}.definitions"],
        "root": {"id": subject, "name": {"default": subject}, "rules": rules},
    }
    test = {
        "schemaVersion": FORMAT,
        "id": subject,
        "name": {"default": f"Composites for {subject}"},
        "models": [{"path": f"models/{subject}.ifc"}],
        "expect": expect,
    }
    if scene.ground:
        test["terrain"] = [
            {"path": f"models/{subject}-{kind}.xml", "kind": kind, "accuracyMetres": 0} for kind in sorted(scene.ground)
        ]
    if scene.zones:
        test["zones"] = [{"path": f"models/{subject}.geojson"}]
    if scene.scanned:
        test["pointClouds"] = [{"path": f"models/{subject}.las", "accuracyMetres": scene.scan_accuracy}]
    written = lambda document: json.dumps(document, indent=2, ensure_ascii=False) + "\n"  # noqa: E731
    return {
        "ruleset.json": written(ruleset),
        "definitions.json": written(vocabulary(subject, module)),
        f"tests/{subject}.json": written(test),
        f"tests/models/{subject}.ifc": scene.write(),
    } | {f"tests/models/{name}": content for name, content in scene.beside().items()}


def main(arguments: list[str]) -> int:
    check = "--check" in arguments
    asked = [one for one in arguments if not one.startswith("--")] or subjects()
    differs = []
    for subject in asked:
        for name, content in test_package(subject).items():
            target = TESTS / subject / name
            data = content if isinstance(content, bytes) else content.encode()
            if check:
                if not target.is_file() or target.read_bytes() != data:
                    differs.append(str(target.relative_to(ROOT)))
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    for name in differs:
        print(f"{name} is not what scripts/composites writes", file=sys.stderr)
    return 1 if differs else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
