"""Composites for stairs, ladders and guards (axioval/library#11)."""

from kit import (
    NOTHING,
    Case,
    Composite,
    P,
    Scene,
    along,
    before,
    call,
    chosen,
    coalesce,
    defined,
    f,
    how_many,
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
    when,
    whole,
    words,
)

SURFACES = objects("Floors beside it", "Böden daneben", "The floors, stairs and roofs the barrier stands on or beside.", "Die Böden, Treppen und Dächer, auf oder neben denen die Umwehrung steht.")
BAND_FROM = length("Band from", "Bereich ab", "The height above the floor from which it counts.", "Die Höhe über dem Boden, ab der es zählt.")
BAND_TO = length("Band to", "Bereich bis", "The height up to which it counts; without end where left out.", "Die Höhe, bis zu der es zählt; ohne Ende, wo sie fehlt.", optional=True)
RAILS = "rails=@rails;reach_across=@across;reach_above=@above;of=@of"
#: How a going differs from the one below it; none beside a step without one.
CHANGE = f("going") - before(f("going"))

COMPOSITES = [
    Composite(
        "barrier-opening-limit",
        ("Openings in a barrier", "Öffnungen in einer Umwehrung"),
        (
            "No sphere of a size passes a railing, grating or parapet within a band of heights, and the gap below it stays small.",
            "Keine Kugel einer Größe passt in einem Höhenbereich durch ein Geländer, einen Rost oder eine Brüstung, und der Spalt darunter bleibt klein.",
        ),
        {
            "surfaces": SURFACES,
            "from": BAND_FROM,
            "to": BAND_TO,
            "sphere": length("Greatest sphere", "Größte Kugel", "The largest diameter that may pass.", "Der größte Durchmesser, der hindurchpassen darf."),
            "gap": length("Greatest gap below", "Größter Spalt darunter", "The largest distance between its underside and the floor.", "Der größte Abstand zwischen seiner Unterseite und dem Boden.", optional=True),
            "support": length("Width of posts", "Breite von Pfosten", "Parts that stand on the floor and are no wider count as posts, not as underside.", "Teile, die auf dem Boden stehen und nicht breiter sind, gelten als Pfosten, nicht als Unterseite.", default=unit(0.1, "m")),
        },
        over("none", "barrier_openings;over=@surfaces;from=@from;to=@to", f("sphere") > P("sphere")).called("no opening too large")
        & implies(defined(P("gap")), over("none", "underside_gaps;over=@surfaces;support_width=@support", f("greatest") > P("gap"))).called("no gap below too large"),
    ),
    Composite(
        "guard-by-fall-height",
        ("Guard by height of fall", "Umwehrung nach Absturzhöhe"),
        (
            "Along each open edge of a floor stands a barrier whose height follows by a table how deep one would fall.",
            "An jeder freien Kante eines Bodens steht eine Umwehrung, deren Höhe nach einer Tabelle der Tiefe des Absturzes folgt.",
        ),
        {
            "barriers": objects("Barriers", "Umwehrungen", "The railings, parapets and walls that guard an edge.", "Die Geländer, Brüstungen und Wände, die eine Kante sichern."),
            "landings": objects("Floors below", "Böden darunter", "The floors one would fall onto.", "Die Böden, auf die man fallen würde."),
            "ground": length("Ground", "Gelände", "The height of the ground in the model, onto which one falls where no floor lies below; without it such a fall has no end.", "Die Höhe des Geländes im Modell, auf das man fällt, wo kein Boden darunter liegt; ohne Angabe hat ein solcher Absturz kein Ende.", optional=True),
            "gap": length("Gap", "Spalt", "The widest gap in or beside a barrier that still guards.", "Der breiteste Spalt in oder neben einer Umwehrung, der noch sichert."),
            "landing_gap": length("Gap to a floor below", "Spalt zum Boden darunter", "How far from the edge a floor below may begin to catch the fall.", "Wie weit von der Kante ein Boden darunter beginnen darf, um den Sturz aufzufangen."),
            "landing_width": length("Width of a floor below", "Breite eines Bodens darunter", "How wide it has to be to stand on.", "Wie breit er sein muss, um darauf zu stehen."),
            "heights": table(
                "Heights",
                "Höhen",
                "The least height of the barrier up to each depth of fall; a row without a depth holds beyond the last.",
                "Die kleinste Höhe der Umwehrung bis zu jeder Absturztiefe; eine Zeile ohne Tiefe gilt darüber hinaus.",
                ("fall", "quantity", False, "Fall up to", "Absturz bis"),
                ("height", "quantity", True, "Least height", "Kleinste Höhe"),
            ),
        },
        over(
            "none",
            "guard_edges;barrier_gap=@gap;platform_gap=@gap;landing_gap=@landing_gap;landing_width=@landing_width;climb_distance=0;climb_side=0;barriers=@barriers;landings=@landings",
            coalesce(f("guarded_height"), unit(0, "m")) < lookup("heights", "height", {"fall": "upTo"}, fall=coalesce(f("landing_fall"), call("min", f("start_z"), f("end_z")) - P("ground"), unit(1000, "m"))),
        ).called("every edge guarded"),
    ),
    Composite(
        "flight-side-guard",
        ("Guard at the sides of a flight", "Umwehrung an den Seiten eines Laufs"),
        (
            "Along each side of a stair flight or ramp stands a barrier whose height above the pitch line follows by a table how deep one would fall there.",
            "An jeder Seite eines Treppenlaufs oder einer Rampe steht eine Umwehrung, deren Höhe über der Lauflinie nach einer Tabelle der Tiefe des Absturzes dort folgt.",
        ),
        {
            "of": words("Kind", "Art", "`flight` for a flight of a stair, `ramp` for a ramp.", "`flight` für einen Treppenlauf, `ramp` für eine Rampe.", optional=True),
            "barriers": objects("Barriers", "Umwehrungen", "The railings, parapets and walls that guard a side; a handrail alone is none.", "Die Geländer, Brüstungen und Wände, die eine Seite sichern; ein Handlauf allein ist keine."),
            "landings": objects("Floors below", "Böden darunter", "The floors one would fall onto.", "Die Böden, auf die man fallen würde."),
            "ground": length("Ground", "Gelände", "The height of the ground in the model, onto which one falls where no floor lies below; without it such a fall has no end.", "Die Höhe des Geländes im Modell, auf das man fällt, wo kein Boden darunter liegt; ohne Angabe hat ein solcher Absturz kein Ende.", optional=True),
            "gap": length("Gap", "Spalt", "The widest gap in or beside a barrier that still guards.", "Der breiteste Spalt in oder neben einer Umwehrung, der noch sichert."),
            "landing_gap": length("Gap to a floor below", "Spalt zum Boden darunter", "How far from the side a floor below may begin to catch the fall.", "Wie weit von der Seite ein Boden darunter beginnen darf, um den Sturz aufzufangen."),
            "landing_width": length("Width of a floor below", "Breite eines Bodens darunter", "How wide it has to be to stand on.", "Wie breit er sein muss, um darauf zu stehen."),
            "heights": table(
                "Heights",
                "Höhen",
                "The least height of the barrier up to each depth of fall; a row without a depth holds beyond the last.",
                "Die kleinste Höhe der Umwehrung bis zu jeder Absturztiefe; eine Zeile ohne Tiefe gilt darüber hinaus.",
                ("fall", "quantity", False, "Fall up to", "Absturz bis"),
                ("height", "quantity", True, "Least height", "Kleinste Höhe"),
            ),
        },
        over(
            "none",
            "flight_sides;of=@of;barrier_gap=@gap;platform_gap=@gap;landing_gap=@landing_gap;landing_width=@landing_width;barriers=@barriers;landings=@landings",
            coalesce(f("guarded_height"), unit(0, "m")) < lookup("heights", "height", {"fall": "upTo"}, fall=coalesce(f("landing_fall"), call("max", f("start_z"), f("end_z")) - P("ground"), unit(1000, "m"))),
        ).called("every side guarded"),
    ),
    Composite(
        "handrail-height-and-count",
        ("Handrails: height, sides and ends", "Handläufe: Höhe, Seiten und Enden"),
        (
            "Along a flight or ramp run handrails on one or both sides, at a height or one of two, that go on past its ends.",
            "An einem Lauf oder einer Rampe verlaufen Handläufe an einer oder beiden Seiten in einer Höhe oder einer von zweien, die über die Enden hinausgehen.",
        ),
        {
            "rails": objects("Handrails", "Handläufe", "The objects that are handrails.", "Die Objekte, die Handläufe sind."),
            "of": words("Kind", "Art", "`flight` for a flight of a stair, `ramp` for a ramp.", "`flight` für einen Treppenlauf, `ramp` für eine Rampe.", optional=True),
            "across": length("Beside", "Seitlich", "How far beside the walking surface a rail may run.", "Wie weit neben der Lauffläche ein Handlauf verlaufen darf."),
            "above": length("Search height", "Suchhöhe", "How far above the pitch line rails are looked for.", "Wie weit über der Lauflinie Handläufe gesucht werden."),
            "sides": whole("Sides", "Seiten", "On how many sides a rail runs.", "An wie vielen Seiten ein Handlauf verläuft."),
            "least": length("Height at least", "Höhe mindestens", "Above the pitch line.", "Über der Lauflinie."),
            "most": length("Height at most", "Höhe höchstens", "Above the pitch line.", "Über der Lauflinie."),
            "second_least": length("Second rail at least", "Zweiter Handlauf mindestens", "The least height of a lower second rail.", "Die kleinste Höhe eines unteren zweiten Handlaufs.", optional=True),
            "second_most": length("Second rail at most", "Zweiter Handlauf höchstens", "Its greatest height.", "Seine größte Höhe.", optional=True),
            "extension": length("Past the ends", "Über die Enden", "How far a rail goes on past the first and the last step.", "Wie weit ein Handlauf über die erste und die letzte Stufe hinausgeht.", optional=True),
        },
        # Where a rail cannot be measured, `measured` is open and says why.
        over("all", "handrail_stretches;" + RAILS, when(f("measured"), coalesce(f("sides"), 0.0) >= P("sides"), True)).called("rails on enough sides")
        & over(
            "none",
            "rail_heights;" + RAILS,
            ~(
                ((f("lowest") >= P("least")) & (f("highest") <= P("most")))
                | coalesce((f("lowest") >= P("second_least")) & (f("highest") <= P("second_most")), False)
            ),
        ).called("rails at the right height")
        & implies(defined(P("extension")), over("none", "rail_extensions;" + RAILS, f("reach") < P("extension"))).called("rails past the ends"),
    ),
    Composite(
        "ladder-geometry",
        ("Fixed ladder", "Ortsfeste Leiter"),
        (
            "The rungs of a ladder are evenly spaced and wide enough, it keeps a distance from the wall, goes on above the last rung, and has a cage or a platform above a height.",
            "Die Sprossen einer Leiter haben gleichmäßige Abstände und genug Breite, sie hält Abstand zur Wand, reicht über die letzte Sprosse hinaus und hat ab einer Höhe einen Rückenschutz oder eine Plattform.",
        ),
        {
            "least": length("Spacing at least", "Sprossenabstand mindestens", "From the top of one rung to the next.", "Von Oberkante zu Oberkante."),
            "most": length("Spacing at most", "Sprossenabstand höchstens", "The same, and the most from the foot to the first rung.", "Ebenso, und höchstens vom Fuß zur ersten Sprosse."),
            "width": length("Width", "Breite", "The least clear width between the stiles.", "Die kleinste lichte Breite zwischen den Holmen.", optional=True),
            "walls": objects("Walls", "Wände", "What it is fixed to.", "Woran sie befestigt ist."),
            "distance": length("Distance from the wall", "Wandabstand", "The least distance behind the ladder.", "Der kleinste Abstand hinter der Leiter."),
            "above": length("Above the last rung", "Über der letzten Sprosse", "How far the stiles go on to hold on to.", "Wie weit die Holme zum Festhalten hinausreichen.", optional=True),
            "climb": length("Height without protection", "Höhe ohne Schutz", "The height above which it needs a cage or platform.", "Die Höhe, ab der sie einen Rückenschutz oder eine Plattform braucht.", optional=True),
            "protection": objects("Protection", "Schutz", "The cages, rails and platforms.", "Die Rückenschutze, Schienen und Plattformen.", optional=True),
        },
        over("all", "ladder_rungs", (f("spacing") <= P("most")) & ((f("rung") <= 1.0) | (f("spacing") >= P("least")))).called("rungs evenly spaced")
        & implies(defined(P("width")), over("none", "ladder_rungs", f("clear_width") < P("width"))).called("wide enough")
        & coalesce(m("distance;to=@walls;projection=horizontal") >= P("distance"), True).called("far enough from the wall")
        & implies(defined(P("above")), over("any", "ladder_rungs", f("last") & (f("above") >= P("above")))).called("stiles above the last rung")
        & implies(defined(P("climb")) & (m("extent_z") > coalesce(P("climb"), unit(0, "m"))), coalesce(m("count_within;to=@protection;radius=1"), 0) >= 1).called("protected where high"),
    ),
    Composite(
        "window-by-fall-height",
        ("Window above a fall", "Fenster über einem Absturz"),
        (
            "A window of a storey above a height has a sill that is high enough, or a barrier before it.",
            "Ein Fenster eines Geschosses über einer Höhe hat eine genügend hohe Brüstung oder eine Umwehrung davor.",
        ),
        {
            "storey": steps("Path to the storey", "Weg zum Geschoss", "The relationship steps from the window to its storey.", "Die Beziehungsschritte vom Fenster zu seinem Geschoss."),
            "ground": length("Ground", "Gelände", "The height of the ground in the model.", "Die Höhe des Geländes im Modell."),
            "fall": length("Fall", "Absturzhöhe", "The height of the storey above the ground from which it is needed.", "Die Höhe des Geschosses über dem Gelände, ab der es verlangt ist."),
            "sill": length("Least sill", "Kleinste Brüstungshöhe", "Above the floor of the storey.", "Über dem Boden des Geschosses."),
            "barriers": objects("Barriers", "Umwehrungen", "The bars and railings that guard in place of the sill.", "Die Stangen und Geländer, die statt der Brüstung sichern.", default=NOTHING),
            "reach": length("Reach", "Reichweite", "How far from the window a barrier may stand.", "Wie weit vor dem Fenster eine Umwehrung stehen darf."),
        },
        implies(
            m("level_elevation;path=@storey") - P("ground") > P("fall"),
            (m("bottom_above_level;path=@storey") >= P("sill")).called("sill high enough") | (m("count_within;to=@barriers;radius=@reach") >= 1).called("a barrier before it"),
        ),
    ),
    Composite(
        "property-by-height",
        ("Property by height", "Merkmal nach Höhe"),
        (
            "An object whose height or other measured value lies in a range is of a stated kind, as glazing above head height is laminated.",
            "Ein Objekt, dessen Höhe oder anderer gemessener Wert in einem Bereich liegt, hat ein angegebenes Merkmal, wie Verglasung über Kopf aus Verbundglas ist.",
        ),
        {
            "height": prop("Height", "Höhe", "What decides, measured or stated, such as the height of the lower edge.", "Was entscheidet, gemessen oder angegeben, etwa die Höhe der Unterkante."),
            "from": quantity("From", "Ab", "The value from which it is needed.", "Der Wert, ab dem es verlangt ist."),
            "to": quantity("To", "Bis", "The value up to which it is needed.", "Der Wert, bis zu dem es verlangt ist.", optional=True),
            "property": prop("Property", "Merkmal", "The text or class the object states.", "Der Text oder die Klasse, die das Objekt angibt."),
            "value": words("Value", "Wert", "What it has to state.", "Was es angeben muss."),
        },
        implies((stated("height") >= P("from")) & coalesce(stated("height") <= P("to"), True), stated("property").eq(P("value"))),
    ),
    Composite(
        "even-change-along-steps",
        ("Even steps", "Gleichmäßige Stufen"),
        (
            "The risers of a flight are equal, and its goings are equal or change by the same amount from step to step.",
            "Die Steigungen eines Laufs sind gleich, und seine Auftritte sind gleich oder ändern sich von Stufe zu Stufe um denselben Betrag.",
        ),
        {
            "tolerance": length("Tolerance", "Toleranz", "By how much risers, or the changes of the goings, may differ.", "Um wie viel sich Steigungen oder die Änderungen der Auftritte unterscheiden dürfen."),
        },
        (over("max", "steps", f("riser")) - over("min", "steps", f("riser")) <= P("tolerance")).called("even risers")
        & (
            pairs("max", "steps", f("start_z"), coalesce(CHANGE, unit(-1000, "m"))) - pairs("min", "steps", f("start_z"), coalesce(CHANGE, unit(1000, "m"))) <= P("tolerance")
        ).called("goings that change evenly"),
    ),
    Composite(
        "stair-dimension-by-table",
        ("Stair by table", "Treppe nach Tabelle"),
        (
            "The width, the risers and the goings of a flight follow a table by its class and by the persons it serves: a number it states, or the sum of what the spaces reached from it state.",
            "Breite, Steigungen und Auftritte eines Laufs folgen einer Tabelle nach seiner Klasse und den Personen, denen er dient: eine Zahl, die er angibt, oder die Summe aus den Räumen, die von ihm erreichbar sind.",
        ),
        {
            "class": prop("Class", "Klasse", "The class or use the flight states.", "Die Klasse oder Nutzung, die der Lauf angibt.", optional=True),
            "persons": prop("Persons", "Personen", "The number the flight, or each space reached, states.", "Die Zahl, die der Lauf oder jeder erreichte Raum angibt."),
            "doors": objects("Doors", "Türen", "The doors and openings between the stair and those spaces.", "Die Türen und Öffnungen zwischen der Treppe und diesen Räumen.", default=NOTHING),
            "start": steps("Path to the stairwell", "Weg zum Treppenraum", "The relationship steps from the flight to the space it stands in.", "Die Beziehungsschritte vom Lauf zu seinem Raum.", optional=True),
            "sizes": table(
                "Sizes",
                "Maße",
                "The bounds up to each number of persons; a row without a number holds beyond the last, what it leaves blank is not asked for.",
                "Die Grenzen bis zu jeder Personenzahl; eine Zeile ohne Zahl gilt darüber hinaus, was sie leer lässt, wird nicht verlangt.",
                ("class", "textPattern", False, "Class", "Klasse"),
                ("up_to", "number", False, "Persons up to", "Personen bis"),
                ("width", "quantity", False, "Least width", "Kleinste Breite"),
                ("riser", "quantity", False, "Greatest riser", "Größte Steigung"),
                ("going", "quantity", False, "Least going", "Kleinster Auftritt"),
            ),
        },
        None,
    ),
    Composite(
        "barrier-foothold",
        ("No place to climb a barrier", "Umwehrung ohne Trittstelle"),
        (
            "A railing or parapet offers nothing to stand on within a band of heights.",
            "Ein Geländer oder eine Brüstung bietet in einem Höhenbereich nichts, worauf man stehen kann.",
        ),
        {
            "surfaces": SURFACES,
            "from": BAND_FROM,
            "to": BAND_TO,
            "depth": length("Depth of a foothold", "Tiefe einer Trittstelle", "Shallower ledges are none.", "Schmalere Vorsprünge sind keine."),
        },
        how_many("footholds;over=@surfaces;from=@from;to=@to;depth=@depth").called("footholds") <= 0,
    ),
    Composite(
        "clearance-by-height",
        ("Free space by height of fall", "Freiraum nach Fallhöhe"),
        (
            "Around play equipment, a machine or a platform the space is free as far as a table asks for by the height one may fall.",
            "Um ein Spielgerät, eine Maschine oder eine Plattform ist der Raum so weit frei, wie eine Tabelle nach der möglichen Fallhöhe verlangt.",
        ),
        {
            "height": prop("Height of fall", "Fallhöhe", "Stated or measured.", "Angegeben oder gemessen."),
            "obstacles": objects("Obstacles", "Hindernisse", "What may not stand there.", "Was dort nicht stehen darf."),
            "distances": table(
                "Distances",
                "Abstände",
                "The free distance in plan up to each height of fall; a row without a height holds beyond the last.",
                "Der freie Abstand im Grundriss bis zu jeder Fallhöhe; eine Zeile ohne Höhe gilt darüber hinaus.",
                ("height", "quantity", False, "Height of fall up to", "Fallhöhe bis"),
                ("distance", "quantity", True, "Distance", "Abstand"),
            ),
        },
        coalesce(m("distance;to=@obstacles;projection=horizontal").called("free distance") >= lookup("distances", "distance", {"height": "upTo"}, height=stated("height")), True),
    ),
    Composite(
        "profile-size",
        ("Size of a section", "Maß eines Querschnitts"),
        (
            "A dimension of the section a handrail, pipe, bar or beam is swept from lies between bounds.",
            "Ein Maß des Querschnitts, aus dem ein Handlauf, Rohr, Stab oder Träger gezogen ist, liegt zwischen Grenzen.",
        ),
        {
            "dimension": prop("Dimension", "Maß", "The measured dimension, such as `profile_dimension;name=radius`.", "Das gemessene Maß, etwa `profile_dimension;name=radius`."),
            "least": length("At least", "Mindestens", "The least size.", "Das kleinste Maß.", optional=True),
            "most": length("At most", "Höchstens", "The greatest size.", "Das größte Maß.", optional=True),
        },
        defined(stated("dimension")).called("a section with this dimension")
        & implies(defined(P("least")), stated("dimension") >= P("least")).called("large enough")
        & implies(defined(P("most")), stated("dimension") <= P("most")).called("small enough"),
    ),
    Composite(
        "support-under-area",
        ("Surface under the free space", "Belag unter dem Freiraum"),
        (
            "Under play equipment lies one surface of a kind that reaches far enough beyond it on each side.",
            "Unter einem Spielgerät liegt ein Belag einer Art, der auf jeder Seite weit genug darüber hinausreicht.",
        ),
        {
            "surfaces": objects("Surfaces", "Beläge", "The surfaces of the kind asked for.", "Die Beläge der verlangten Art."),
            "reach": length("Reach", "Überstand", "How far the surface goes on beyond the equipment.", "Wie weit der Belag über das Gerät hinausgeht."),
        },
        over("any", picked("surfaces"), over("all", "overhangs;over=@anchor", f("least") >= P("reach"))).called("a surface reaching far enough"),
    ),
]


