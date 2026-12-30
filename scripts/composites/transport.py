"""Composites for roads and railways along a line (axioval/library#17)."""

from kit import (
    NOTHING,
    Case,
    Composite,
    P,
    Scene,
    angle,
    before,
    call,
    coalesce,
    defined,
    f,
    factor,
    flag,
    implies,
    length,
    lookup,
    m,
    names,
    objects,
    over,
    pairs,
    path,
    picked,
    prop,
    q,
    quantity,
    reads,
    rows,
    stated,
    steps,
    table,
    unit,
    words,
)

LINES = objects("Other lines", "Andere Achsen", "The lines it crosses or runs beside.", "Die Achsen, die sie kreuzt oder neben denen sie verläuft.")
TO_LINE = steps("Path to the line", "Weg zur Achse", "The relationship steps from the object to its line; the one line of the model without it.", "Die Beziehungsschritte vom Objekt zu seiner Achse; ohne Angabe die eine Achse des Modells.", optional=True)
FROM = length("From", "Von", "The station it begins at; the start of the line without it.", "Die Station, an der es beginnt; ohne Angabe der Anfang der Achse.", optional=True)
TO = length("To", "Bis", "The station it ends at; the end of the line without it.", "Die Station, an der es endet; ohne Angabe das Ende der Achse.", optional=True)
#: The line an object belongs to.
ITS_LINE = "alignment=IfcAlignment;path=@way"
PIECES = "alignment_pieces;from=@from;to=@to;step=@step"
#: What the speed asks of the cant: v^2 / (g r), over the gauge.
NEEDED = P("speed") / unit(1, "m/s") * (P("speed") / unit(1, "m/s")) * call("abs", f("curvature")) / 9.81
CANT = coalesce(f("cant_ratio"), 0.0)
STATION = m("station;" + ITS_LINE)
LIMIT = {"class": coalesce(stated("class"), "")}
ELEMENTS = "alignment_elements;layout=horizontal"
SHARPEST = call("max", call("abs", f("start_curvature")), call("abs", f("end_curvature")))


def limit(column: str):
    return lookup("limits", column, **LIMIT)


def extreme(function: str, of: str):
    return m(f"{function}_along;of={of}")


def number(value: float) -> dict:
    return {"type": "number", "value": value}


