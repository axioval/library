"""A short way to write composites: expressions, templates, models and tests.

A composite is a rule template that fixes the `requirement` of an `expression`.
What differs between rules is a parameter, which the requirement reads: a value by
`P("limit")`, the objects, the property and the path a rule states by `@name`.

Everything here only writes JSON and IFC files; the engine checks them.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
from dataclasses import dataclass, field
from typing import Any

CAPABILITY = "axioval:capability.expression"
MEASURED, MEMBER = "axioval:measured", "axioval:member"

# Expressions ----------------------------------------------------------------


class E:
    """A node of an expression, with operators to combine it."""

    def __init__(self, node: dict[str, Any]) -> None:
        self.node = node

    def _binary(self, kind: str, other: Any) -> E:
        return E({"kind": kind, "left": self.node, "right": value(other).node})

    def __add__(self, other: Any) -> E:
        return self._binary("add", other)

    def __sub__(self, other: Any) -> E:
        return self._binary("subtract", other)

    def __mul__(self, other: Any) -> E:
        return self._binary("multiply", other)

    def __truediv__(self, other: Any) -> E:
        return self._binary("divide", other)

    def _compare(self, operator: str, other: Any) -> E:
        return E({"kind": "compare", "operator": operator} | self._binary("", other).node | {"kind": "compare"})

    def __le__(self, other: Any) -> E:
        return self._compare("lessThanOrEquals", other)

    def __ge__(self, other: Any) -> E:
        return self._compare("greaterThanOrEquals", other)

    def __lt__(self, other: Any) -> E:
        return self._compare("lessThan", other)

    def __gt__(self, other: Any) -> E:
        return self._compare("greaterThan", other)

    def eq(self, other: Any) -> E:
        return self._compare("equals", other)

    def ne(self, other: Any) -> E:
        return self._compare("notEquals", other)

    def __and__(self, other: Any) -> E:
        return all_of(self, other)

    def __or__(self, other: Any) -> E:
        return any_of(self, other)

    def __invert__(self) -> E:
        return E({"kind": "not", "operand": self.node})

    def called(self, label: str) -> E:
        """The same, named as findings name it."""
        return E(self.node | {"label": label})


def value(of: Any) -> E:
    """A literal, or an expression as it is."""
    if isinstance(of, E):
        return of
    if of is None:
        return E({"kind": "null"})
    kinds = {bool: "boolean", int: "integer", float: "number", str: "string"}
    return E({"kind": "literal", "value": {"type": kinds[type(of)], "value": of}})


def unit(number: float, name: str) -> E:
    return E({"kind": "literal", "value": {"type": "quantity", "value": number, "unit": name}})


def P(name: str) -> E:
    """The value the rule states."""
    return E({"kind": "parameter", "name": name})


def stated(name: str) -> E:
    """The property the rule names, read on the object in scope."""
    return E({"kind": "property", "property": f"@{name}"})


def own(name: str) -> E:
    """The same read on the checked object, inside an aggregate."""
    return E({"kind": "property", "property": f"@{name}", "of": "subject"})


def m(name: str, *, of_subject: bool = False) -> E:
    """A measured value."""
    node = {"kind": "property", "propertySet": MEASURED, "property": name}
    return E(node | ({"of": "subject"} if of_subject else {}))


def f(name: str) -> E:
    """A field of a measured member."""
    return E({"kind": "property", "propertySet": MEMBER, "property": name})


def read(set_: str, name: str, *, of_subject: bool = False) -> E:
    """A property of a reserved set, such as a colour of `axioval:presentation`."""
    node = {"kind": "property", "propertySet": set_, "property": name}
    return E(node | ({"of": "subject"} if of_subject else {}))


def all_of(*parts: Any) -> E:
    return E({"kind": "and", "operands": [value(part).node for part in parts]})


def any_of(*parts: Any) -> E:
    return E({"kind": "or", "operands": [value(part).node for part in parts]})


def implies(when: E, then: E) -> E:
    return E({"kind": "implies", "antecedent": when.node, "consequent": then.node})


def between(operand: E, low: Any, high: Any) -> E:
    return E({"kind": "between", "operand": operand.node, "low": value(low).node, "high": value(high).node})


def defined(operand: E) -> E:
    return E({"kind": "isDefined", "operand": operand.node})


def coalesce(*parts: Any) -> E:
    return E({"kind": "coalesce", "operands": [value(part).node for part in parts]})


def when(condition: E, then: Any, otherwise: Any) -> E:
    return E(
        {
            "kind": "if",
            "branches": [{"when": condition.node, "then": value(then).node}],
            "else": value(otherwise).node,
        }
    )


def call(kind: str, *operands: Any, **more: Any) -> E:
    """`abs`, `sqrt`, `log10` of one; `min` and `max` of several."""
    parts = [value(part).node for part in operands]
    named = {"operands": parts} if kind in ("min", "max", "concat") else {"operand": parts[0]}
    return E({"kind": kind} | named | more)


def power(base: E, exponent: Any) -> E:
    return E({"kind": "power", "base": base.node, "exponent": value(exponent).node})


def as_slope(operand: E, to: str = "ratio", start: str = "angle") -> E:
    return E({"kind": "convertSlope", "operand": operand.node, "from": start, "to": to})


def zone(id_: str, kind: str, key: str) -> E:
    """What a context zone states under a key: the zone of an id, or the one of a kind the object stands in."""
    return E({"kind": "zone", "zone": id_, "standsIn": kind, "value": key})


def rounded(operand: E, step: float = 1e-9) -> E:
    """A number to a step: a share of a count is that count, not its rounding."""
    return E({"kind": "round", "operand": operand.node, "step": value(step).node})


def extract(operand: E, pattern: str) -> E:
    return E({"kind": "extract", "operand": operand.node, "pattern": pattern})


def number(operand: E) -> E:
    return E({"kind": "toNumber", "operand": operand.node})


def minutes(text_: E) -> E:
    """The minutes of a rating written as text: the first number of two or three digits, 90 of `REI 90-M`, 30 of `EI2 30-C5`."""
    return number(extract(text_, "(?:.*?[^0-9])?([0-9]{2,3})(?:[^0-9].*)?"))


def member(name: str) -> dict[str, Any]:
    """The objects a field of the measured member in scope names."""
    return {"kind": "member", "field": name}


# What an aggregate ranges over.


def members(name: str) -> dict[str, Any]:
    return {"kind": "measured", "name": name}


def picked(name: str) -> dict[str, Any]:
    """Every object the rule's selector parameter picks."""
    return {"kind": "selector", "selector": chosen(name)}