def _by_table():
    """Asks a flight for the width, risers and goings its row states."""
    persons = coalesce(stated("persons"), over("sum", "reached_spaces;through=@doors;from=@start", over("sum", {"kind": "member", "field": "space"}, coalesce(stated("persons"), 0.0))))

    def cell(column: str):
        return lookup("sizes", column, {"up_to": "upTo"}, up_to=persons, **{"class": coalesce(stated("class"), "")})

    return (
        coalesce(m("flight_width") >= cell("width"), True).called("wide enough")
        & coalesce(over("max", "steps", f("riser")) <= cell("riser"), True).called("risers low enough")
        & coalesce(over("min", "steps", f("going")) >= cell("going"), True).called("goings deep enough")
    )


next(one for one in COMPOSITES if one.id == "stair-dimension-by-table").requirement = _by_table()

# What tests them -------------------------------------------------------------

SCENE = Scene("stairs")
PROPERTIES = {"persons": ("number", None), "class": ("string", None), "glass": ("string", None)}
s = SCENE
T = lambda of: {"type": "string", "value": of}  # noqa: E731
I = lambda of: {"type": "integer", "value": of}  # noqa: E731
MEASURED = lambda name: {"type": "propertyReference", "propertySet": "axioval:measured", "property": name}  # noqa: E731


