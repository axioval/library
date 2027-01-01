"""Write tests/roles: one small building in every format there is a mapping for.

`HAS` says once what each object is. A rule for each role and stated property fails
on every object that has it, so that a test names all of them, and those that cannot
be told are not evaluated. The same table holds for every format; `ONLY_IFC` lists
what a city model has no object for.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/composites"))

import kit  # noqa: E402

TESTS = ROOT / "tests/roles"
FORMAT = "0.4.0"

#: The roles of each object. One with none is what a mapping could mistake for one.
HAS: dict[str, list[str]] = {
    "wall": ["wall"],
    "compartment wall": ["wall", "compartment-boundary"],
    "wall said to bound nothing": ["wall"],
    "curtain wall": [],
    "wall with a dash for its rating": ["wall"],
    "wall whose rating nobody set": ["wall"],
    "wall rated none": ["wall"],
    "slab": ["slab"],
    "compartment slab": ["slab", "compartment-boundary"],
    "covering": ["covering"],
    "railing": ["railing"],
    "room": ["space"],
    "accessible room": ["space", "accessible-space"],
    "opening": ["opening"],
    "door": ["door"],
    "accessible door": ["door", "accessible-door"],
    "fire exit": ["door", "fire-exit"],
    "smoke door": ["door", "smoke-door"],
    "window": ["window"],
    "handrail": ["railing", "handrail"],
    "stair flight": ["stair-flight"],
    "stair": ["stair"],
    "ramp flight": ["ramp-flight"],
    "ramp": ["ramp"],
    "column": ["column"],
    "beam": ["beam"],
    "footing": ["footing"],
    "fill": ["earthworks-fill"],
    "pipe": ["service", "service-run"],
    "bend": ["service", "service-fitting"],
    "boiler": ["service"],
    "storey": ["storey"],
    "building": ["building"],
    "wing": [],
    "chair": [],
    "wall that answers with a word": ["wall"],
    "element without a class": [],
}
#: A city model states these as faces of the building, or not at all.
ONLY_IFC = {
    "opening", "door", "accessible door", "fire exit", "smoke door", "window", "handrail",
    "stair flight", "stair", "ramp flight", "ramp", "footing", "fill", "pipe", "bend", "boiler", "chair",
    "wall that answers with a word",
}  # fmt: skip
#: IFC has no element whose class is left out, and says of a part of a building that it is one
#: by an attribute.
ONLY_CITY = {"element without a class", "wing"}
CITY_ROLES = {
    "wall", "slab", "column", "beam", "railing", "space", "accessible-space", "compartment-boundary", "storey", "building",
}  # fmt: skip
#: Has a class since IFC4.3.
ONLY_IFC4X3 = "earthworks-fill"
ROLES = sorted({role for roles in HAS.values() for role in roles} - {ONLY_IFC4X3})
#: What is no physical element. A city model has a building as a body.
NOT_PHYSICAL = {"room", "accessible room", "opening", "storey"}

#: What cannot be told, by the format: the roles left open.
OPEN_IFC = {"wall that answers with a word": ["compartment-boundary"]}
OPEN_CITYJSON = {"element without a class": ["wall", "slab", "column", "beam", "compartment-boundary"]}

#: CityGML states no truth values, so a mark there is a number and cannot be read as one.
OPEN_CITYGML = OPEN_CITYJSON | {
    "compartment wall": ["compartment-boundary"],
    "wall said to bound nothing": ["compartment-boundary"],
    "compartment slab": ["compartment-boundary"],
    "accessible room": ["accessible-space", "reads-accessible"],
}

#: What objects state, by the names IFC has for it.
STATES: dict[str, dict[str, Any]] = {
    "wall": {"IsExternal": True},
    "column": {"ExposureClass": "XC4, XF1", "ConcreteCover": ("IFCPOSITIVELENGTHMEASURE", 0.035)},
    "compartment wall": {"Compartmentation": True, "FireRating": "REI 90"},
    "wall said to bound nothing": {"Compartmentation": False},
    "compartment slab": {"Compartmentation": True},
    "accessible room": {"HandicapAccessible": True},
    "element without a class": {"Compartmentation": True},
    "wall that answers with a word": {"Compartmentation": "perhaps"},
    "wall with a dash for its rating": {"FireRating": "-", "ExposureClass": " n/a "},
    "wall whose rating nobody set": {"FireRating": "Unbestimmt", "ExposureClass": "NOTDEFINED"},
    "wall rated none": {"FireRating": "none", "ExposureClass": "keine"},
    "opening": {"ProtectedOpening": True},
    "accessible door": {"HandicapAccessible": True},
    "fire exit": {"FireExit": True},
    "smoke door": {"SmokeStop": True, "SelfClosing": True},
}
#: The properties of the vocabulary, a value each, and who states it.
READS: dict[str, tuple[dict[str, Any], list[str]]] = {
    "accessible": ({"type": "boolean", "value": True}, ["accessible room", "accessible door"]),
    "fire-rating": ({"type": "string", "value": "REI 90"}, ["compartment wall"]),
    "self-closing": ({"type": "boolean", "value": True}, ["smoke door"]),
    "protected-opening": ({"type": "boolean", "value": True}, ["opening"]),
    "overall-width": ({"type": "quantity", "value": 1.01, "unit": "m"}, ["door", "accessible door", "fire exit", "smoke door"]),
    "overall-height": ({"type": "quantity", "value": 2.1, "unit": "m"}, ["door", "accessible door", "fire exit", "smoke door"]),
    "external": ({"type": "boolean", "value": True}, ["wall"]),
    "exposure-class": ({"type": "string", "value": "XC4, XF1"}, ["column"]),
    "nominal-cover": ({"type": "quantity", "value": 0.035, "unit": "m"}, ["column"]),
    "thickness": ({"type": "quantity", "value": 0.24, "unit": "m"}, ["wall", "slab"]),
    "opening-area": ({"type": "quantity", "value": 2.25, "unit": "m2"}, ["opening"]),
}
#: Who states a text at all: a placeholder is none.
TEXTS = {"fire-rating": ["compartment wall", "wall rated none"], "exposure-class": ["column", "wall rated none"]}
CITY_READS = {"accessible", "fire-rating"}
CITY_STATES = {"Compartmentation", "FireRating", "HandicapAccessible"}

IFC = {"ifc2x3": "IFC2X3", "ifc4": "IFC4", "ifc4x3": "IFC4X3_ADD2"}
#: The class of each object, and what follows its body in each release.
CLASSES = {
    "curtain wall": ("IfcCurtainWall", "$", "$,$"),
    "covering": ("IfcCovering", "$,$", "$,$"),
    "opening": ("IfcOpeningElement", "$", "$,$"),
    "window": ("IfcWindow", "$,1.5,1.0", "$,1.5,1.0,$,$,$"),
    "railing": ("IfcRailing", "$,.GUARDRAIL.", "$,.GUARDRAIL."),
    "handrail": ("IfcRailing", "$,.HANDRAIL.", "$,.HANDRAIL."),
    "stair flight": ("IfcStairFlight", "$,$,$,$,$", "$,$,$,$,$,$"),
    "stair": ("IfcStair", "$,.STRAIGHT_RUN_STAIR.", "$,.STRAIGHT_RUN_STAIR."),
    "ramp flight": ("IfcRampFlight", "$", "$,$"),
    "ramp": ("IfcRamp", "$,.STRAIGHT_RUN_RAMP.", "$,.STRAIGHT_RUN_RAMP."),
    "column": ("IfcColumn", "$", "$,$"),
    "beam": ("IfcBeam", "$", "$,$"),
    "footing": ("IfcFooting", "$,.STRIP_FOOTING.", "$,.STRIP_FOOTING."),
    "fill": ("IfcEarthworksFill", "", "$,.EMBANKMENT."),
    "pipe": ("IfcFlowSegment", "$", "$"),
    "bend": ("IfcFlowFitting", "$", "$"),
    "boiler": ("IfcEnergyConversionDevice", "$", "$"),
    "storey": ("IfcBuildingStorey", "$,.ELEMENT.,0.", "$,.ELEMENT.,0."),
    "building": ("IfcBuilding", "$,.ELEMENT.,$,$,$", "$,.ELEMENT.,$,$,$"),
    "chair": ("IfcFurnishingElement", "$", "$"),
}


def described(name: str) -> tuple[str, str, str]:
    if name in CLASSES:
        return CLASSES[name]
    if "wall" in name:
        return "IfcWall", "$", "$,$"
    if "slab" in name:
        return "IfcSlab", "$,.FLOOR.", "$,.FLOOR."
    if "room" in name:
        return "IfcSpace", "$,.ELEMENT.,.INTERNAL.,$", "$,.ELEMENT.,.INTERNAL.,$"
    return "IfcDoor", "$,2.1,1.01", "$,2.1,1.01,$,$,$"


def ifc(release: str) -> tuple[str, dict[str, str]]:
    scene = kit.Scene("roles", schema=IFC[release])
    for name in HAS:
        if name in ONLY_CITY or (name == "fill" and release != "ifc4x3"):
            continue
        kind, old, new = described(name)
        scene.put(kind, name, None, old if release == "ifc2x3" else new)
        if name in STATES:
            scene.states(name, **STATES[name])
    end = ")" if release == "ifc2x3" else ",$)"
    # What goes through a slab is its depth; its width lies in its plane.
    for name, of, quantities in (
        ("opening", "OpeningElement", [("AREA", "Area", 2.25)]),
        ("wall", "Wall", [("LENGTH", "Width", 0.24)]),
        ("slab", "Slab", [("LENGTH", "Width", 5.0), ("LENGTH", "Depth", 0.24)]),
    ):
        taken = [scene.add(f"IFCQUANTITY{kind}('{called}',$,$,{much}{end}") for kind, called, much in quantities]
        listed = ",".join(f"#{one}" for one in taken)
        suffix = "" if name == "opening" else f" of {name}"
        whole = scene.add(f"IFCELEMENTQUANTITY('{scene.guid('quantities' + suffix)}',$,'Qto_{of}BaseQuantities',$,$,({listed}))")
        scene.add(f"IFCRELDEFINESBYPROPERTIES('{scene.guid('takes' + suffix)}',$,$,$,(#{scene.ids[name]}),#{whole})")
    return scene.write(), {name: scene.guid(name) for name in scene.ids}


def placed(name: str) -> tuple[str, str | None]:
    """The type and class of an object of a city model."""
    if "room" in name:
        return "BuildingRoom", None
    if name in ("storey", "building", "wing"):
        return {"storey": "BuildingStorey", "building": "Building", "wing": "BuildingPart"}[name], None
    if name == "railing":
        return "BuildingInstallation", "railing"
    if name == "element without a class":
        return "BuildingConstructiveElement", None
    return "BuildingConstructiveElement", "wall" if "wall" in HAS[name] else "slab" if "slab" in name else name


def city_objects() -> list[tuple[str, str, dict[str, Any]]]:
    """What the building holds."""
    objects = []
    for name in HAS:
        if name not in ONLY_IFC | {"building"}:
            kind, of = placed(name)
            states = {key: of for key, of in STATES.get(name, {}).items() if key in CITY_STATES}
            objects.append((name, kind, ({"class": of} if of else {}) | states))
    return objects


def cityjson() -> tuple[str, dict[str, str]]:
    ids = {name: kit.guid("roles/" + name) for name, _, _ in city_objects()}
    document = {
        "type": "CityJSON",
        "version": "2.0",
        "transform": {"scale": [0.001, 0.001, 0.001], "translate": [0, 0, 0]},
        "CityObjects": {"building": {"type": "Building", "children": list(ids.values())}}
        | {ids[name]: {"type": kind, "parents": ["building"], "attributes": states} for name, kind, states in city_objects()},
        "vertices": [],
    }
    return json.dumps(document, indent=1) + "\n", ids | {"building": "building"}


def citygml() -> tuple[str, dict[str, str]]:
    # An XML id starts with no digit.
    ids = {name: "_" + kit.guid("roles/" + name).replace("$", "-") for name, _, _ in city_objects()}
    parts = []
    for name, kind, states in city_objects():
        inside = kind[0].lower() + kind[1:]
        if kind == "BuildingStorey":
            inside, kind = "buildingSubdivision", "Storey"
        prefix = "bldg"
        generic = "".join(
            f"<c:genericAttribute><gen:{'Int' if isinstance(of, bool) else 'String'}Attribute><gen:name>{key}</gen:name>"
            f"<gen:value>{int(of) if isinstance(of, bool) else of}</gen:value>"
            f"</gen:{'Int' if isinstance(of, bool) else 'String'}Attribute></c:genericAttribute>"
            for key, of in states.items()
            if key != "class"
        )
        of = f"<{prefix}:class>{states['class']}</{prefix}:class>" if "class" in states else ""
        parts.append(f'<bldg:{inside}><bldg:{kind} gml:id="{ids[name]}">{generic}{of}</bldg:{kind}></bldg:{inside}>\n')
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<c:CityModel xmlns:c="http://www.opengis.net/citygml/3.0"'
        ' xmlns:bldg="http://www.opengis.net/citygml/building/3.0" xmlns:gen="http://www.opengis.net/citygml/generics/3.0"'
        ' xmlns:gml="http://www.opengis.net/gml/3.2">\n<c:cityObjectMember><bldg:Building gml:id="building">\n'
        + "".join(parts)
        + "</bldg:Building></c:cityObjectMember>\n</c:CityModel>\n"
    ), ids | {"building": "building"}


#: Holds for nothing, so that a rule finds every object it applies to.
NEVER = {
    "type": "expression",
    "value": {
        "kind": "compare",
        "operator": "greaterThan",
        "left": {"kind": "literal", "value": {"type": "integer", "value": 0}},
        "right": {"kind": "literal", "value": {"type": "integer", "value": 1}},
    },
}


#: A rule for the neutral kind every element has, whatever its role.
KIND = "kind-physical"


def rules_of(roles: list[str]) -> set[str]:
    """What is checked beside the roles: not for the one role of IFC4.3 alone."""
    return {KIND} if len(roles) > 1 else set()


def package(suffix: str = "") -> dict[str, Any]:
    return {"id": f"axioval:test.roles{suffix}", "name": {"default": "Test of the mappings"}, "version": "0.0.0", "authors": []}


def ruleset(roles: list[str], reads: list[str], suffix: str) -> dict[str, Any]:
    def rule(identity: str, applicability: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": identity,
            "definitionId": "axioval:template.expression",
            "name": {"default": identity},
            "applicability": applicability,
            "parameters": {"requirement": NEVER},
        }

    rules = [rule(f"role-{role}", {"kind": "role", "role": f"axioval:role.{role}"}) for role in roles]
    rules += [
        rule(f"reads-{name}", {"kind": "property", "property": f"axioval:property.{name}", "operator": "equals", "value": READS[name][0]})
        for name in reads
    ]
    rules += [
        rule(f"states-{name}", {"kind": "property", "property": f"axioval:property.{name}", "operator": "exists"})
        for name in reads if name in TEXTS
    ]
    if KIND in rules_of(roles):
        rules.append(rule(KIND, {"kind": "objectKind", "objectKind": "physical"}))
    return {
        "schemaVersion": FORMAT,
        "package": package(suffix),
        "definitionPackages": ["axioval:library.templates", "axioval:vocabulary"],
        "root": {"id": "roles", "name": {"default": "Roles"}, "rules": rules},
    }


def test(identity: str, path: str, mapping: str, ids: dict[str, str], undecided: dict[str, list[str]], roles: list[str], reads: list[str]) -> dict[str, Any]:
    expect = {
        f"role-{role}": {
            "failed": sorted(ids[name] for name, has in HAS.items() if role in has and name in ids and role not in undecided.get(name, [])),
            "notEvaluated": sorted(ids[name] for name, left in undecided.items() if role in left),
        }
        for role in roles
    } | {f"reads-{name}": {
            "failed": sorted(ids[one] for one in READS[name][1] if one in ids and f"reads-{name}" not in undecided.get(one, [])),
            "notEvaluated": sorted(ids[one] for one, left in undecided.items() if f"reads-{name}" in left),
        }
        for name in reads
    } | {
        f"states-{name}": {"failed": sorted(ids[one] for one in TEXTS[name] if one in ids)}
        for name in reads if name in TEXTS
    }
    if KIND in rules_of(roles):
        expect[KIND] = {"failed": sorted(of for name, of in ids.items() if name not in NOT_PHYSICAL | ({"building"} if mapping.endswith("ifc") else set()))}
    return {
        "schemaVersion": FORMAT,
        "id": identity,
        "name": {"default": f"Roles in {identity}"},
        "models": [{"path": f"models/{path}"}],
        "mappings": [mapping],
        "expect": {rule: {key: of for key, of in found.items() if of} for rule, found in expect.items()},
    }


def files() -> dict[Path, str]:
    def written(document: dict[str, Any]) -> str:
        return json.dumps(document, indent=2, ensure_ascii=False) + "\n"

    of_ifc = (ROLES, list(READS))
    of_city = ([role for role in ROLES if role in CITY_ROLES], [name for name in READS if name in CITY_READS])
    found = {TESTS / "ifc/ruleset.json": written(ruleset(*of_ifc, ".ifc")), TESTS / "city/ruleset.json": written(ruleset(*of_city, ".city"))}
    for release in IFC:
        model, ids = ifc(release)
        found[TESTS / f"ifc/tests/models/{release}.ifc"] = model
        found[TESTS / f"ifc/tests/{release}.json"] = written(test(release, f"{release}.ifc", "axioval:mapping.ifc", ids, OPEN_IFC, *of_ifc))
    # A role a release has no class for is not evaluated in its models at all.
    fill = ([ONLY_IFC4X3], [])
    model, ids = ifc("ifc4x3")
    found[TESTS / "ifc4x3/ruleset.json"] = written(ruleset(*fill, ".ifc4x3"))
    found[TESTS / "ifc4x3/tests/models/ifc4x3.ifc"] = model
    found[TESTS / "ifc4x3/tests/ifc4x3.json"] = written(test("ifc4x3", "ifc4x3.ifc", "axioval:mapping.ifc", ids, {}, *fill))
    for name, end, make, undecided in (("cityjson", "city.json", cityjson, OPEN_CITYJSON), ("citygml", "gml", citygml, OPEN_CITYGML)):
        model, ids = make()
        # An object of a city model is named within its file.
        ids = {one: f"{name}:{name}.{end}/{of}" for one, of in ids.items()}
        found[TESTS / f"city/tests/models/{name}.{end}"] = model
        found[TESTS / f"city/tests/{name}.json"] = written(test(name, f"{name}.{end}", "axioval:mapping.city", ids, undecided, *of_city))
    return found


def main(arguments: list[str]) -> int:
    differs = []
    for target, content in files().items():
        if "--check" in arguments:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                differs.append(str(target.relative_to(ROOT)))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
    if differs:
        print("differs from scripts/models/roles.py: " + ", ".join(differs), file=sys.stderr)
    return bool(differs)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
