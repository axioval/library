"""Write the models and tests of packages/fall-protection.

One building, as modelled, moved far from the origin, and turned by an angle that
lies along no axis: the rules have to give the same answers. A fourth model has a
railing whose body cannot be read, which no rule can guess.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/composites"))

from kit import Scene  # noqa: E402

TESTS = ROOT / "packages/fall-protection/tests"
TOP, DOWN = 4.0, 0.2
#: What each rule has to find, by the name of the object.
FAILS = {
    "floor-edge-guarded": ["slab with an open notch", "slab with an open hole", "curved slab with a low guard"],
    "railing-openings": ["railing with wide bars"],
    "railing-footholds": ["railing with a ledge"],
    "stair-handrail": ["flight without a rail"],
    "flight-side-guarded": ["flight with a rail", "flight without a rail"],
    "window-sill": ["low window"],
}


def railing(s: Scene, name: str, ring: list[tuple[float, float]], floor: float, high: float, spacing: float = 0.1, ledge: bool = False) -> None:
    """A railing along a line, one body: posts, bars, a bottom and a top rail."""
    parts: list[tuple[list[tuple[float, float]], float, float]] = []
    for (x0, y0), (x1, y1) in zip(ring, ring[1:], strict=False):
        long = math.hypot(x1 - x0, y1 - y0)
        ax, ay = (x1 - x0) / long, (y1 - y0) / long

        def bar(start: float, end: float, inner: float, outer: float, low: float, top: float, a=(x0, y0, ax, ay)) -> None:
            ox, oy, dx, dy = a
            corners = [(start, inner), (end, inner), (end, outer), (start, outer)]
            parts.append(([(round(ox + u * dx - v * dy, 6), round(oy + u * dy + v * dx, 6)) for u, v in corners], floor + low, floor + top))

        # Along the edge itself, so that two rails meet at every corner.
        bar(-0.02, long + 0.02, -0.02, 0.02, high - 0.04, high)
        bar(-0.02, long + 0.02, -0.02, 0.02, 0.05, 0.08)
        count = max(1, round(long / spacing))
        for index in range(count + 1):
            at = 0.01 + (long - 0.02) * index / count
            bar(at - 0.01, at + 0.01, -0.01, 0.01, 0.08, high - 0.04)
        for at in (0.01, long - 0.01):
            bar(at - 0.01, at + 0.01, -0.01, 0.01, 0.0, 0.05)
        if ledge:
            bar(0, long, 0.02, 0.07, 0.4, 0.43)
    points: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for corners, low, top in parts:
        base = len(points)
        points += [(x, y, z) for z in (low, top) for x, y in corners]
        faces += [tuple(base + at for at in face) for face in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    s.put("IfcRailing", name, s.mesh(points, faces), "$,.GUARDRAIL.")


def closed(ring: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [*ring, ring[0]]


def building(stands: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)) -> Scene:
    s = Scene("fall-protection", stands=stands)
    storeys = (("ground storey", 0.0), ("upper storey", TOP))
    for storey, height in storeys:
        s.root("IfcBuildingStorey", storey, "$", s.placed(0, 0, height), "$", "$", ".ELEMENT.", repr(height))

    def notched(x: float) -> list[tuple[float, float]]:
        return [(x, 0.0), (x + 6, 0.0), (x + 6, 5.0), (x + 4, 5.0), (x + 4, 3.0), (x + 2, 3.0), (x + 2, 5.0), (x, 5.0)]

    # Slabs with a notch: guarded all round, and with the notch left open.
    for name, x in (("slab with a guarded notch", 0.0), ("slab with an open notch", 10.0)):
        s.put("IfcSlab", name, s.prism(notched(x), TOP - DOWN, TOP), "$,.FLOOR.")
    railing(s, "railing round the notch", closed(notched(0.0)), TOP, 1.0)
    outline = notched(10.0)
    railing(s, "railing beside the notch", [*outline[7:], *outline[:4]], TOP, 1.0)
    railing(s, "railing left of the notch", outline[6:], TOP, 1.0)

    # Slabs with a hole: the hole guarded, and open.
    for name, x, guarded in (("slab with a guarded hole", 20.0, True), ("slab with an open hole", 30.0, False)):
        ring = [(x, 0.0), (x + 6, 0.0), (x + 6, 5.0), (x, 5.0)]
        hole = [(x + 2, 2.0), (x + 2, 3.5), (x + 4, 3.5), (x + 4, 2.0)]
        s.put("IfcSlab", name, s.prism(ring, TOP - DOWN, TOP, holes=[hole]), "$,.FLOOR.")
        railing(s, f"outer railing of {name}", closed(ring), TOP, 1.0)
        if guarded:
            railing(s, "railing round the hole", closed(hole), TOP, 1.0)

    # Round slabs: a guard high enough, and one too low.
    for name, x, high in (("curved slab", 43.0, 1.0), ("curved slab with a low guard", 53.0, 0.7)):
        ring = [(round(x + 3 * math.cos(math.radians(angle)), 6), round(3 + 3 * math.sin(math.radians(angle)), 6)) for angle in range(0, 360, 15)]
        s.put("IfcSlab", name, s.prism(ring, TOP - DOWN, TOP), "$,.FLOOR.")
        railing(s, f"railing of {name}", closed(ring), TOP, high, spacing=0.07)

    # A floor on the ground, a low step, and railings with faults on it.
    s.put("IfcSlab", "floor on the ground", s.box((0, 60), (10, 20), (-0.2, 0.0)), "$,.BASESLAB.")
    s.put("IfcSlab", "low stage", s.box((2, 6), (12, 16), (0.4, 0.6)), "$,.FLOOR.")
    railing(s, "railing with wide bars", [(10, 12), (13, 12)], 0.0, 1.0, spacing=0.2)
    railing(s, "railing with a ledge", [(16, 12), (19, 12)], 0.0, 1.0, ledge=True)

    # Flights, one with a handrail.
    for name, x, rail in (("flight with a rail", 22.0, True), ("flight without a rail", 26.0, False)):
        steps, y, z = [(0.0, 0.0)], 0.0, 0.0
        for _ in range(8):
            z = round(z + 0.175, 6)
            steps += [(y, z), (round(y + 0.28, 6), z)]
            y = round(y + 0.28, 6)
        s.put("IfcStairFlight", name, s.across([(12 + a, b) for a, b in [*steps, (y, 0.0)]], (x, x + 1.2)), "$,$,$,$,$,$")
        s.put("IfcSlab", f"landing of {name}", s.box((x, x + 1.2), (12 + y, 12 + y + 1.5), (z - 0.2, z)), "$,.LANDING.")
        # The landing is guarded by walls.
        for wall, box in (("left", ((x - 0.1, x), (12 + y, 12 + y + 1.6))), ("right", ((x + 1.2, x + 1.3), (12 + y, 12 + y + 1.6))), ("back", ((x, x + 1.2), (12 + y + 1.5, 12 + y + 1.6)))):
            s.put("IfcWall", f"{wall} wall of the landing of {name}", s.box(*box, (0.0, z + 1.2)))
        if rail:
            rise = 0.175 / 0.28
            line = [(x - 0.05, 12.0, 1.075), (x - 0.05, 13.96, round(1.075 + rise * 1.96, 6))]
            s.put("IfcRailing", "handrail", s.swept(line, 0.02), "$,.HANDRAIL.")

    # A flight between a wall with a handrail and a parapet that rises with it.
    steps, y, z = [(0.0, 0.0)], 0.0, 0.0
    for _ in range(8):
        z = round(z + 0.175, 6)
        steps += [(y, z), (round(y + 0.28, 6), z)]
        y = round(y + 0.28, 6)
    s.put("IfcStairFlight", "guarded flight", s.across([(12 + a, b) for a, b in [*steps, (y, 0.0)]], (30, 31.2)), "$,$,$,$,$,$")
    s.put("IfcWall", "wall along the guarded flight", s.box((29.8, 30.0), (11, 15), (0.0, 4.0)))
    rise = 0.175 / 0.28
    parapet = [(12.0, 0.0), (14.24, 0.0), (14.24, round(1.175 + rise * 2.24, 6)), (12.0, 1.175)]
    s.put("IfcWall", "parapet along the guarded flight", s.across(parapet, (31.2, 31.3)))
    s.put("IfcRailing", "handrail on the wall", s.swept([(30.05, 12.0, 1.075), (30.05, 13.96, round(1.075 + rise * 1.96, 6))], 0.02), "$,.HANDRAIL.")

    # Windows of both storeys.
    for name, storey, x, z in (("window on the ground", "ground storey", 0, 0.3), ("high window", "upper storey", 3, TOP + 0.9), ("low window", "upper storey", 6, TOP + 0.4)):
        s.put("IfcWindow", name, s.box((x, x + 1), (30, 30.1), (z, z + 1)))
        s.relate("IfcRelContainedInSpatialStructure", storey, [name], parts_last=False)
    return s


def unreadable() -> Scene:
    s = Scene("fall-protection-open")
    s.put("IfcSlab", "floor below", s.box((-5, 15), (-5, 15), (-0.2, 0)), "$,.BASESLAB.")
    s.put("IfcSlab", "gallery", s.box((0, 6), (0, 5), (TOP - DOWN, TOP)), "$,.FLOOR.")
    # A pipe whose bore is as wide as the pipe: no body that can be read.
    line = s.add(f"IFCPOLYLINE((#{s.add('IFCCARTESIANPOINT((0.,0.,5.))')},#{s.add('IFCCARTESIANPOINT((6.,0.,5.))')}))")
    pipe = s.add(f"IFCSWEPTDISKSOLID(#{line},0.02,0.02,$,$)")
    s.put("IfcRailing", "unreadable railing", s._shape(pipe, "AdvancedSweptSolid"), "$,.GUARDRAIL.")
    return s


def test(name: str, title: tuple[str, str], scene: Scene, fails: dict[str, list[str]], open_: dict[str, list[str]]) -> str:
    lines = [f"/// {title[0]}. Written by `scripts/models/fall_protection.py`.", 'amends "@mcs/Tests.pkl"', "", 'schemaVersion = "0.4.0"', ""]
    lines += [f'id = "{name}"', "name {", f'  default = "{title[0]}"', f'  translations {{ ["de"] = "{title[1]}" }}', "}"]
    lines += [f'models {{ new {{ path = "models/{name}.ifc" }} }}', 'mappings { "axioval:mapping.ifc" }', "expect {"]
    for rule in sorted({*fails, *open_}):
        lines.append(f'  ["{rule}"] {{')
        for key, found in (("failed", fails.get(rule, [])), ("notEvaluated", open_.get(rule, []))):
            if found:
                lines.append(f"    {key} {{")
                lines += [f'      "{scene.guid(one)}"  // {one}' for one in found]
                lines.append("    }")
        lines.append("  }")
    return "\n".join([*lines, "}", ""])


def files() -> dict[Path, str]:
    written = {}
    for name, title, stands in (
        ("as-modelled", ("Floors, stairs and windows as modelled", "Decken, Treppen und Fenster wie modelliert"), (0.0, 0.0, 0.0, 0.0)),
        ("moved", ("The same building far from the origin", "Dasselbe Gebäude weit vom Ursprung"), (4510.25, 5380.5, 0.0, 0.0)),
        ("turned", ("The same building turned", "Dasselbe Gebäude gedreht"), (12.0, -7.0, 0.0, 33.7)),
    ):
        scene = building(stands)
        written[TESTS / f"{name}.pkl"] = test(name, title, scene, FAILS, {})
        written[TESTS / f"models/{name}.ifc"] = scene.write()
    scene = unreadable()
    title = ("A railing whose body cannot be read", "Ein Geländer, dessen Körper nicht lesbar ist")
    everything = {"floor-edge-guarded": ["floor below", "gallery"], "railing-openings": ["unreadable railing"], "railing-footholds": ["unreadable railing"]}
    written[TESTS / "unreadable-railing.pkl"] = test("unreadable-railing", title, scene, {}, everything)
    written[TESTS / "models/unreadable-railing.ifc"] = scene.write()
    return written


def main(arguments: list[str]) -> int:
    differs = []
    for file, content in files().items():
        if "--check" not in arguments:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(content, encoding="utf-8")
        elif not file.is_file() or file.read_text(encoding="utf-8") != content:
            differs.append(file)
    for file in differs:
        print(f"{file.relative_to(ROOT)} is not what scripts/models writes", file=sys.stderr)
    return 1 if differs else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