def along(*steps: str) -> dict[str, Any]:
    """The objects a path leads to; `@name` walks the steps the rule states."""
    return {"kind": "path", "path": list(steps)}


def chosen(name: str) -> dict[str, Any]:
    """The rule's selector parameter as a selector."""
    return {"kind": "entityType", "objectType": f"@{name}"}


def over(function: str, source: dict[str, Any] | str, of: Any = None, where: dict[str, Any] | None = None) -> E:
    node: dict[str, Any] = {
        "kind": "aggregate",
        "function": function,
        "over": members(source) if isinstance(source, str) else source,
    }
    if where is not None:
        node["where"] = where
    if of is not None:
        node["value"] = value(of).node
    return E(node)


def how_many(source: dict[str, Any] | str, condition: E | None = None, where: dict[str, Any] | None = None) -> E:
    """How many there are, or how many of them the condition holds for."""
    if condition is None:
        return over("count", source, where=where)
    return over("sum", source, when(condition, 1.0, 0.0), where=where)


def pairs(function: str, source: dict[str, Any] | str, by: E, of: E, where: dict[str, Any] | None = None) -> E:
    node = {
        "kind": "pairs",
        "function": function,
        "over": members(source) if isinstance(source, str) else source,
        "by": by.node,
        "value": of.node,
    }
    return E(node | ({"where": where} if where is not None else {}))


def before(operand: E) -> E:
    """The value of the member before, within `pairs`."""
    return E({"kind": "previous", "operand": operand.node})


def least_by(source: dict[str, Any] | str, by: E, of: E) -> E:
    source = members(source) if isinstance(source, str) else source
    return E({"kind": "argmin", "over": source, "by": by.node, "value": of.node})


def most_by(source: dict[str, Any] | str, by: E, of: E) -> E:
    source = members(source) if isinstance(source, str) else source
    return E({"kind": "argmax", "over": source, "by": by.node, "value": of.node})


def lookup(table: str, column: str, steps: dict[str, str] | None = None, **keys: E) -> E:
    node = {
        "kind": "lookup",
        "table": table,
        "keys": {name: key.node for name, key in keys.items()},
        "column": column,
    }
    return E(node | ({"steps": steps} if steps else {}))


def interpolate(table_: str, column: str, key_column: str, key: E, *, clamp: bool = False) -> E:
    """A cell between a table's rows, linearly along a numeric key."""
    node = {"kind": "interpolate", "table": table_, "keyColumn": key_column, "key": key.node, "column": column}
    return E(node | ({"clamp": True} if clamp else {}))


def between_ways(one: E, other: E) -> E:
    """The angle between two plan directions, however many turns apart."""
    apart = call("abs", one - other)
    return call("min", apart, unit(360, "deg") - apart)


def between_axes(one: E, other: E) -> E:
    """The acute angle between two axes, which have no direction."""
    apart = between_ways(one, other)
    return call("min", apart, unit(180, "deg") - apart)


def heading(dx: E, dy: E) -> E:
    """The plan direction of a way, clockwise from plan north, from -180 degrees on."""
    return E({"kind": "atan2", "y": dx.node, "x": dy.node})


