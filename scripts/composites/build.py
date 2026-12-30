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


#: What each subject is about, in the order of the page.
SUBJECTS = {
    "ways": ("Ways, routes and widths", "Wege, Strecken und Breiten"),
    "rooms": ("Rooms and their use", "Räume und ihre Nutzung"),
    "reach": ("Reach, sight and devices", "Reichweite, Sicht und Geräte"),
    "stairs": ("Stairs, ladders and guards", "Treppen, Leitern und Umwehrungen"),
    "fire": ("Fire separation and joints", "Brandschutz und Fugen"),
    "plot": ("Site, distances and heights", "Grundstück, Abstände und Höhen"),
    "envelope": ("Roofs, the envelope and its layers", "Dächer, Hülle und Schichten"),
    "services": ("Services and networks", "Haustechnik und Netze"),
    "structure": ("Structure, repetition and tolerances", "Tragwerk, Wiederholung und Toleranzen"),
    "transport": ("Roads and railways", "Straßen und Bahnen"),
    "data": ("Model data and handover", "Modelldaten und Übergabe"),
}


def page() -> str:
    """The list of the composites, for reading."""
    lines = [
        "# Composites / Komposite",
        "",
        "Written by `scripts/composites/build.py`. The name of a template is",
        "`axioval:template.` and the name below. / Geschrieben von",
        "`scripts/composites/build.py`. Der Name einer Vorlage ist `axioval:template.` und",
        "der Name unten.",
    ]
    assert set(SUBJECTS) == set(subjects()), set(SUBJECTS) ^ set(subjects())
    for subject, (en, de) in SUBJECTS.items():
        lines += ["", f"## {en} / {de}", "", "| Name | What it checks | Was es prüft |", "| --- | --- | --- |"]
        for composite in sorted(importlib.import_module(subject).COMPOSITES, key=lambda one: one.id):
            cells = [text.replace("|", "\\|") for text in composite.help]
            lines.append(f"| `{composite.id}` | {cells[0]} | {cells[1]} |")
    return "\n".join(lines) + "\n"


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
    written = [(ROOT / "packages/templates/COMPOSITES.md", page())]
    for subject in asked:
        written += [(TESTS / subject / name, content) for name, content in test_package(subject).items()]
    if check and asked == subjects():
        known = {target for target, _ in written}
        differs += [str(file.relative_to(ROOT)) for file in TESTS.rglob("*") if file.is_file() and file not in known]
    for target, content in written:
        data = content if isinstance(content, bytes) else content.encode()
        if not check:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        elif not target.is_file() or target.read_bytes() != data:
            differs.append(str(target.relative_to(ROOT)))
    for name in differs:
        print(f"{name} is not what scripts/composites writes", file=sys.stderr)
    return 1 if differs else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