COMPOSITES = [
    Composite(
        "combined-alignment",
        ("Speed, bend, cant and gradient together", "Geschwindigkeit, Bogen, Querneigung und Längsneigung zusammen"),
        (
            "At every place of a line the cant and the side force left over suit the speed in the bend, and gradient and cant together are neither too steep nor too flat to drain.",
            "An jeder Stelle einer Achse passen Querneigung und verbleibende Seitenkraft zur Geschwindigkeit im Bogen, und Längs- und Querneigung zusammen sind weder zu steil noch zu flach zum Entwässern.",
        ),
        {
            "from": FROM,
            "to": TO,
            "step": length("Step", "Schritt", "How finely a changing law is cut.", "Wie fein ein veränderliches Gesetz geteilt wird.", default=unit(10, "m")),
            "speed": quantity("Speed", "Geschwindigkeit", "The design speed, such as in m/s.", "Die Entwurfsgeschwindigkeit, etwa in m/s."),
            "deficiency": factor("Greatest deficiency", "Größter Fehlbetrag", "The part of the side force the cant leaves, as a share of the weight: friction on a road, cant deficiency over the gauge on rails.", "Der Teil der Seitenkraft, den die Querneigung übrig lässt, als Anteil des Gewichts: Reibung auf der Straße, Überhöhungsfehlbetrag durch Spurweite auf Schienen."),
            "excess": factor("Greatest excess", "Größter Überschuss", "By how much the cant may be more than needed.", "Um wie viel die Querneigung größer als nötig sein darf.", optional=True),
            "most": factor("Greatest slope", "Größte Schrägneigung", "Of gradient and cant together.", "Aus Längs- und Querneigung zusammen.", optional=True),
            "least": factor("Least slope", "Kleinste Schrägneigung", "The same, so that water runs off.", "Ebenso, damit Wasser abläuft.", optional=True),
        },
        over("none", PIECES, NEEDED - CANT > P("deficiency")).called("enough cant for the speed")
        & implies(defined(P("excess")), over("none", PIECES, CANT - NEEDED > P("excess"))).called("no more cant than needed")
        & implies(defined(P("most")), over("none", PIECES, f("gradient") * f("gradient") + CANT * CANT > P("most") * P("most"))).called("not too steep")
        & implies(defined(P("least")), over("none", PIECES, f("gradient") * f("gradient") + CANT * CANT < P("least") * P("least"))).called("steep enough to drain"),
    ),
    Composite(
        "alignment-value-limit",
        ("Limits along a line", "Grenzwerte entlang einer Achse"),
        (
            "Along a line every bend, gradient, crest, sag and cant stays within the limits of a table for its class.",
            "Entlang einer Achse bleiben jeder Bogen, jede Längsneigung, Kuppe, Wanne und Überhöhung in den Grenzen einer Tabelle für ihre Klasse.",
        ),
        {
            "class": prop("Class", "Klasse", "The class the line states.", "Die Klasse, die die Achse angibt.", optional=True),
            "limits": table(
                "Limits", "Grenzwerte", "One row for each class, or one without a class; what it leaves blank is not asked for.", "Eine Zeile für jede Klasse oder eine ohne Klasse; was sie leer lässt, wird nicht verlangt.",
                ("class", "textPattern", False, "Class", "Klasse"),
                ("radius", "number", False, "Least radius in metres", "Kleinster Radius in Metern"),
                ("gradient", "number", False, "Greatest gradient", "Größte Längsneigung"),
                ("crest", "number", False, "Least crest radius in metres", "Kleinster Kuppenhalbmesser in Metern"),
                ("sag", "number", False, "Least sag radius in metres", "Kleinster Wannenhalbmesser in Metern"),
                ("cant", "quantity", False, "Greatest cant", "Größte Überhöhung"),
            ),
        },
        coalesce(call("max", extreme("max", "curvature"), extreme("min", "curvature") * -1.0) * limit("radius") <= 1.0, True).called("bends wide enough")
        & coalesce(call("max", extreme("max", "gradient"), extreme("min", "gradient") * -1.0) <= limit("gradient"), True).called("gradients flat enough")
        & coalesce(extreme("min", "vertical_curvature") * -1.0 * limit("crest") <= 1.0, True).called("crests round enough")
        & coalesce(extreme("max", "vertical_curvature") * limit("sag") <= 1.0, True).called("sags round enough")
        & coalesce(extreme("max", "cant") <= limit("cant"), True).called("cant low enough"),
    ),
    Composite(
        "interval-along-alignment",
        ("Interval along a line", "Abstand entlang einer Achse"),
        (
            "Along a line objects such as lay-bys, exits, drains and hatches follow one another at distances between bounds.",
            "Entlang einer Achse folgen Objekte wie Nothaltebuchten, Ausgänge, Abläufe und Schächte in Abständen zwischen Grenzen aufeinander.",
        ),
        {
            "objects": objects("Objects", "Objekte", "The objects along the line.", "Die Objekte entlang der Achse."),
            "way": TO_LINE,
            "least": length("At least", "Mindestens", "From one to the next.", "Von einem zum nächsten.", optional=True),
            "most": length("At most", "Höchstens", "From one to the next.", "Von einem zum nächsten.", optional=True),
        },
        pairs(
            "none",
            picked("objects"),
            STATION,
            coalesce(STATION - before(STATION) > P("most"), False) | coalesce(STATION - before(STATION) < P("least"), False),
        ),
    ),
    Composite(
        "width-along-alignment",
        ("Width along a line", "Breite entlang einer Achse"),
        (
            "A lane, a deck or a strip keeps its width and its thickness in every section along a line.",
            "Ein Fahrstreifen, ein Überbau oder ein Streifen hält Breite und Dicke in jedem Schnitt entlang einer Achse.",
        ),
        {
            "line": objects("Line", "Achse", "The line the sections stand square to.", "Die Achse, zu der die Schnitte quer stehen."),
            "from": FROM,
            "to": TO,
            "least": length("Least width", "Kleinste Breite", "In every section.", "In jedem Schnitt.", optional=True),
            "most": length("Greatest width", "Größte Breite", "In every section.", "In jedem Schnitt.", optional=True),
            "thickness": length("Least thickness", "Kleinste Dicke", "From the underside to the top.", "Von der Unterseite bis zur Oberseite.", optional=True),
        },
        over(
            "all",
            "sections_along;alignment=@line;from=@from;to=@to",
            coalesce(f("least_width") >= P("least"), True) & coalesce(f("greatest_width") <= P("most"), True) & coalesce(f("least_height") >= P("thickness"), True),
        ),
    ),
    Composite(
        "clearance-gauge",
        ("Clearance gauge", "Lichtraumprofil"),
        (
            "Nothing reaches into the clearance profile along a line, wider in bends and tilted with the cant where asked.",
            "Nichts ragt in das Lichtraumprofil entlang einer Achse, in Bögen verbreitert und mit der Überhöhung geneigt, wo verlangt.",
        ),
        {
            "bodies": objects("Bodies", "Körper", "What must not reach in.", "Was nicht hineinragen darf."),
            "profile": words("Profile", "Profil", "The corners in metres, left and up from the line, such as `-2:0,2:0,2:4.7,-2:4.7`.", "Die Ecken in Metern, nach links und oben von der Achse, etwa `-2:0,2:0,2:4.7,-2:4.7`."),
            "from": length("From", "Von", "The station it begins at.", "Die Station, an der es beginnt."),
            "to": length("To", "Bis", "The station it ends at.", "Die Station, an der es endet."),
            "step": length("Step", "Schritt", "Between two sections looked at.", "Zwischen zwei betrachteten Schnitten.", default=unit(1, "m")),
            "widening": table("Widening", "Aufweitung", "How much the profile widens in bends from each radius up.", "Um wie viel sich das Profil in Bögen ab jedem Radius aufweitet.", ("radius", "quantity", True, "Radius", "Radius"), ("inner", "quantity", True, "Inner side", "Innenseite"), ("outer", "quantity", True, "Outer side", "Außenseite"), optional=True),
            "cant": flag("With the cant", "Mit der Überhöhung", "Whether it tilts with the rails.", "Ob es sich mit den Schienen neigt.", default={"type": "boolean", "value": False}),
        },
        m("envelope_intrusions;bodies=@bodies;envelope=@profile;from=@from;to=@to;step=@step;widening=@widening;cant=@cant").called("bodies reaching in") <= 0,
    ),
    Composite(
        "length-along-alignment",
        ("Length along a line", "Länge entlang einer Achse"),
        (
            "A platform, a lane, a barrier or a bay is long enough along a line, and begins far enough ahead of what it protects.",
            "Ein Bahnsteig, ein Streifen, eine Schutzeinrichtung oder eine Bucht ist entlang einer Achse lang genug und beginnt weit genug vor dem, was sie schützt.",
        ),
        {
            "way": TO_LINE,
            "length": length("Least length", "Kleinste Länge", "Along the line.", "Entlang der Achse.", optional=True),
            "others": objects("Protected", "Geschützt", "What it stands ahead of.", "Wovor es steht.", optional=True),
            "ahead": length("Ahead", "Vorlauf", "How far it begins before them, against the direction of the line.", "Wie weit es davor beginnt, gegen die Richtung der Achse.", optional=True),
        },
        implies(defined(P("length")), (m("body_station;" + ITS_LINE + ";end=high") - m("body_station;" + ITS_LINE + ";end=low")).called("length") >= P("length")).called("long enough")
        & implies(defined(P("ahead")), over("all", "alignment_distances;to=@others;" + ITS_LINE, f("distance") >= P("ahead"))).called("far enough ahead"),
    ),
    Composite(
        "offset-from-alignment",
        ("Side distance and height from a line", "Seitlicher Abstand und Höhe zur Achse"),
        (
            "An object stands at a distance beside a line and at a height over it, each between bounds.",
            "Ein Objekt steht in einem Abstand neben einer Achse und in einer Höhe über ihr, jeweils zwischen Grenzen.",
        ),
        {
            "way": TO_LINE,
            "least": length("Side distance at least", "Seitenabstand mindestens", "To either side.", "Zu jeder Seite.", optional=True),
            "most": length("Side distance at most", "Seitenabstand höchstens", "To either side.", "Zu jeder Seite.", optional=True),
            "low": length("Height at least", "Höhe mindestens", "Above the gradient line.", "Über der Gradiente.", optional=True),
            "high": length("Height at most", "Höhe höchstens", "Above the gradient line.", "Über der Gradiente.", optional=True),
        },
        implies(defined(P("least")), call("abs", m("offset;" + ITS_LINE)) >= P("least")).called("far enough")
        & implies(defined(P("most")), call("abs", m("offset;" + ITS_LINE)) <= P("most")).called("near enough")
        & implies(defined(P("low")), m("height_above_gradient;" + ITS_LINE) >= P("low")).called("high enough")
        & implies(defined(P("high")), m("height_above_gradient;" + ITS_LINE) <= P("high")).called("low enough"),
    ),
    Composite(
        "sight-field-free",
        ("Free sight field", "Freies Sichtfeld"),
        (
            "Where a line meets others, nothing stands in the field one looks over: so far back on this line, so far along the others.",
            "Wo eine Achse auf andere trifft, steht nichts in dem Feld, über das geblickt wird: so weit zurück auf dieser, so weit entlang der anderen.",
        ),
        {
            "lines": LINES,
            "bodies": objects("Obstacles", "Hindernisse", "What must not stand there.", "Was dort nicht stehen darf."),
            "back": length("Back", "Zurück", "How far before the crossing the eye stands.", "Wie weit vor der Kreuzung das Auge steht."),
            "reach": length("Along the others", "Entlang der anderen", "How far one has to see to either side.", "Wie weit zu jeder Seite zu sehen sein muss."),
            "low": length("Field from", "Feld ab", "The height above the roads it begins at.", "Die Höhe über den Straßen, ab der es beginnt."),
            "high": length("Field to", "Feld bis", "The height it ends at.", "Die Höhe, bei der es endet."),
        },
        over("none", "sight_field_bodies;with=@lines;bodies=@bodies;back=@back;reach=@reach;low=@low;high=@high", True).called("a free field"),
    ),
    Composite(
        "sight-distance-along",
        ("Sight distance along a line", "Sichtweite entlang einer Achse"),
        (
            "From every place of a line one sees a target ahead at the distance needed, or to the end of the line.",
            "Von jeder Stelle einer Achse ist ein Ziel voraus in der nötigen Entfernung zu sehen, oder bis zum Ende der Achse.",
        ),
        {
            "distance": length("Distance", "Entfernung", "The sight needed, such as to stop.", "Die nötige Sichtweite, etwa zum Anhalten."),
            "obstacles": objects("Obstacles", "Hindernisse", "What may hide the target.", "Was das Ziel verdecken kann.", default=NOTHING),
            "from": FROM,
            "to": TO,
            "every": length("Stretch", "Abschnitt", "How long the stretches judged are.", "Wie lang die beurteilten Abschnitte sind.", default=unit(20, "m")),
            "eye": length("Height of the eye", "Augenhöhe", "Above the road.", "Über der Straße."),
            "target": length("Height of the target", "Zielhöhe", "Above the road.", "Über der Straße."),
            "side": length("To the left", "Nach links", "How far left of the line eye and target stand; negative to the right.", "Wie weit links der Achse Auge und Ziel stehen; negativ nach rechts.", default=unit(0, "m")),
        },
        over(
            "none",
            "sight_distances;from=@from;to=@to;every=@every;obstacles=@obstacles;eye_height=@eye;eye_offset=@side;target_height=@target;target_offset=@side;range=@distance",
            f("distance") < call("min", P("distance"), f("ahead")) - unit(0.01, "m"),
        ),
    ),
    Composite(
        "alignment-crossing",
        ("Crossing of two lines", "Kreuzung zweier Achsen"),
        (
            "Two lines cross at an angle that is wide enough, and at the same level or far enough above one another.",
            "Zwei Achsen kreuzen sich in einem genügend großen Winkel und auf gleicher Höhe oder weit genug übereinander.",
        ),
        {
            "lines": LINES,
            "angle": angle("Least angle", "Kleinster Winkel", "Between the two.", "Zwischen beiden.", optional=True),
            "height": length("Least height", "Kleinste Höhe", "Between the two where they pass above one another.", "Zwischen beiden, wo sie übereinander verlaufen.", optional=True),
            "level": length("Same level", "Gleiche Höhe", "Up to this difference they meet at one level.", "Bis zu diesem Unterschied treffen sie sich auf gleicher Höhe.", default=unit(0.05, "m")),
        },
        over("none", "alignment_crossings;with=@lines", coalesce(f("angle") < P("angle"), False)).called("wide enough")
        & over("none", "alignment_crossings;with=@lines", (call("abs", f("height")) > P("level")) & coalesce(call("abs", f("height")) < P("height"), False)).called("high enough"),
    ),
    Composite(
        "alignment-element-sequence",
        ("Sequence of bends", "Folge von Trassierungselementen"),
        (
            "Where one element of a line passes into the next its curvature jumps no more than allowed, and each transition suits the radius it leads to.",
            "Wo ein Element einer Achse in das nächste übergeht, springt die Krümmung nicht mehr als zulässig, und jeder Übergangsbogen passt zu dem Radius, zu dem er führt.",
        ),
        {
            "jump": factor("Greatest jump", "Größter Sprung", "Of the curvature, per metre: 0.001 from a straight to a radius of 1000 m.", "Der Krümmung, je Meter: 0,001 von einer Geraden zu einem Radius von 1000 m."),
            "least": factor("Least parameter", "Kleinster Parameter", "Of a clothoid, as a share of the radius, such as 0.333.", "Einer Klothoide, als Anteil des Radius, etwa 0,333.", optional=True),
            "most": factor("Greatest parameter", "Größter Parameter", "The same.", "Ebenso.", optional=True),
        },
        pairs("none", ELEMENTS, f("index"), call("abs", f("start_curvature") - before(f("end_curvature"))) > P("jump") + 1e-9).called("no jump")
        & implies(defined(P("least")), over("none", ELEMENTS, coalesce(f("clothoid_parameter") / unit(1, "m") * SHARPEST < P("least"), False))).called("transitions long enough")
        & implies(defined(P("most")), over("none", ELEMENTS, coalesce(f("clothoid_parameter") / unit(1, "m") * SHARPEST > P("most"), False))).called("transitions short enough"),
    ),
    Composite(
        "alignment-spacing",
        ("Distance between two lines", "Abstand zweier Achsen"),
        (
            "A line keeps a distance from others along a stretch, between bounds at every place.",
            "Eine Achse hält auf einer Strecke zu anderen an jeder Stelle einen Abstand zwischen Grenzen.",
        ),
        {
            "lines": LINES,
            "from": FROM,
            "to": TO,
            "least": length("At least", "Mindestens", "At every place.", "An jeder Stelle.", optional=True),
            "most": length("At most", "Höchstens", "At every place.", "An jeder Stelle.", optional=True),
        },
        over("none", "alignment_spacing;with=@lines;from=@from;to=@to", coalesce(f("least") < P("least"), False) | coalesce(f("greatest") > P("most"), False)),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("transport")
PROPERTIES = {"class": ("string", None)}
s = SCENE
T = lambda of: {"type": "string", "value": of}  # noqa: E731
N = number
ALONG = path("IfcRelAssignsToProduct:backward")


def belongs(line: str, *things: str) -> None:
    """Says that objects belong to a line."""
    s.relate("IfcRelAssignsToProduct", line, list(things), parts_last=False)


BEND = 1 / 500
# A road through a bend of 500 m, with cant and without.
for name, y, cant in (("canted road", 0, 0.09), ("flat road", 200, 0.0)):
    s.alignment(name, (0, y, 0), [(50.0, 0.0, 0.0), (60.0, 0.0, BEND), (80.0, BEND, BEND)], [(190.0, 0.02, 0.02)], [(50.0, 0.0, 0.0), (60.0, 0.0, cant), (80.0, cant, cant)] if cant else None)
# A line with a wide bend and a tight one, and a steep crest.
s.alignment("gentle line", (0, 400, 0), [(100.0, 0.0, 0.0), (100.0, 1 / 800, 1 / 800)], [(50.0, 0.02, 0.02), (100.0, 0.02, -0.02), (50.0, -0.02, -0.02)])
s.alignment("tight line", (0, 600, 0), [(100.0, 0.0, 0.0), (100.0, 1 / 200, 1 / 200)], [(200.0, 0.01, 0.01)])
s.alignment("bumpy line", (0, 800, 0), [(200.0, 0.0, 0.0)], [(90.0, 0.03, 0.03), (20.0, 0.03, -0.03), (90.0, -0.03, -0.03)])

# Tunnels with exits every 50 m, and with a gap.
for name, y, places in (("tunnel with exits", 1000, (25, 75, 125, 175)), ("tunnel with a gap", 1100, (25, 75, 175))):
    s.alignment(name, (0, y, 0), [(200.0, 0.0, 0.0)])
    exits = [f"exit {index} of {name}" for index in range(len(places))]
    for exit_, place in zip(exits, places, strict=True):
        s.put("IfcDoor", exit_, s.box((-0.5, 0.5), (0, 0.2), (0, 2.1)), place=s.placed(place, y + 4, 0))
    belongs(name, *exits)
    # Lamps 3 m beside the line and 1 m beside it.
    for lamp, side in ((f"lamp clear of {name}", 3.0), (f"lamp close to {name}", 1.0)):
        s.put("IfcLightFixture", lamp, s.box((-0.1, 0.1), (-0.1, 0.1), (0, 0.2)), place=s.placed(60, y - side, 5))
        belongs(name, lamp)

# A road with lanes: of full width, and narrowed; a kerb in its profile and a tree beside it.
s.alignment("street", (0, 1200, 0), [(200.0, 0.0, 0.0)])
s.put("IfcPavement", "full lane", s.box((10, 90), (1200, 1203.5), (-0.2, 0)))
s.put("IfcPavement", "narrowed lane", s.prism([(10.0, 1196.5), (90.0, 1196.5), (90.0, 1200.0), (55.0, 1200.0), (50.0, 1199.2), (45.0, 1200.0), (10.0, 1200.0)], -0.2, 0))
s.put("IfcColumn", "sign post", s.box((150, 150.2), (1201.5, 1201.7), (0, 3)))
s.alignment("free street", (0, 1300, 0), [(200.0, 0.0, 0.0)])
# Works at 120 m, a truck 60 m ahead of them and one 20 m ahead.
s.put("IfcBuildingElementProxy", "works", s.box((120, 150), (1301, 1303), (0, 1)))
for name, x in (("truck far ahead", 50), ("truck close ahead", 92)):
    s.put("IfcVehicle", name, s.box((x, x + 8), (1301, 1303), (0, 3)))
belongs("free street", "works", "truck far ahead", "truck close ahead")

# Side roads that meet a main road square, askew, and pass over it.
s.alignment("main road", (0, 1600, 0), [(400.0, 0.0, 0.0)])
for name, x, heading, high in (("square road", 60, 90.0, 0.0), ("skew road", 180, 30.0, 0.0), ("low flyover", 340, 90.0, 3.0)):
    sine, cosine = (1.0, 0.0) if heading == 90.0 else (0.5, 0.8660254037844386)
    s.alignment(name, (round(x - 50 * cosine, 6), 1600 - 50 * sine, high), [(100.0, 0.0, 0.0)], heading=heading)
s.put("IfcBuildingElementProxy", "hoarding", s.box((160, 162), (1590, 1592), (0, 2)))

# A road over a crest one cannot see beyond, and a level one with a wall beside its bend.
s.alignment("road over a crest", (0, 1800, 0), [(300.0, 0.0, 0.0)], [(140.0, 0.05, 0.05), (20.0, 0.05, -0.05), (140.0, -0.05, -0.05)])
s.alignment("level road", (0, 1900, 0), [(300.0, 0.0, 0.0)])

# Two tracks 4 m apart, and a third 3 m from the second.
for name, y in (("track one", 2000), ("track two", 2004), ("track three", 2007)):
    s.alignment(name, (0, y, 0), [(100.0, 0.0, 0.0)])

SQUARE = {"lines": names("main road")}
FIELD = SQUARE | {"bodies": names("hoarding"), "back": q(20, "m"), "reach": q(40, "m"), "low": q(0.8, "m"), "high": q(2.5, "m")}
PROFILE = {"bodies": names("sign post"), "profile": T("-2:0,2:0,2:4.5,-2:4.5"), "from": q(0, "m"), "to": q(200, "m")}
CASES = [
    Case("combined-alignment", ["canted road", "flat road"], {"speed": q(25, "m/s"), "deficiency": N(0.08)}, fails=["flat road"]),
    Case("combined-alignment", ["canted road"], {"speed": q(25, "m/s"), "deficiency": N(0.2), "most": N(0.05)}, fails=["canted road"]),
    Case("alignment-value-limit", ["gentle line", "tight line", "bumpy line"], {"limits": rows({"radius": 400.0, "gradient": 0.035, "crest": 1000.0})}, fails=["tight line", "bumpy line"]),
    Case("interval-along-alignment", ["tunnel with exits"], {"objects": names("exit * of tunnel with exits"), "way": ALONG, "most": q(60, "m")}),
    Case("interval-along-alignment", ["tunnel with a gap"], {"objects": names("exit * of tunnel with a gap"), "way": ALONG, "most": q(60, "m")}, fails=["tunnel with a gap"]),
    Case("width-along-alignment", ["full lane", "narrowed lane"], {"line": names("street"), "least": q(3.4, "m"), "thickness": q(0.15, "m")}, fails=["narrowed lane"]),
    Case("clearance-gauge", ["street", "free street"], PROFILE, fails=["street"]),
    Case("length-along-alignment", ["works", "truck *"], {"way": ALONG, "length": q(20, "m")}, fails=["truck far ahead", "truck close ahead"]),
    Case("length-along-alignment", ["truck *"], {"way": ALONG, "others": names("works"), "ahead": q(50, "m")}, fails=["truck close ahead"]),
    Case("offset-from-alignment", ["lamp *"], {"way": ALONG, "least": q(2, "m"), "low": q(4.5, "m")}, fails=["lamp close to tunnel with exits", "lamp close to tunnel with a gap"]),
    Case("sight-field-free", ["square road", "skew road"], FIELD, fails=["skew road"]),
    Case("sight-distance-along", ["road over a crest", "level road"], {"distance": q(100, "m"), "eye": q(1, "m"), "target": q(0.5, "m")}, fails=["road over a crest"]),
    Case("alignment-crossing", ["square road", "skew road", "low flyover"], SQUARE | {"angle": q(60, "deg"), "height": q(4.7, "m")}, fails=["skew road", "low flyover"]),
    Case("alignment-element-sequence", ["canted road", "tight line"], {"jump": N(0.0001), "least": N(0.3), "most": N(1.0)}, fails=["tight line"]),
    Case("alignment-spacing", ["track one", "track three"], {"lines": names("track two"), "least": q(3.5, "m")}, fails=["track three"]),
]