# Templates ------------------------------------------------------------------


def text(en: str, de: str) -> dict[str, Any]:
    return {"default": en, "translations": {"de": de}}


@dataclass(frozen=True)
class Parameter:
    """What a rule states: its kind, its name and what it means."""

    kind: str
    name: tuple[str, str]
    help: tuple[str, str]
    required: bool = True
    default: Any = None
    columns: tuple[tuple[str, str, bool, str, str], ...] = ()
    dimension: str | None = None

    def json(self, id_: str) -> dict[str, Any]:
        out: dict[str, Any] = {
            "id": id_,
            "name": text(*self.name),
            "description": text(*self.help),
            "kind": self.kind,
        }
        if self.default is not None:
            out["defaultValue"] = self.default
        if not self.required:
            out["required"] = False
        if self.dimension:
            out["unitDimension"] = self.dimension
        if self.columns:
            out["columns"] = [
                {"id": column, "name": text(en, de), "kind": kind}
                | ({} if required else {"required": False})
                for column, kind, required, en, de in self.columns
            ]
        return out


def _of(kind: str, dimension: str | None = None):
    def parameter(en: str, de: str, help_en: str, help_de: str, *, default: Any = None, optional: bool = False) -> Parameter:
        if isinstance(default, E):
            default = default.node["value"]
        return Parameter(kind, (en, de), (help_en, help_de), default is None and not optional, default, (), dimension)

    return parameter


objects = _of("selector")
#: What a rule picks that leaves an objects parameter out: nothing.
NOTHING = {"type": "selector", "value": {"kind": "not", "operand": {"kind": "all"}}}
length = _of("quantity", "length")
area = _of("quantity", "area")
volume = _of("quantity", "volume")
angle = _of("quantity", "plane_angle")
quantity = _of("quantity")
factor = _of("number")
whole = _of("integer")
flag = _of("boolean")
words = _of("string")
prop = _of("propertyReference")
steps = _of("stringList")
date = _of("date")


def table(en: str, de: str, help_en: str, help_de: str, *columns: tuple[str, str, bool, str, str], optional: bool = False) -> Parameter:
    return Parameter("table", (en, de), (help_en, help_de), not optional, None, columns)


@dataclass
class Composite:
    id: str
    name: tuple[str, str]
    help: tuple[str, str]
    parameters: dict[str, Parameter]
    requirement: E

    def json(self) -> dict[str, Any]:
        return {
            "id": f"axioval:template.{self.id}",
            "name": text(*self.name),
            "description": text(*self.help),
            "capability": CAPABILITY,
            "parameters": {name: parameter.json(name) for name, parameter in self.parameters.items()}
            | {
                "requirement": {
                    "id": "requirement",
                    "name": text("Requirement", "Anforderung"),
                    "description": text(
                        "What has to hold of each selected object, fixed by this template.",
                        "Was für jedes gewählte Objekt gelten muss, von dieser Vorlage festgelegt.",
                    ),
                    "kind": "expression",
                    "defaultValue": {"type": "expression", "value": self.requirement.node},
                    "fixed": True,
                },
                "deviation": Parameter(
                    "expression",
                    ("Deviation", "Abweichung"),
                    (
                        "How far an object misses, for grading its finding by severity.",
                        "Wie weit ein Objekt abweicht, um seinen Befund nach Schwere einzustufen.",
                    ),
                    False,
                ).json("deviation"),
                "message": Parameter(
                    "string",
                    ("Message", "Meldung"),
                    (
                        "The finding's message; `{label}` in it is the value of the part named so.",
                        "Die Meldung des Befunds; `{label}` darin ist der Wert des so benannten Teils.",
                    ),
                    False,
                ).json("message"),
            },
        }


# Models ---------------------------------------------------------------------

_IDS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"


def guid(seed: str) -> str:
    """An IFC GlobalId for a name: the same one every time it is written."""
    number = int.from_bytes(hashlib.sha256(seed.encode()).digest()[:16], "big")
    digits = []
    for _ in range(21):
        number, digit = divmod(number, 64)
        digits.append(_IDS[digit])
    return _IDS[number % 4] + "".join(reversed(digits))