def boxes(parts: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]]) -> int:
    """One body of several upright boxes that do not meet."""
    points: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for (x0, x1), (y0, y1), (z0, z1) in parts:
        base = len(points)
        points += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        faces += [tuple(base + corner for corner in face) for face in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    return s.mesh(points, faces)


def railing(name: str, east: float, spacing: float, *, rail: float | None = None, low: float = 0.05, north: float = 0.0) -> None:
    """A railing 2 m long on a floor of its own: bars, a bottom and a top rail."""
    s.put("IfcSlab", f"floor of {name}", s.box((east - 0.5, east + 2.5), (north - 0.1, north + 1.5), (-0.2, 0)))
    parts = [((east, east + 2), (north, north + 0.04), (1.0, 1.04)), ((east, east + 2), (north, north + 0.04), (low, low + 0.03))]
    steps_ = round(2 / spacing)
    for index in range(steps_ + 1):
        x = east + (2 - 0.02) * index / steps_
        parts.append(((x, x + 0.02), (north + 0.01, north + 0.03), (low + 0.03, 1.0)))
    for x in (east, east + 1.98):
        parts.append(((x, x + 0.02), (north + 0.01, north + 0.03), (0.0, low)))
    if rail is not None:
        parts.append(((east, east + 2), (north - 0.04, north), (rail, rail + 0.04)))
    s.put("IfcRailing", name, boxes(parts), "$,.GUARDRAIL.")


railing("railing with close bars", 0, 0.1)
railing("railing with wide bars", 10, 0.25)
railing("railing with a rail to climb", 20, 0.1, rail=0.45)

# Floors 0.8 m, 4 m and 4 m above the ground; the last has no parapet.
s.put("IfcSlab", "ground", s.box((-10, 60), (15, 45), (-0.2, 0)))
for name, east, top, parapet in (("low stage", 0, 0.8, 0.0), ("terrace with parapet", 12, 4.0, 1.1), ("terrace without", 24, 4.0, 0.0), ("terrace with low parapet", 36, 4.0, 0.7)):
    s.put("IfcSlab", name, s.box((east, east + 6), (20, 26), (top - 0.2, top)))
    if parapet:
        for side, (x, y) in enumerate((((0, 6), (0, 0.1)), ((0, 6), (5.9, 6)), ((0, 0.1), (0.1, 5.9)), ((5.9, 6), (0.1, 5.9)))):
            s.put("IfcWall", f"parapet {side} of {name}", s.box((east + x[0], east + x[1]), (20 + y[0], 20 + y[1]), (top, top + parapet)))


def flight(name: str, east: float, north: float, rises: list[float], goings: list[float], wide: float = 1.2) -> None:
    """A straight flight climbing north."""
    points, y, z = [(0.0, 0.0)], 0.0, 0.0
    for rise, going in zip(rises, goings, strict=True):
        z += rise
        points += [(y, z), (y + going, z)]
        y += going
    outline = [(north + along_, up) for along_, up in [*points, (y, 0.0)]]
    s.put("IfcStairFlight", name, s.across(outline, (east, east + wide)), "$,$,$,$,$,$")
    # The floor it arrives at.
    s.put("IfcSlab", f"landing of {name}", s.box((east, east + wide), (north + y, north + y + 1.5), (z - 0.2, z)))


EVEN = ([0.17] * 7, [0.28] * 7)
flight("even flight", 0, 60, *EVEN)
flight("flight with a high riser", 10, 60, [0.17, 0.17, 0.2, 0.17, 0.17, 0.17, 0.17], [0.28] * 7)
flight("flight with a short tread", 20, 60, [0.17] * 7, [0.28, 0.28, 0.24, 0.28, 0.28, 0.28, 0.28])


def rail(name: str, east: float, north: float, high: float, beyond: float) -> None:
    """A handrail beside an even flight: along it, and level past its ends."""
    slope = 0.17 / 0.28
    top = 0.17 + slope * 0.28 * 6
    line = [(east, north - beyond, 0.17 + high), (east, north, 0.17 + high), (east, north + 0.28 * 6, top + high), (east, north + 0.28 * 6 + beyond, top + high)]
    s.put("IfcRailing", name, s.swept(line, 0.02), "$,.HANDRAIL.")


for name, east, sides, high in (("flight with two rails", 30, 2, 0.88), ("flight with one rail", 40, 1, 0.88), ("flight with low rails", 50, 2, 0.6)):
    flight(name, east, 60, *EVEN)
    for side in range(sides):
        rail(f"handrail {side} of {name}", east - 0.06 + side * 1.32, 60, high, 0.35)


# A rail that runs along the flight and stops with it.
flight("flight with a plain rail", 60, 60, *EVEN)
s.put("IfcRailing", "plain handrail", s.swept([(59.95, 60, 1.05), (59.95, 61.68, 1.05 + 0.17 * 6)], 0.02), "$,.HANDRAIL.")


# Flights on a floor, walls and parapets that rise with them beside them.
s.put("IfcSlab", "floor under the guarded flights", s.box((78, 122), (55, 65), (-0.2, 0)))


def beside(name: str, east: float, high: float) -> None:
    """A parapet 0.1 m thick along a flight, `high` above its pitch line."""
    slope = 0.17 / 0.28
    ring = [(60.0, 0.0), (61.68, 0.0), (61.68, 0.17 + slope * 1.68 + high), (60.0, 0.17 + high)]
    s.put("IfcWall", name, s.across(ring, (east, east + 0.1)))


for name, east, heights in (("flight guarded on both sides", 80, (1.0, 1.0)), ("flight open on the right", 95, (1.0, None)), ("flight with a low guard", 110, (1.0, 0.6))):
    flight(name, east, 60, *EVEN)
    for side, high in enumerate(heights):
        if high is not None:
            beside(f"side guard {side} of {name}", east - 0.1 + side * 1.3, high)


def ladder(name: str, east: float, wall: float, spacings: list[float]) -> None:
    """A ladder before a wall, its stiles 1.1 m higher than its last rung."""
    s.put("IfcWall", f"wall behind {name}", s.box((east - 1, east + 2), (80 + wall, 80.3 + wall), (0, 6)))
    top = sum(spacings) + 1.1
    parts = [((east + x, east + x + 0.03), (79.97, 80.0), (0.0, top)) for x in (0.0, 0.43)]
    z = 0.0
    for spacing in spacings:
        z += spacing
        parts.append(((east + 0.03, east + 0.43), (79.97, 80.0), (z - 0.03, z)))
    s.put("IfcTransportElement", name, boxes(parts), "$,.NOTDEFINED.")


ladder("good ladder", 0, 0.2, [0.28] * 9)
ladder("ladder near the wall", 10, 0.08, [0.28] * 9)
ladder("ladder with uneven rungs", 20, 0.2, [0.28, 0.28, 0.4, 0.28, 0.28, 0.28])
ladder("high ladder", 30, 0.2, [0.28] * 16)

# Panes low and high, of two kinds of glass.
for name, x, z, glass in (("pane low", 0, 0.5, "float"), ("pane high", 2, 3.0, "laminated"), ("pane high of float glass", 4, 3.0, "float")):
    s.put("IfcPlate", name, s.box((x, x + 1), (100, 100.02), (z, z + 1)))
    s.states(name, glass=glass)

# Flights for 40 persons, wide and narrow.
for name, east, wide in (("wide flight", 0, 1.3), ("narrow flight", 10, 0.9)):
    flight(name, east, 120, *EVEN, wide=wide)
    s.states(name, persons=140, **{"class": "Office"})
# A stairwell leading to an office of 140 persons.
s.put("IfcSpace", "stairwell", s.box((20, 24), (120, 124), (0, 3)))
flight("flight in the stairwell", 21, 121, *EVEN, wide=0.9)
s.put("IfcSpace", "office of many", s.box((24.2, 40), (120, 130), (0, 3)))
s.states("office of many", persons=140)
s.put("IfcDoor", "office door", s.box((24, 24.2), (121, 122), (0, 2.1)))

# A swing and a slide, each on a mat, with a bench beside them.
for name, east, mat in (("swing", 0, 2.0), ("slide", 20, 0.5)):
    s.put("IfcBuildingElementProxy", name, s.box((east, east + 2), (150, 151), (0, 1.8)))
    s.put("IfcCovering", f"mat under {name}", s.box((east - mat, east + 2 + mat), (150 - mat, 151 + mat), (-0.1, 0)))
    s.put("IfcFurniture", f"bench by {name}", s.box((east + 2 + 1.2 * mat, east + 2.4 + 1.2 * mat), (150, 151), (0, 0.45)))

RAILED = {"rails": names("handrail *"), "across": q(0.2, "m"), "above": q(1.3, "m"), "sides": I(2), "least": q(0.85, "m"), "most": q(0.92, "m")}
FLIGHTS = rows(
    {"class": "Office", "up_to": 100.0, "width": q(1.0, "m"), "riser": q(0.19, "m")},
    {"class": "Office", "width": q(1.2, "m"), "riser": q(0.19, "m"), "going": q(0.26, "m")},
    {"up_to": 100.0, "width": q(0.9, "m")},
    {"width": q(1.1, "m")},
)
FLOORS = names("floor of *")
LADDER = {"least": q(0.25, "m"), "most": q(0.3, "m"), "width": q(0.4, "m"), "walls": names("wall behind *"), "distance": q(0.15, "m"), "above": q(1.0, "m"), "climb": q(5, "m"), "protection": names("cage")}
GUARD = {
    "barriers": names("parapet *"), "landings": names("ground"), "gap": q(0.12, "m"), "landing_gap": q(0.3, "m"), "landing_width": q(0.5, "m"),
    "heights": rows({"fall": q(1.0, "m"), "height": q(0, "m")}, {"fall": q(12, "m"), "height": q(0.9, "m")}, {"height": q(1.1, "m")}),
}
# Windows on the ground, and four metres up: with a high sill, a low one, and a bar before the low one.
for storey, height in (("ground storey", 0.0), ("upper storey", 4.0)):
    s.root("IfcBuildingStorey", storey, "$", s.placed(0, 0, height), "$", "$", ".ELEMENT.", repr(height))
for name, storey, x, z in (("low window below", "ground storey", 0, 0.4), ("high window", "upper storey", 3, 4.9), ("low window", "upper storey", 6, 4.4), ("low window with a bar", "upper storey", 9, 4.4)):
    s.put("IfcWindow", name, s.box((x, x + 1), (180, 180.1), (z, z + 1)))
    s.relate("IfcRelContainedInSpatialStructure", storey, [name], parts_last=False)
s.put("IfcRailing", "bar", s.box((9, 10), (180.15, 180.2), (4.9, 4.95)), "$,.GUARDRAIL.")

CASES = [
    Case(
        "window-by-fall-height",
        ["low window*", "high window"],
        {"storey": path("IfcRelContainedInSpatialStructure:backward"), "ground": q(0, "m"), "fall": q(1, "m"), "sill": q(0.8, "m"), "barriers": names("bar"), "reach": q(0.2, "m")},
        fails=["low window"],
    ),
    Case("barrier-opening-limit", ["railing with close bars", "railing with wide bars"], {"surfaces": FLOORS, "from": q(0, "m"), "to": q(0.9, "m"), "sphere": q(0.12, "m"), "gap": q(0.12, "m")}, fails=["railing with wide bars"]),
    Case("guard-by-fall-height", ["low stage", "terrace *"], GUARD, fails=["terrace without", "terrace with low parapet"]),
    Case("guard-by-fall-height", ["low stage", "terrace without"], {key: of for key, of in GUARD.items() if key != "landings"} | {"landings": names("no floor at all"), "ground": q(0, "m")}, fails=["terrace without"]),
    Case("handrail-height-and-count", ["flight with two rails", "flight with one rail", "flight with low rails"], RAILED, fails=["flight with one rail", "flight with low rails"]),
    Case("handrail-height-and-count", ["flight with two rails", "flight with low rails"], RAILED | {"second_least": q(0.55, "m"), "second_most": q(0.7, "m"), "extension": q(0.3, "m")}),
    Case("handrail-height-and-count", ["flight with a plain rail", "even flight"], RAILED | {"rails": names("plain handrail"), "sides": I(1)}, fails=["even flight"]),
    Case("handrail-height-and-count", ["flight with two rails"], RAILED | {"extension": q(0.5, "m")}, fails=["flight with two rails"]),
    Case("ladder-geometry", ["good ladder", "high ladder", "ladder *"], LADDER, fails=["ladder near the wall", "ladder with uneven rungs", "high ladder"]),
    Case("property-by-height", ["pane *"], {"height": MEASURED("bottom"), "from": q(2, "m"), "property": reads("glass"), "value": T("laminated")}, fails=["pane high of float glass"]),
    Case("even-change-along-steps", ["even flight", "flight with a high riser", "flight with a short tread"], {"tolerance": q(0.005, "m")}, fails=["flight with a high riser", "flight with a short tread"]),
    Case("stair-dimension-by-table", ["wide flight", "narrow flight"], {"class": reads("class"), "persons": reads("persons"), "sizes": FLIGHTS}, fails=["narrow flight"]),
    Case("stair-dimension-by-table", ["flight in the stairwell"], {"persons": reads("persons"), "doors": names("office door"), "start": path("axioval:derived.contained-in-space"), "sizes": FLIGHTS}, fails=["flight in the stairwell"]),
    Case(
        "flight-side-guard",
        ["flight guarded on both sides", "flight open on the right", "flight with a low guard"],
        {
            "barriers": names("side guard *"),
            "landings": names("floor under the guarded flights"),
            "gap": q(0.12, "m"),
            "landing_gap": q(0.3, "m"),
            "landing_width": q(0.5, "m"),
            "heights": rows({"fall": q(0.5, "m"), "height": q(0, "m")}, {"height": q(0.9, "m")}),
        },
        fails=["flight open on the right", "flight with a low guard"],
    ),
    Case("barrier-foothold", ["railing with close bars", "railing with a rail to climb"], {"surfaces": FLOORS, "from": q(0.15, "m"), "to": q(0.6, "m"), "depth": q(0.03, "m")}, fails=["railing with a rail to climb"]),
    Case("clearance-by-height", ["swing", "slide"], {"height": MEASURED("extent_z"), "obstacles": names("bench by *"), "distances": rows({"height": q(1.5, "m"), "distance": q(0.5, "m")}, {"distance": q(1.5, "m")})}, fails=["slide"]),
    Case("profile-size", ["handrail 0 of flight with two rails"], {"dimension": MEASURED("profile_dimension;name=radius"), "least": q(0.015, "m"), "most": q(0.0225, "m")}),
    Case("profile-size", ["handrail 0 of flight with two rails"], {"dimension": MEASURED("profile_dimension;name=radius"), "least": q(0.03, "m")}, fails=["handrail 0 of flight with two rails"]),
    Case("support-under-area", ["swing", "slide"], {"surfaces": names("mat *"), "reach": q(1.5, "m")}, fails=["slide"]),
]
