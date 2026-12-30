"""Composites for reach, sight and devices (axioval/library#10)."""

from kit import (
    Case,
    Composite,
    P,
    Scene,
    along,
    angle,
    between,
    between_axes,
    between_ways,
    call,
    chosen,
    coalesce,
    defined,
    f,
    factor,
    heading,
    how_many,
    implies,
    interpolate,
    length,
    lookup,
    m,
    names,
    objects,
    over,
    pairs,
    path,
    before,
    picked,
    prop,
    q,
    quantity,
    reads,
    rows,
    stated,
    steps,
    table,
    whole,
    words,
)


def way(en: str, de: str, *, optional: bool = False):
    return steps(f"Path to the {en}", f"Weg zu {de}", "The relationship steps from the checked object to them.", "Die Beziehungsschritte vom geprüften Objekt dorthin.", optional=optional)


ROOM = way("space it is in", "dem Raum, in dem es ist")
DEVICES = objects("Devices", "Geräte", "The devices looked for.", "Die gesuchten Geräte.")
REACH = length("Reach", "Reichweite", "How near one has to be.", "Wie nah eines sein muss.")


COMPOSITES = [
    Composite(
        "mounting-height",
        ("Mounting height", "Montagehöhe"),
        (
            "A control, a handle, a sign or a board sits between two heights above the floor of its space.",
            "Ein Bedienelement, ein Griff, ein Schild oder eine Tafel sitzt zwischen zwei Höhen über dem Boden seines Raums.",
        ),
        {
            "way": ROOM,
            "least": length("Lowest edge from", "Unterkante ab", "The least height of its lower edge.", "Die kleinste Höhe der Unterkante.", optional=True),
            "most": length("Upper edge up to", "Oberkante bis", "The greatest height of its upper edge.", "Die größte Höhe der Oberkante.", optional=True),
            "lower_at_most": length("Lower edge up to", "Unterkante bis", "The greatest height of its lower edge.", "Die größte Höhe der Unterkante.", optional=True),
        },
        implies(defined(P("least")), m("sill_height;floor_path=@way") >= P("least")).called("high enough")
        & implies(defined(P("most")), m("sill_height;floor_path=@way") + m("extent_z") <= P("most")).called("low enough")
        & implies(defined(P("lower_at_most")), m("sill_height;floor_path=@way") <= P("lower_at_most")).called("its lower edge low enough"),
    ),
    Composite(
        "placement-in-host",
        ("Placement in its host", "Lage im Bauteil"),
        (
            "An opening, a socket or a pipe keeps distances from the ends and the edges of the wall, slab or beam it sits in.",
            "Eine Öffnung, eine Dose oder ein Rohr hält Abstände von den Enden und Rändern der Wand, Decke oder des Trägers ein, in dem es sitzt.",
        ),
        {
            "way": way("host", "dem Bauteil"),
            "ends": length("Distance from the ends", "Abstand von den Enden", "The least distance from either end of the host.", "Der kleinste Abstand von beiden Enden des Bauteils."),
            "edges": length("Distance from the edges", "Abstand von den Rändern", "The least distance from its other edges.", "Der kleinste Abstand von seinen übrigen Rändern."),
            "along": words("Axis of the length", "Achse der Länge", "`extrusion` where the host is drawn along its length, `profile-x` where upwards from its plan.", "`extrusion`, wo das Bauteil entlang seiner Länge gezeichnet ist, `profile-x`, wo aus seinem Grundriss nach oben."),
            "up": words("Axis of the height", "Achse der Höhe", "`profile-y`, or `extrusion` where the host is drawn upwards from its plan.", "`profile-y`, oder `extrusion`, wo das Bauteil aus seinem Grundriss nach oben gezeichnet ist."),
        },
        over("all", "opening_placements;host_path=@way;length_axis=@along;height_axis=@up", f("inside") & coalesce(f("end_distance") >= P("ends"), True) & (f("edge_distance") >= P("edges"))),
    ),
    Composite(
        "device-if-size",
        ("A device above a size", "Ein Gerät ab einer Größe"),
        (
            "An object above a size, a slope or an amount has a device within reach, such as a handrail, a barrier or a detector.",
            "Ein Objekt ab einer Größe, einer Neigung oder einer Menge hat ein Gerät in Reichweite, etwa einen Handlauf, eine Umwehrung oder einen Melder.",
        ),
        {
            "value": prop("Value", "Wert", "What decides: a stated or measured value.", "Was entscheidet: ein angegebener oder gemessener Wert."),
            "above": quantity("Above", "Über", "The value above which it needs one.", "Der Wert, ab dem es eines braucht."),
            "devices": DEVICES,
            "reach": REACH,
            "number": whole("Number", "Anzahl", "How many it needs.", "Wie viele es braucht."),
        },
        implies(stated("value") > P("above"), m("count_within;to=@devices;radius=@reach") >= P("number")),
    ),
    Composite(
        "sector-coverage",
        ("Coverage by devices with a field", "Abdeckung durch Geräte mit Wirkfeld"),
        (
            "Devices with a field of view or throw, sprinklers, cameras, detectors, cover a share of an area.",
            "Geräte mit einem Sicht- oder Wurffeld, Sprinkler, Kameras, Melder, decken einen Anteil einer Fläche ab.",
        ),
        {
            "devices": DEVICES,
            "range": length("Range", "Reichweite", "How far each device works.", "Wie weit jedes Gerät wirkt."),
            "field": angle("Angle of the field", "Öffnungswinkel", "How far its field opens in all; all round without it.", "Wie weit sein Feld insgesamt offen ist; ohne Angabe rundum.", optional=True),
            "axis": words("Axis of the field", "Achse des Felds", "The axis of the device its field follows: `own_x`, `own_y`, `minus_x` or `minus_y`.", "Die Achse des Geräts, der sein Feld folgt: `own_x`, `own_y`, `minus_x` oder `minus_y`.", optional=True),
            "blockers": objects("Blockers", "Hindernisse", "What cuts the view: walls, shelves.", "Was die Sicht nimmt: Wände, Regale.", optional=True),
            "share": factor("Share", "Anteil", "The least share covered, 1 for all of it.", "Der kleinste abgedeckte Anteil, 1 für die ganze Fläche."),
        },
        m("effective_share;sources=@devices;mode=disc;range=@range;field_angle=@field;field_axis=@axis;blockers=@blockers").called("covered share") >= P("share"),
    ),
    Composite(
        "seat-to-target-view",
        ("View from a seat", "Sicht von einem Platz"),
        (
            "A seat sees a board, a screen or a stage from within a distance and an angle to the direction it faces.",
            "Ein Platz sieht eine Tafel, eine Leinwand oder eine Bühne aus höchstens einer Entfernung und einem Winkel zu der Richtung, in die sie zeigt.",
        ),
        {
            "targets": objects("Targets", "Ziele", "What is looked at: each of them.", "Worauf geblickt wird: jedes davon."),
            "axis": words("Axis of the target", "Achse des Ziels", "The axis it faces along: `own_x` or `own_y`.", "Die Achse, entlang der es zeigt: `own_x` oder `own_y`."),
            "distance": length("Greatest distance", "Größter Abstand", "From the seat to the target, in plan.", "Vom Platz zum Ziel, im Grundriss."),
            "least": length("Least distance", "Kleinster Abstand", "How near the seat may be.", "Wie nah der Platz sein darf.", optional=True),
            "angle": angle("Greatest angle", "Größter Winkel", "How far to the side of the target's axis the seat may be.", "Wie weit der Platz seitlich der Achse des Ziels sein darf."),
        },
        over(
            "all",
            picked("targets"),
            (m("distance;to=@anchor;projection=horizontal") <= P("distance"))
            & implies(defined(P("least")), m("distance;to=@anchor;projection=horizontal") >= P("least"))
            & (between_ways(heading(m("x", of_subject=True) - m("x"), m("y", of_subject=True) - m("y")), m("bearing;axis=@axis")) <= P("angle")),
        ),
    ),
    Composite(
        "view-and-sky",
        ("View and sky", "Ausblick und Himmel"),
        (
            "A room has a wide enough view outside, reaching far enough through some window, and sees the sky from a share of its floor.",
            "Ein Raum hat einen ausreichend weiten Ausblick, der durch ein Fenster weit genug reicht, und sieht von einem Anteil seines Bodens den Himmel.",
        ),
        {
            "windows": objects("Windows", "Fenster", "The windows looked through.", "Die Fenster, durch die geblickt wird."),
            "obstacles": objects("Obstacles", "Hindernisse", "What stands outside.", "Was draußen steht.", optional=True),
            "at": objects("Places", "Orte", "The places looked from; every place of the floor half a metre off its walls without it.", "Die Orte, von denen geblickt wird; ohne Angabe jede Stelle des Bodens einen halben Meter von den Wänden.", optional=True),
            "angle": angle("Least angle", "Kleinster Winkel", "The horizontal angle of the view.", "Der waagerechte Winkel des Ausblicks.", optional=True),
            "distance": length("Least distance", "Kleinste Entfernung", "How far the view reaches through some window.", "Wie weit der Ausblick durch ein Fenster reicht.", optional=True),
            "sky": factor("Least share with sky", "Kleinster Anteil mit Himmel", "The share of the floor from which some sky is seen.", "Der Anteil des Bodens, von dem etwas Himmel zu sehen ist.", optional=True),
        },
        implies(defined(P("angle")), m("view_angle;windows=@windows;at=@at") >= P("angle")).called("wide enough")
        & implies(defined(P("distance")), over("any", "window_views;windows=@windows;obstacles=@obstacles", coalesce(f("distance") >= P("distance"), True))).called("far enough")
        & implies(defined(P("sky")), m("sky_share;windows=@windows;obstacles=@obstacles") >= P("sky")).called("sky from enough of the floor"),
    ),
    Composite(
        "depth-below-ceiling",
        ("Depth below the ceiling", "Abstand unter der Decke"),
        (
            "A detector, a sprinkler or a light hangs at a depth below the ceiling that follows the height of its room by a table.",
            "Ein Melder, ein Sprinkler oder eine Leuchte hängt in einem Abstand unter der Decke, der nach einer Tabelle der Höhe seines Raums folgt.",
        ),
        {
            "way": ROOM,
            "ceilings": objects("Ceilings", "Decken", "The ceilings or slabs above it.", "Die Decken darüber."),
            "depths": table("Depths", "Abstände", "The bounds up to each height of the room; a row without one holds beyond the last.", "Die Grenzen bis zu jeder Raumhöhe; eine Zeile ohne Höhe gilt darüber hinaus.", ("height", "quantity", False, "Room height up to", "Raumhöhe bis"), ("least", "quantity", True, "At least", "Mindestens"), ("most", "quantity", True, "At most", "Höchstens")),
        },
        between(
            m("distance;to=@ceilings;projection=vertical;direction=above").called("depth"),
            lookup("depths", "least", {"height": "upTo"}, height=over("max", along("@way"), m("extent_z"))),
            lookup("depths", "most", {"height": "upTo"}, height=over("max", along("@way"), m("extent_z"))),
        ),
    ),
    Composite(
        "luminance-contrast",
        ("Contrast of luminance", "Leuchtdichtekontrast"),
        (
            "The colour an object is shown in differs enough in luminance from that of its surroundings: (L1 - L2) / (L1 + L2), from the sRGB colours of the model.",
            "Die Farbe, in der ein Objekt dargestellt ist, unterscheidet sich in der Leuchtdichte genug von der seiner Umgebung: (L1 - L2) / (L1 + L2), aus den sRGB-Farben des Modells.",
        ),
        {
            "way": way("surroundings", "der Umgebung"),
            "surroundings": objects("Surroundings", "Umgebung", "What it stands out against: each of them.", "Wovon es sich abhebt: jedes davon."),
            "contrast": factor("Least contrast", "Kleinster Kontrast", "Between 0 and 1.", "Zwischen 0 und 1."),
        },
        over(
            "all",
            along("@way"),
            call("abs", m("luminance") - m("luminance", of_subject=True)) >= P("contrast") * (m("luminance") + m("luminance", of_subject=True)),
            where=chosen("surroundings"),
        ),
    ),
    Composite(
        "orientation-to-window",
        ("Orientation to windows", "Ausrichtung zu Fenstern"),
        (
            "A screen, a desk or a row of lights stands at an angle between bounds to the direction the windows of its room face.",
            "Ein Bildschirm, ein Tisch oder eine Leuchtenreihe steht in einem Winkel zwischen Grenzen zu der Richtung, in die die Fenster seines Raums zeigen.",
        ),
        {
            "axis": words("Axis", "Achse", "The axis of the object: `own_x`, `own_y` or `long`, its longer side.", "Die Achse des Objekts: `own_x`, `own_y` oder `long`, die längere Seite."),
            "way": way("windows of its room", "den Fenstern seines Raums"),
            "windows": objects("Windows", "Fenster", "The windows that count.", "Die Fenster, die zählen."),
            "least": angle("Least angle", "Kleinster Winkel", "Between the axis and the way the windows face: 0 where it looks straight at them.", "Zwischen der Achse und der Blickrichtung der Fenster: 0, wo sie gerade darauf zeigt."),
            "most": angle("Greatest angle", "Größter Winkel", "At most a right angle.", "Höchstens ein rechter Winkel."),
        },
        over("all", along("@way"), between(between_axes(m("bearing;axis=@axis", of_subject=True), m("azimuth;reference=project_north")), P("least"), P("most")), where=chosen("windows")),
    ),
    Composite(
        "sightline-over-rows",
        ("Sight over the rows in front", "Sicht über die vorderen Reihen"),
        (
            "From the eye in each row the line to the foot of a screen or stage passes a clearance above the eye in the row before.",
            "Vom Auge jeder Reihe führt die Linie zum Fuß einer Leinwand oder Bühne um eine Überhöhung über dem Auge der vorderen Reihe vorbei.",
        ),
        {
            "seats": objects("Seats", "Plätze", "One seat of each row, one behind another.", "Ein Platz je Reihe, einer hinter dem anderen."),
            "eye": length("Height of the eye", "Augenhöhe", "Above the foot of the seat.", "Über dem Fuß des Platzes."),
            "clearance": length("Clearance", "Überhöhung", "How far above the eye in front the line passes.", "Um wie viel die Linie über dem vorderen Auge verläuft."),
        },
        pairs(
            "all",
            picked("seats"),
            m("distance;to=@anchor;projection=horizontal"),
            m("bottom", of_subject=True)
            + (m("bottom") + P("eye") - m("bottom", of_subject=True)) * (before(m("distance;to=@anchor;projection=horizontal")) / m("distance;to=@anchor;projection=horizontal"))
            >= before(m("bottom")) + P("eye") + P("clearance"),
        ),
    ),
    Composite(
        "clearance-by-distance-table",
        ("Size of obstacles by distance", "Größe von Hindernissen nach Abstand"),
        (
            "The nearer an obstacle stands to a sprinkler, a detector or an outlet, the smaller it is, by a table that is read between its rows.",
            "Je näher ein Hindernis an einem Sprinkler, einem Melder oder einem Auslass steht, desto kleiner ist es, nach einer Tabelle, die zwischen ihren Zeilen gelesen wird.",
        ),
        {
            "obstacles": objects("Obstacles", "Hindernisse", "The obstacles beside it.", "Die Hindernisse daneben."),
            "size": prop("Size", "Größe", "What of an obstacle counts: a stated or measured length.", "Was an einem Hindernis zählt: eine angegebene oder gemessene Länge."),
            "within": length("Within", "Innerhalb", "Farther obstacles do not count.", "Weiter entfernte Hindernisse zählen nicht."),
            "sizes": table("Sizes", "Größen", "The greatest size at each distance.", "Die größte Größe in jedem Abstand.", ("distance", "quantity", True, "Distance", "Abstand"), ("size", "quantity", True, "Greatest size", "Größte Größe")),
        },
        over(
            "none",
            picked("obstacles"),
            (m("distance;to=@anchor;projection=horizontal") < P("within"))
            & (stated("size") > interpolate("sizes", "size", "distance", m("distance;to=@anchor;projection=horizontal"), clamp=True)),
        ),
    ),
    Composite(
        "device-near-each",
        ("A device beside each object", "Ein Gerät bei jedem Objekt"),
        (
            "Beside each object of one kind stand enough of another within reach: a light at an exit, an outlet at a desk, a tap at a hose.",
            "Bei jedem Objekt einer Art stehen genug einer anderen in Reichweite: eine Leuchte am Ausgang, eine Steckdose am Tisch, ein Hahn am Schlauch.",
        ),
        {
            "devices": DEVICES,
            "reach": REACH,
            "number": whole("Number", "Anzahl", "How many there have to be.", "Wie viele es sein müssen."),
        },
        m("count_within;to=@devices;radius=@reach") >= P("number"),
    ),
    Composite(
        "device-per-bay",
        ("A device in each bay", "Ein Gerät in jedem Feld"),
        (
            "A ceiling with joists deeper than a limit has at least as many devices as bays between them.",
            "Eine Decke mit Unterzügen, die tiefer als eine Grenze sind, hat mindestens so viele Geräte wie Felder dazwischen.",
        ),
        {
            "joists": objects("Joists", "Unterzüge", "The joists or beams below the ceiling.", "Die Unterzüge oder Balken unter der Decke."),
            "way": way("joists", "den Unterzügen"),
            "depth": length("Depth", "Tiefe", "The depth above which each bay counts.", "Die Tiefe, ab der jedes Feld zählt."),
            "spacing": length("Greatest spacing", "Größter Abstand", "How far apart joists still make a bay.", "Bis zu welchem Abstand Unterzüge noch ein Feld bilden."),
            "devices": DEVICES,
            "reach": REACH,
        },
        implies(
            over("max", along("@way"), m("extent_z"), where=chosen("joists")) > P("depth"),
            m("count_within;to=@devices;radius=@reach") * 1.0 >= how_many("parallel_pairs;members=@joists;member_path=@way;angle_tolerance=5;reach=@spacing", f("distance") <= P("spacing")),
        ),
    ),
    Composite(
        "sill-and-head-height",
        ("Height of sill and head", "Brüstungs- und Sturzhöhe"),
        (
            "The sill and the head of a window lie at stated heights above the floor.",
            "Brüstung und Sturz eines Fensters liegen in angegebenen Höhen über dem Boden.",
        ),
        {
            "way": way("spaces it is of", "den Räumen, zu denen es gehört"),
            "least_sill": length("Sill at least", "Brüstung mindestens", "The least height of the sill.", "Die kleinste Brüstungshöhe.", optional=True),
            "most_sill": length("Sill at most", "Brüstung höchstens", "The greatest height of the sill.", "Die größte Brüstungshöhe.", optional=True),
            "least_head": length("Head at least", "Sturz mindestens", "The least height of the head.", "Die kleinste Sturzhöhe.", optional=True),
        },
        implies(defined(P("least_sill")), m("sill_height;floor_path=@way") >= P("least_sill")).called("sill high enough")
        & implies(defined(P("most_sill")), m("sill_height;floor_path=@way") <= P("most_sill")).called("sill low enough")
        & implies(defined(P("least_head")), m("sill_height;floor_path=@way") + m("extent_z") >= P("least_head")).called("head high enough"),
    ),
    Composite(
        "spacing-to-height",
        ("Spacing by height", "Abstand nach Höhe"),
        (
            "The spacing of a row of lights, outlets or sprinklers in a room stays within a multiple of their height above a plane.",
            "Der Abstand einer Reihe von Leuchten, Auslässen oder Sprinklern in einem Raum bleibt innerhalb eines Vielfachen ihrer Höhe über einer Ebene.",
        ),
        {
            "devices": DEVICES,
            "way": way("devices", "den Geräten"),
            "along": words("Along", "Entlang", "The axis of the room the row runs along: `own_x`, `own_y` or `long`.", "Die Achse des Raums, entlang der die Reihe verläuft: `own_x`, `own_y` oder `long`."),
            "plane": length("Height of the plane", "Höhe der Ebene", "The height of the working plane above the floor.", "Die Höhe der Nutzebene über dem Boden."),
            "factor": factor("Factor", "Faktor", "How many times the height the spacing may be.", "Das Wievielfache der Höhe der Abstand sein darf."),
        },
        over("none", "line_spacing;members=@devices;member_path=@way;along=@along", defined(f("gap")) & (f("gap") > P("factor") * (over("min", along("@way"), m("bottom"), where=chosen("devices")) - m("bottom") - P("plane")))),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("reach")
PROPERTIES = {"power": ("number", None)}
s = SCENE
IN = path("axioval:derived.contained-in-space;horizontal=0.3")
HAS = path("axioval:derived.contained-in-space;horizontal=0.3:backward")
T = lambda of: {"type": "string", "value": of}  # noqa: E731
N = lambda of: {"type": "number", "value": of}  # noqa: E731
I = lambda of: {"type": "integer", "value": of}  # noqa: E731, E741


def room(name: str, east: float, north: float, wide: float = 6.0, deep: float = 4.0, high: float = 3.0) -> None:
    s.put("IfcSpace", name, s.box((east, east + wide), (north, north + deep), (0, high)))


def thing(kind: str, name: str, x: float, y: float, z: float, size: float = 0.1, high: float | None = None) -> None:
    s.put(kind, name, s.box((0, size), (0, size), (0, high or size)), place=s.placed(x, y, z))


# Switches at 0.85 m, 1.4 m and 0.3 m.
room("room with switches", 0, 0)
for name, x, z in (("switch within reach", 1, 0.85), ("switch too high", 2, 1.4), ("switch too low", 3, 0.3)):
    thing("IfcSwitchingDevice", name, x, 0.02, z)

# A wall with an opening well inside and one at its end.
s.put("IfcWall", "wall with openings", s.box((20, 30), (0, 0.3), (0, 3)))
for name, x in (("opening inside", 24.0), ("opening at the end", 20.1)):
    s.put("IfcOpeningElement", name, s.box((x, x + 1), (0, 0.3), (1, 2)), "$,.OPENING.")
    s.relate("IfcRelVoidsElement", "wall with openings", [name])

# Ramps with and without a handrail.
for name, east, rise in (("ramp with rail", 40, 0.6), ("ramp without rail", 60, 0.6), ("gentle ramp", 80, 0.1)):
    s.put("IfcSlab", name, s.slanted((east, east + 10), (0, 2), (0, rise), 0.2))
s.put("IfcRailing", "rail of the ramp", s.box((40, 50), (2.0, 2.05), (0, 1.6)), "$,.HANDRAIL.")

# Two halls of 6 m by 4 m, one with a detector in its middle, one with it aside.
for name, east, x in (("hall covered", 0, 3.0), ("hall uncovered", 20, 0.5)):
    room(name, east, 20)
    thing("IfcSensor", f"detector of {name}", east + x, 22, 2.8)

# A screen looking north and seats before it.
s.put("IfcAudioVisualAppliance", "screen", s.box((-2, 2), (-0.05, 0), (0.5, 2.5)), place=s.placed(10, 40))
for name, x, y in (("seat in view", 11, 45), ("seat too far", 10, 60), ("seat aside", 18, 42)):
    s.put("IfcFurniture", name, s.box((-0.25, 0.25), (0, 0.5), (0, 0.9)), place=s.placed(x, y))

# Rooms with a window and a wall 30 m or 4 m before it.
for name, east, far in (("room with a view", 0, 30.0), ("room before a wall", 60, 4.0)):
    room(name, east, 120, wide=4.0, deep=5.0, high=2.8)
    s.put("IfcWindow", f"window of {name}", s.box((east + 0.5, east + 3.5), (119.7, 119.8), (0.8, 2.4)))
    s.put("IfcWall", f"wall before {name}", s.box((east - 20, east + 24), (119.7 - far - 0.2, 119.7 - far), (0, 9)))

# Detectors below ceilings of a low room and a high one.
for name, east, high, depth in (("low", 0, 3.0, 0.1), ("high", 20, 8.0, 0.1), ("high hung", 40, 8.0, 0.4)):
    room(f"{name} room", east, 140, high=high)
    s.put("IfcSlab", f"ceiling over {name}", s.box((east, east + 6), (140, 144), (high, high + 0.2)))
    thing("IfcSensor", f"smoke detector {name}", east + 3, 142, high - depth - 0.1)


def painted(kind: str, name: str, box: int, colour: tuple[float, float, float]) -> None:
    """An element shown in a colour."""
    s.put(kind, name, box)
    red, green, blue = colour
    rgb = s.add(f"IFCCOLOURRGB($,{red!r},{green!r},{blue!r})")
    shading = s.add(f"IFCSURFACESTYLESHADING(#{rgb},$)")
    style = s.add(f"IFCSURFACESTYLE('{name}',.BOTH.,(#{shading}))")
    # The solid is what the shape two entities before the element holds.
    solid = box - 2
    s.add(f"IFCSTYLEDITEM(#{solid},(#{style}),$)")


painted("IfcWall", "white wall", s.box((0, 6), (160, 160.2), (0, 3)), (0.95, 0.95, 0.95))
painted("IfcDoor", "dark door", s.box((1, 2), (160.2, 160.25), (0, 2.1)), (0.1, 0.1, 0.3))
painted("IfcDoor", "pale door", s.box((3, 4), (160.2, 160.25), (0, 2.1)), (0.85, 0.85, 0.85))
for door in ("dark door", "pale door"):
    connection = s.add(
        f"IFCRELCONNECTSELEMENTS('{s.guid('link ' + door)}',$,$,$,$,#{s.ids[door]},#{s.ids['white wall']})"
    )

# Desks across and along the way a window looks.
room("office", 0, 180, wide=8.0, deep=8.0)
s.put("IfcWindow", "office window", s.box((1, 7), (179.8, 179.9), (0.8, 2.4)))
s.bounds("office", "office window")
for name, x, degrees in (("desk across", 2.0, 0.0), ("desk along", 6.0, 90.0)):
    s.put("IfcFurniture", name, s.box((-0.8, 0.8), (-0.4, 0.4), (0, 0.7)), place=s.placed(x, 184, 0, degrees))

# A stand whose rows rise by 0.4 m, and one that is flat.
for name, east, rise in (("steep", 0, 0.4), ("flat", 40, 0.0)):
    s.put("IfcAudioVisualAppliance", f"pitch of {name}", s.box((east, east + 4), (200, 200.1), (0, 1)))
    for row in range(4):
        north = 206 + 0.9 * row
        s.put("IfcFurniture", f"{name} seat {row}", s.box((east + 1, east + 1.5), (north, north + 0.4), (rise * row, rise * row + 0.8)))

# Sprinklers beside a beam: far enough for its depth, and too near.
for name, east, off in (("sprinkler clear", 0, 1.2), ("sprinkler beside a beam", 20, 0.3)):
    s.put("IfcBeam", f"beam by {name}", s.box((east, east + 0.2), (220, 226), (2.6, 3.0)))
    thing("IfcFireSuppressionTerminal", name, east + 0.2 + off, 223, 2.9, 0.05)

# Desks with a socket and without.
for name, east in (("desk with socket", 0), ("desk without socket", 20)):
    s.put("IfcFurniture", name, s.box((east, east + 1.6), (240, 240.8), (0, 0.7)))
thing("IfcOutlet", "socket", 1.7, 240.2, 0.3)

# Ceilings with three deep joists and two, or one, detectors.
for name, east, count in (("ceiling with detectors", 0, 2), ("ceiling with one detector", 20, 1)):
    s.put("IfcSlab", name, s.box((east, east + 9), (260, 266), (3.0, 3.2)))
    joists = [f"joist {index} of {name}" for index in range(3)]
    for index, joist in enumerate(joists):
        x = east + 1 + 3 * index
        s.put("IfcBeam", joist, s.box((x, x + 0.2), (260, 266), (2.5, 3.0)))
    s.relate("IfcRelAggregates", name, joists)
    for index in range(count):
        thing("IfcSensor", f"bay detector {index} of {name}", east + 2.5 + 3 * index, 263, 2.9)

# Halls with lights 3 m and 6 m apart, 2 m above the plane.
for name, east, spacing in (("lit hall", 0, 3.0), ("patchy hall", 40, 6.0)):
    room(name, east, 280, wide=20.0)
    lights = [f"lamp {index} of {name}" for index in range(3)]
    for index, light in enumerate(lights):
        thing("IfcLightFixture", light, east + 3 + spacing * index, 282, 2.8)

CASES = [
    Case("mounting-height", ["switch *"], {"way": IN, "least": q(0.5, "m"), "most": q(1.05, "m")}, fails=["switch too high", "switch too low"]),
    Case(
        "placement-in-host",
        ["opening inside", "opening at the end"],
        {"way": path("axioval:relationship.voids:backward"), "ends": q(0.5, "m"), "edges": q(0.5, "m"), "along": T("profile-x"), "up": T("extrusion")},
        fails=["opening at the end"],
    ),
    Case(
        "device-if-size",
        ["ramp *", "gentle ramp"],
        {"value": {"type": "propertyReference", "propertySet": "axioval:measured", "property": "slope"}, "above": q(3, "deg"), "devices": names("rail *"), "reach": q(0.1, "m"), "number": I(1)},
        fails=["ramp without rail"],
    ),
    Case("sector-coverage", ["hall *"], {"devices": names("detector *"), "range": q(3.8, "m"), "share": N(0.99)}, fails=["hall uncovered"]),
    Case("sector-coverage", ["hall covered"], {"devices": names("detector *"), "range": q(3.8, "m"), "field": q(180, "deg"), "axis": T("own_x"), "share": N(0.9)}, fails=["hall covered"]),
    Case("seat-to-target-view", ["seat *"], {"targets": names("screen"), "axis": T("own_y"), "distance": q(12, "m"), "angle": q(45, "deg")}, fails=["seat too far", "seat aside"]),
    Case("view-and-sky", ["room with a view", "room before a wall"], {"windows": names("window *"), "obstacles": names("wall before *"), "distance": q(20, "m"), "sky": N(0.5)}, fails=["room before a wall"]),
    Case(
        "depth-below-ceiling",
        ["smoke detector *"],
        {"way": IN, "ceilings": names("ceiling over *"), "depths": rows({"height": q(6, "m"), "least": q(0.03, "m"), "most": q(0.2, "m")}, {"least": q(0.25, "m"), "most": q(0.6, "m")})},
        fails=["smoke detector high"],
    ),
    Case("luminance-contrast", ["dark door", "pale door"], {"way": path("axioval:relationship.connection"), "surroundings": names("white wall"), "contrast": N(0.4)}, fails=["pale door"]),
    Case("orientation-to-window", ["desk across", "desk along"], {"axis": T("own_x"), "way": path("axioval:derived.contained-in-space", "IfcRelSpaceBoundary"), "windows": names("office window"), "least": q(60, "deg"), "most": q(91, "deg")}, fails=["desk along"]),
    Case("sightline-over-rows", ["pitch of steep"], {"seats": names("steep seat *"), "eye": q(1.2, "m"), "clearance": q(0.06, "m")}),
    Case("sightline-over-rows", ["pitch of flat"], {"seats": names("flat seat *"), "eye": q(1.2, "m"), "clearance": q(0.06, "m")}, fails=["pitch of flat"]),
    Case(
        "clearance-by-distance-table",
        ["sprinkler *"],
        {"obstacles": names("beam by *"), "size": {"type": "propertyReference", "propertySet": "axioval:measured", "property": "extent_z"}, "within": q(2, "m"),
         "sizes": rows({"distance": q(0.2, "m"), "size": q(0, "m")}, {"distance": q(1.0, "m"), "size": q(0.5, "m")})},
        fails=["sprinkler beside a beam"],
    ),
    Case("device-near-each", ["desk with socket", "desk without socket"], {"devices": names("socket"), "reach": q(1, "m"), "number": I(1)}, fails=["desk without socket"]),
    Case(
        "device-per-bay",
        ["ceiling with *"],
        {"joists": names("joist *"), "way": path("axioval:relationship.aggregation"), "depth": q(0.3, "m"), "spacing": q(4, "m"), "devices": names("bay detector *"), "reach": q(0.5, "m")},
        fails=["ceiling with one detector"],
    ),
    Case("sill-and-head-height", ["office window", "window of room with a view"], {"way": path("axioval:derived.adjacent-space"), "least_sill": q(0.8, "m"), "least_head": q(2.41, "m")}, fails=["office window", "window of room with a view"]),
    Case("sill-and-head-height", ["office window"], {"way": path("axioval:derived.adjacent-space"), "most_sill": q(0.9, "m"), "least_head": q(2.2, "m")}),
    Case("spacing-to-height", ["lit hall", "patchy hall"], {"devices": names("lamp *"), "way": HAS, "along": T("long"), "plane": q(0.8, "m"), "factor": N(1.6)}, fails=["patchy hall"]),
]