@dataclass
class Scene:
    """A small IFC model, each object named by what it shows."""

    name: str
    schema: str = "IFC4X3_ADD2"
    lines: list[str] = field(default_factory=list)
    ids: dict[str, int] = field(default_factory=dict)
    count: int = 100
    #: Where the whole model stands and how far it is turned: x, y, z and degrees.
    stands: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    #: The heights of the ground beside the model, each kind by its points.
    ground: dict[str, str] = field(default_factory=dict)
    #: The context zones beside it, as GeoJSON features.
    zones: list[dict[str, Any]] = field(default_factory=list)
    #: The scan of what was built, and how far its points may be off.
    scanned: bytes = b""
    scan_accuracy: float = 0.0

    def terrain(self, kind: str, points: list[tuple[float, float, float]], faces: list[tuple[int, int, int]]) -> None:
        """The `original` or the `finished` ground, by its corners and triangles."""
        listed = "".join(f'<P id="{index + 1}">{y!r} {x!r} {z!r}</P>' for index, (x, y, z) in enumerate(points))
        flat = "".join(f"<F>{a + 1} {b + 1} {c + 1}</F>" for a, b, c in faces)
        self.ground[kind] = (
            '<?xml version="1.0"?>\n<LandXML xmlns="http://www.landxml.org/schema/LandXML-1.2" version="1.2">\n'
            '<Units><Metric linearUnit="meter" areaUnit="squareMeter" volumeUnit="cubicMeter"/></Units>\n'
            f'<Surfaces><Surface name="Ground"><Definition surfType="TIN">\n<Pnts>{listed}</Pnts>\n<Faces>{flat}</Faces>\n'
            "</Definition></Surface></Surfaces>\n</LandXML>\n"
        )

    def zone(self, name: str, kind: str, x: tuple[float, float], y: tuple[float, float], **values: Any) -> None:
        """A rectangular context zone in the model's coordinates, with what it states."""
        (x0, x1), (y0, y1) = x, y
        ring = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]
        self.zones.append(
            {
                "type": "Feature",
                "id": name,
                "properties": {"kind": kind} | ({"values": values} if values else {}),
                "geometry": {"type": "Polygon", "coordinates": [ring]},
            }
        )

    def scan(self, points: list[tuple[float, float, float]], accuracy: float) -> None:
        """What was scanned of the built thing: a LAS 1.2 file with points to the tenth of a millimetre."""
        step = 0.0001
        low, high = ([of(point[axis] for point in points) for axis in range(3)] for of in (min, max))
        bounds = [bound for axis in range(3) for bound in (high[axis], low[axis])]
        head = struct.pack(
            "<4sHH16sBB32s32sHHHIIBHI5I3d3d6d",
            b"LASF", 0, 0, bytes(16), 1, 2, b"", b"axioval library", 1, 2026, 227, 227, 0, 0, 20, len(points), len(points), 0, 0, 0, 0, step, step, step, 0.0, 0.0, 0.0, *bounds,
        )
        body = b"".join(struct.pack("<iiiHBBbBH", *(round(of / step) for of in point), 0, 0b001001, 0, 0, 0, 0) for point in points)
        self.scanned = head + body
        self.scan_accuracy = accuracy

    def beside(self) -> dict[str, str | bytes]:
        """The files that lie beside the model, by their names."""
        files: dict[str, str | bytes] = {f"{self.name}-{kind}.xml": text_ for kind, text_ in self.ground.items()}
        if self.zones:
            collection = {
                "type": "FeatureCollection",
                "crs": {"type": "name", "properties": {"name": "axioval:model"}},
                "accuracy": 0,
                "features": self.zones,
            }
            files[f"{self.name}.geojson"] = json.dumps(collection, indent=1) + "\n"
        if self.scanned:
            files[f"{self.name}.las"] = self.scanned
        return files

    def add(self, entity: str) -> int:
        self.count += 1
        self.lines.append(f"#{self.count}={entity};")
        return self.count

    def root(self, kind: str, name: str, *rest: str) -> int:
        """An entity with an identity: its name, no description, `rest`."""
        assert name not in self.ids, name
        entity = self.add(f"{kind}('{guid(self.name + '/' + name)}',$,'{name}',$" + "".join("," + part for part in rest) + ")")
        self.ids[name] = entity
        return entity

    def guid(self, name: str) -> str:
        return guid(self.name + "/" + name)

    def _shape(self, item: int, kind: str) -> int:
        shape = self.add(f"IFCSHAPEREPRESENTATION(#5,'Body','{kind}',(#{item}))")
        return self.add(f"IFCPRODUCTDEFINITIONSHAPE($,$,(#{shape}))")

    def _ring(self, ring: list[tuple[float, float]]) -> str:
        points = ",".join(f"({float(x)!r},{float(y)!r})" for x, y in ring)
        line = self.add(f"IFCCARTESIANPOINTLIST2D(({points}))")
        order = ",".join(str(index % len(ring) + 1) for index in range(len(ring) + 1))
        return f"#{self.add(f'IFCINDEXEDPOLYCURVE(#{line},(IFCLINEINDEX(({order}))),.F.)')}"

    def prism(self, ring: list[tuple[float, float]], low: float, high: float, holes: list[list[tuple[float, float]]] | None = None) -> int:
        """A body over an outline, standing between two heights, with holes through it."""
        curve = self._ring(ring)
        if holes:
            inner = ",".join(self._ring(hole) for hole in holes)
            profile = self.add(f"IFCARBITRARYPROFILEDEFWITHVOIDS(.AREA.,$,{curve},({inner}))")
        else:
            profile = self.add(f"IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,{curve})")
        origin = self.add(f"IFCCARTESIANPOINT((0.,0.,{float(low)!r}))")
        place = self.add(f"IFCAXIS2PLACEMENT3D(#{origin},$,$)")
        solid = self.add(f"IFCEXTRUDEDAREASOLID(#{profile},#{place},#4,{float(high - low)!r})")
        return self._shape(solid, "SweptSolid")

    def across(self, outline: list[tuple[float, float]], x: tuple[float, float]) -> int:
        """A body of one section, drawn in y and z, between two places along x."""
        points = ",".join(f"({float(y)!r},{float(z)!r})" for y, z in outline)
        line = self.add(f"IFCCARTESIANPOINTLIST2D(({points}))")
        order = ",".join(str(index % len(outline) + 1) for index in range(len(outline) + 1))
        curve = self.add(f"IFCINDEXEDPOLYCURVE(#{line},(IFCLINEINDEX(({order}))),.F.)")
        profile = self.add(f"IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,#{curve})")
        origin = self.add(f"IFCCARTESIANPOINT(({float(x[0])!r},0.,0.))")
        axis, ahead = self.add("IFCDIRECTION((1.,0.,0.))"), self.add("IFCDIRECTION((0.,1.,0.))")
        place = self.add(f"IFCAXIS2PLACEMENT3D(#{origin},#{axis},#{ahead})")
        solid = self.add(f"IFCEXTRUDEDAREASOLID(#{profile},#{place},#4,{float(x[1] - x[0])!r})")
        return self._shape(solid, "SweptSolid")

    def mesh(self, points: list[tuple[float, float, float]], faces: list[tuple[int, ...]]) -> int:
        """A body by its corners and its flat faces, wound to look outwards."""
        corners = ",".join(f"({float(x)!r},{float(y)!r},{float(z)!r})" for x, y, z in points)
        listed = self.add(f"IFCCARTESIANPOINTLIST3D(({corners}))")
        flat = ",".join(
            f"({a + 1},{b + 1},{c + 1})" for a, *rest in faces for b, c in zip(rest, rest[1:], strict=False)
        )
        solid = self.add(f"IFCTRIANGULATEDFACESET(#{listed},$,.T.,({flat}),$)")
        return self._shape(solid, "Tessellation")

    def box(self, x: tuple[float, float], y: tuple[float, float], z: tuple[float, float]) -> int:
        (x0, x1), (y0, y1) = x, y
        ring = [(float(a), float(b)) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        return self.prism(ring, z[0], z[1])

    def slanted(self, x: tuple[float, float], y: tuple[float, float], tops: tuple[float, float], thick: float) -> int:
        """A plate whose top rises along x from one height to another."""
        (x0, x1), (y0, y1), (low, high) = x, y, tops
        points = [
            (px, py, top - down)
            for down in (thick, 0.0)
            for px, py, top in ((x0, y0, low), (x1, y0, high), (x1, y1, high), (x0, y1, low))
        ]
        return self.mesh(points, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def swept(self, points: list[tuple[float, float, float]], radius: float) -> int:
        """A round bar or pipe along a line."""
        corners = ",".join(f"({float(x)!r},{float(y)!r},{float(z)!r})" for x, y, z in points)
        line = self.add(f"IFCCARTESIANPOINTLIST3D(({corners}))")
        curve = self.add(f"IFCINDEXEDPOLYCURVE(#{line},$,.F.)")
        solid = self.add(f"IFCSWEPTDISKSOLID(#{curve},{radius!r},$,$,$)")
        return self._shape(solid, "AdvancedSweptSolid")

    def bent(self, start: tuple[float, float, float], before: float, radius: float, degrees: float, after: float, thick: float) -> int:
        """A round bar that runs along x, bends to the left and runs on straight."""
        x, y, z = start
        x += before

        def on_arc(turned: float) -> tuple[float, float, float]:
            sine, cosine = turn(turned)
            return round(x + radius * sine, 9), round(y + radius * (1 - cosine), 9), z

        sine, cosine = turn(degrees)
        end = on_arc(degrees)
        points = [start, (x, y, z), on_arc(degrees / 2), end, (round(end[0] + after * cosine, 9), round(end[1] + after * sine, 9), z)]
        corners = ",".join(f"({float(a)!r},{float(b)!r},{float(c)!r})" for a, b, c in points)
        line = self.add(f"IFCCARTESIANPOINTLIST3D(({corners}))")
        parts = "IFCLINEINDEX((1,2)),IFCARCINDEX((2,3,4)),IFCLINEINDEX((4,5))"
        curve = self.add(f"IFCINDEXEDPOLYCURVE(#{line},({parts}),.F.)")
        solid = self.add(f"IFCSWEPTDISKSOLID(#{curve},{thick!r},$,$,$)")
        return self._shape(solid, "AdvancedSweptSolid")

    def port(self, element: str, flow: str, at_: tuple[float, float, float]) -> int:
        """Where flow enters (`SINK`) or leaves (`SOURCE`) an element."""
        place = self.placed(*at_)
        name = f"{flow.lower()} of {element}"
        port = self.root("IFCDISTRIBUTIONPORT", name, "$", place, "$", f".{flow}.", ".PIPE.", ".DOMESTICCOLDWATER.")
        self.add(f"IFCRELNESTS('{self.guid('nests ' + name)}',$,$,$,#{self.ids[element]},(#{port}))")
        return port

    def joins(self, first: str, second: str) -> None:
        """Flow leaves one element and enters another."""
        out, in_ = self.ids[f"source of {first}"], self.ids[f"sink of {second}"]
        self.add(f"IFCRELCONNECTSPORTS('{self.guid(f'{first} to {second}')}',$,$,$,#{out},#{in_},$)")

    def placed(self, x: float, y: float, z: float = 0.0, degrees: float = 0.0) -> str:
        """A place for a body drawn about its own origin, turned about the vertical."""
        sine, cosine = turn(degrees)
        origin = self.add(f"IFCCARTESIANPOINT(({float(x)!r},{float(y)!r},{float(z)!r}))")
        ahead = self.add(f"IFCDIRECTION(({cosine!r},{sine!r},0.))")
        axes = self.add(f"IFCAXIS2PLACEMENT3D(#{origin},#4,#{ahead})")
        return f"#{self.add(f'IFCLOCALPLACEMENT(#13,#{axes})')}"

    #: What follows the representation, by the kind of element.
    TAILS = {
        "IFCSPACE": "$,.ELEMENT.,.INTERNAL.,$",
        "IFCDOOR": "$,2.1,1.01,.DOOR.,.SINGLE_SWING_LEFT.,$",
        "IFCWINDOW": "$,1.5,1.0,.WINDOW.,.SINGLE_PANEL.,$",
        "IFCSTAIR": "$,.STRAIGHT_RUN_STAIR.",
        "IFCBUILDING": "$,.ELEMENT.,$,$,$",
        "IFCBUILDINGSTOREY": "$,.ELEMENT.,0.",
        "IFCSITE": "$,.ELEMENT.,$,$,$,$,$",
        "IFCZONE": "$",
        "IFCREINFORCINGBAR": "$,$,$,$,$,.LIGATURE.,$",
    }

    def put(self, kind: str, name: str, body: int | None = None, tail: str | None = None, place: str = "#13") -> int:
        """An element or space with a body, drawn where it stands or in `place`."""
        kind = kind.upper()
        shape = "$" if body is None else f"#{body}"
        return self.root(kind, name, "$", place, shape, self.TAILS.get(kind, "$,$") if tail is None else tail)

    def token(self, kind: str, name: str, tail: str | None = None) -> int:
        """An object whose body says nothing: a small box out of the way of all others."""
        east = float(len(self.ids))
        return self.put(kind, name, self.box((east, east + 0.5), (-500.0, -499.5), (0, 0.5)), tail)

    def relate(self, kind: str, whole: str, parts: list[str], *, parts_last: bool = True) -> None:
        if kind in ("IfcRelVoidsElement", "IfcRelFillsElement"):
            # These relate one to one.
            for part in parts:
                self.add(f"{kind.upper()}('{guid(f'{self.name}/{kind}/{whole}/{part}')}',$,$,$,#{self.ids[whole]},#{self.ids[part]})")
            return
        listed = "(" + ",".join(f"#{self.ids[part]}" for part in parts) + ")"
        if kind.upper().startswith("IFCRELASSIGNS"):
            listed += ",$"
        ends = f"#{self.ids[whole]},{listed}" if parts_last else f"{listed},#{self.ids[whole]}"
        self.add(f"{kind.upper()}('{guid(f'{self.name}/{kind}/{whole}/{parts}')}',$,$,$,{ends})")

    def bounds(self, space: str, element: str) -> None:
        """Says that an element, such as a door, bounds a space."""
        identity = guid(f"{self.name}/bounds/{space}/{element}")
        self.add(
            f"IFCRELSPACEBOUNDARY('{identity}',$,$,$,#{self.ids[space]},#{self.ids[element]},$,.PHYSICAL.,.INTERNAL.)"
        )

    def states(self, name: str, **properties: Any) -> None:
        """Properties of an object, in one set of the test's own."""
        stated = [
            self.add(f"IFCPROPERTYSINGLEVALUE('{key}',$,{_value(of)},$)") for key, of in properties.items()
        ]
        listed = ",".join(f"#{one}" for one in stated)
        identity = f"{self.name}/{name}/{sorted(properties)}"
        whole = self.add(f"IFCPROPERTYSET('{guid(identity + '/set')}',$,'Example',$,({listed}))")
        self.add(f"IFCRELDEFINESBYPROPERTIES('{guid(identity)}',$,$,$,(#{self.ids[name]}),#{whole})")

    def alignment(
        self,
        name: str,
        start: tuple[float, float, float],
        plan: list[tuple[float, float, float]],
        profile: list[tuple[float, float, float]] | None = None,
        cant: list[tuple[float, float, float]] | None = None,
        heading: float = 0.0,
        gauge: float = 1.5,
    ) -> None:
        """A line of a road or railway.

        `plan` states for each element its length and the curvature at both
        ends, positive to the left; `profile` its length and both gradients;
        `cant` its length and how far one rail lies above the other at both ends.
        """
        x, y, z = start
        ahead = math.radians(heading)
        nested = []

        def layout(kind: str, segments: list[str], *rest: str) -> None:
            parts = []
            for index, segment in enumerate(segments):
                law = self.add(segment)
                parts.append(self.root("IFCALIGNMENTSEGMENT", f"{kind} {index} of {name}", "$", "$", "$", f"#{law}"))
            whole = self.root(f"IFCALIGNMENT{kind.upper()}", f"{kind} of {name}", "$", "$", "$", *rest)
            listed = ",".join(f"#{part}" for part in parts)
            self.add(f"IFCRELNESTS('{self.guid(f'nests {kind} of {name}')}',$,$,$,#{whole},({listed}))")
            nested.append(f"#{whole}")

        def radius(curvature: float) -> str:
            return repr(round(1 / curvature, 9)) if curvature else "0."

        segments = []
        for long, first, last in [*plan, (0.0, 0.0, 0.0)]:
            kind = "LINE" if not first and not last else "CIRCULARARC" if first == last else "CLOTHOID"
            point = self.add(f"IFCCARTESIANPOINT(({round(x, 9)!r},{round(y, 9)!r}))")
            segments.append(f"IFCALIGNMENTHORIZONTALSEGMENT($,$,#{point},{round(ahead, 12)!r},{radius(first)},{radius(last)},{long!r},$,.{kind}.)")
            count = 2000 if first or last else 1
            for index in range(count if long else 0):
                share = (index + 0.5) / count
                middle = ahead + long * (first * share + (last - first) * share * share / 2)
                x += long / count * math.cos(middle)
                y += long / count * math.sin(middle)
            ahead += long * (first + last) / 2
        layout("Horizontal", segments)

        total = sum(long for long, _, _ in plan)
        segments, along_ = [], 0.0
        profile = profile or [(total, 0.0, 0.0)]
        for long, first, last in [*profile, (0.0, profile[-1][2], profile[-1][2])]:
            law = "CONSTANTGRADIENT" if first == last else "PARABOLICARC"
            curve = "$" if first == last else repr(round(long / (last - first), 9))
            segments.append(f"IFCALIGNMENTVERTICALSEGMENT($,$,{along_!r},{long!r},{round(z, 9)!r},{first!r},{last!r},{curve},.{law}.)")
            along_, z = along_ + long, z + long * (first + last) / 2
        layout("Vertical", segments)

        if cant:
            segments, along_ = [], 0.0
            for long, first, last in [*cant, (0.0, cant[-1][2], cant[-1][2])]:
                law = "CONSTANTCANT" if first == last else "LINEARTRANSITION"
                segments.append(f"IFCALIGNMENTCANTSEGMENT($,$,{along_!r},{long!r},0.,0.,{first!r},{last!r},.{law}.)")
                along_ += long
            layout("Cant", segments, repr(gauge))
        line = self.root("IFCALIGNMENT", name, "$", "$", "$", "$")
        self.add(f"IFCRELNESTS('{self.guid('nests ' + name)}',$,$,$,#{line},({','.join(nested)}))")

    def layered(self, name: str, *layers: tuple[str, str, float], axis: int = 2, forward: bool = True) -> None:
        """The material layers of an element along an axis of its placement: category, material, thickness."""
        listed = []
        for category, material, thick in layers:
            of = self.add(f"IFCMATERIAL('{material}',$,$)")
            role = f"'{category}'" if category else "$"
            layer = self.add(f"IFCMATERIALLAYER(#{of},{thick!r},.F.,$,$,{role},$)")
            listed.append(f"#{layer}")
        whole = self.add(f"IFCMATERIALLAYERSET(({','.join(listed)}),'{name}',$)")
        sense = ".POSITIVE." if forward else ".NEGATIVE."
        usage = self.add(f"IFCMATERIALLAYERSETUSAGE(#{whole},.AXIS{axis}.,{sense},0.,$)")
        self.add(f"IFCRELASSOCIATESMATERIAL('{self.guid('layers of ' + name)}',$,$,$,(#{self.ids[name]}),#{usage})")

    def _frame(self) -> list[str]:
        """The placement all others stand in."""
        if self.stands == (0.0, 0.0, 0.0, 0.0):
            return ["#13=IFCLOCALPLACEMENT($,#2);"]
        x, y, z, degrees = self.stands
        sine, cosine = turn(degrees)
        return [
            f"#17=IFCCARTESIANPOINT(({x!r},{y!r},{z!r}));",
            f"#18=IFCDIRECTION(({cosine!r},{sine!r},0.));",
            "#19=IFCAXIS2PLACEMENT3D(#17,#4,#18);",
            "#13=IFCLOCALPLACEMENT($,#19);",
        ]

    def write(self) -> str:
        head = [
            "ISO-10303-21;",
            "HEADER;",
            "FILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');",
            f"FILE_NAME('{self.name}.ifc','2026-12-30T00:00:00',(''),(''),'','','');",
            f"FILE_SCHEMA(('{self.schema}'));",
            "ENDSEC;",
            "DATA;",
            "#1=IFCCARTESIANPOINT((0.,0.,0.));",
            "#2=IFCAXIS2PLACEMENT3D(#1,$,$);",
            "#4=IFCDIRECTION((0.,0.,1.));",
            "#3=IFCDIRECTION((0.,1.));",
            "#5=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#2,#3);",
            "#6=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);",
            "#7=IFCSIUNIT(*,.PLANEANGLEUNIT.,$,.RADIAN.);",
            "#8=IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.);",
            "#9=IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.);",
            "#12=IFCSIUNIT(*,.TIMEUNIT.,$,.SECOND.);",
            "#14=IFCDERIVEDUNITELEMENT(#6,3);",
            "#15=IFCDERIVEDUNITELEMENT(#12,-1);",
            # Units have a name since IFC4.3.
            f"#16=IFCDERIVEDUNIT((#14,#15),.VOLUMETRICFLOWRATEUNIT.,${',$' if self.schema.startswith('IFC4X3') else ''});",
            "#10=IFCUNITASSIGNMENT((#6,#7,#8,#9,#12,#16));",
            f"#11=IFCPROJECT('{guid(self.name)}',$,'{self.name}',$,$,$,$,(#5),#10);",
            *self._frame(),
        ]
        return "\n".join([*head, *self.lines, "ENDSEC;", "END-ISO-10303-21;", ""])


def _value(of: Any) -> str:
    if isinstance(of, bool):
        return f"IFCBOOLEAN(.{'T' if of else 'F'}.)"
    if isinstance(of, tuple):
        kind, number_ = of
        if isinstance(number_, str):
            return f"{kind}('{number_}')"
        return f"{kind}({float(number_)!r})"
    if isinstance(of, (int, float)):
        return f"IFCREAL({float(of)!r})"
    return f"IFCLABEL('{of}')"


def at(east: float, north: float = 0.0):
    """Shifts a pair of ranges, so that each case stands on a place of its own."""

    def shift(x: tuple[float, float], y: tuple[float, float]) -> tuple[tuple[float, float], tuple[float, float]]:
        return (x[0] + east, x[1] + east), (y[0] + north, y[1] + north)

    return shift


def turn(degrees: float) -> tuple[float, float]:
    # Rounded, so that every machine writes the same model.
    return round(math.sin(math.radians(degrees)), 12), round(math.cos(math.radians(degrees)), 12)


# Tests ----------------------------------------------------------------------


@dataclass
class Case:
    """A rule on some objects of the scene, and those it finds or leaves open."""

    composite: str
    on: list[str]
    states: dict[str, Any]
    fails: list[str] = field(default_factory=list)
    open: list[str] = field(default_factory=list)


def names(*of: str) -> dict[str, Any]:
    """Objects of the scene by their names; `*` at an end stands for any text."""
    return {"type": "selector", "value": named(list(of))}


def named(of: list[str]) -> dict[str, Any]:
    one = [
        {
            "kind": "property",
            "propertySet": "axioval:attributes",
            "property": "axioval:test.name",
            "operator": "like" if "*" in name else "equals",
            "value": {"type": "string", "value": name},
        }
        for name in of
    ]
    return one[0] if len(one) == 1 else {"kind": "anyOf", "operands": one}


def q(number_: float, name: str) -> dict[str, Any]:
    return {"type": "quantity", "value": number_, "unit": name}


def reads(name: str) -> dict[str, Any]:
    """A property the scene states, for a rule to name."""
    return {"type": "propertyReference", "propertySet": "axioval:test.set", "property": f"axioval:test.{name}"}


def path(*of: str) -> dict[str, Any]:
    return {"type": "stringList", "value": list(of)}


def cell(of: Any) -> dict[str, Any]:
    if isinstance(of, dict):
        return of
    kinds = {bool: "boolean", int: "integer", float: "number", str: "string"}
    return {"type": kinds[type(of)], "value": of}


def rows(*of: dict[str, Any]) -> dict[str, Any]:
    return {"type": "table", "value": [{key: cell(one) for key, one in row.items()} for row in of]}
