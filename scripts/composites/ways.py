"""Composites for ways and routes (axioval/library#8)."""

from kit import (
    Case,
    Composite,
    P,
    Scene,
    all_of,
    along,
    as_slope,
    before,
    call,
    chosen,
    coalesce,
    defined,
    f,
    factor,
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
    reads,
    rows,
    stated,
    steps,
    table,
    when,
    whole,
    words,
)

OBSTACLES = objects(
    "Obstacles",
    "Hindernisse",
    "What stands in the way. Only what is named here is looked at.",
    "Was im Weg steht. Nur was hier genannt ist, wird betrachtet.",
    optional=True,
)
PERSONS = prop(
    "Persons",
    "Personen",
    "The number of persons the object states, for the table of widths.",
    "Die Zahl der Personen, die das Objekt angibt, für die Tabelle der Breiten.",
    optional=True,
)
WIDTHS = table(
    "Widths",
    "Breiten",
    "The least width up to each number of persons; the greatest number without a row takes one that leaves `persons` blank.",
    "Die kleinste Breite bis zu jeder Personenzahl; was über die letzte hinausgeht, nimmt eine Zeile ohne `persons`.",
    ("persons", "number", False, "Persons up to", "Personen bis"),
    ("width", "quantity", True, "Least width", "Kleinste Breite"),
    optional=True,
)
BY_PERSONS = coalesce(lookup("widths", "width", {"persons": "upTo"}, persons=stated("persons")), P("width"))
CLEAR = length(
    "Clear height",
    "Lichte Höhe",
    "How high above the floor a walker needs it clear.",
    "Bis in welche Höhe über dem Boden der Weg frei sein muss.",
)
STEP = length(
    "Step",
    "Stufe",
    "The highest step a walker takes.",
    "Die höchste Stufe, die auf dem Weg genommen wird.",
)
TARGETS = objects("Targets", "Ziele", "Where the way leads: the nearest counts.", "Wohin der Weg führt: Das nächste zählt.")
STAIRS = objects(
    "Stairs", "Treppen", "The stairs the way may climb; no other.", "Die Treppen, die der Weg nehmen darf; keine anderen.", optional=True
)
RAMPS = objects(
    "Ramps", "Rampen", "The ramps the way may climb; no other.", "Die Rampen, die der Weg nehmen darf; keine anderen.", optional=True
)
ROUTE = "route_legs;to=@targets;stairs=@stairs;ramps=@ramps;walking_height=@clear_height;walking_step=@step"
WALK = {"targets": TARGETS, "stairs": STAIRS, "ramps": RAMPS, "clear_height": CLEAR, "step": STEP}

COMPOSITES = [
    Composite(
        "clear-way-width",
        ("Clear width of a way", "Lichte Breite eines Wegs"),
        (
            "A corridor, an aisle, a pavement or a lane is wide enough at its narrowest place between what stands in it, for the persons it serves where a table says so. Narrow places may be allowed where they are short and not too narrow.",
            "Ein Flur, ein Gang, ein Gehweg oder eine Spur ist an der schmalsten Stelle zwischen allem, was darin steht, breit genug, nach Personen, wo eine Tabelle das sagt. Engstellen können zugelassen sein, wenn sie kurz und nicht zu schmal sind.",
        ),
        {
            "width": length("Least width", "Kleinste Breite", "The width without a table, and below which a place is a narrow one.", "Die Breite ohne Tabelle; was schmaler ist, gilt als Engstelle."),
            "persons": PERSONS,
            "widths": WIDTHS,
            "height": length("Height", "Höhe", "Up to which height above the surface things narrow the way.", "Bis in welche Höhe über der Fläche etwas den Weg einengt."),
            "obstacles": OBSTACLES,
            "open_doors": objects("Open doors", "Offene Türen", "Doors taken to stand open into the way.", "Türen, die in den Weg geöffnet angenommen werden.", optional=True),
            "joined": objects("Joined surfaces", "Verbundene Flächen", "Surfaces the way goes on over.", "Flächen, über die der Weg weiterführt.", optional=True),
            "side": words("Side", "Seite", "`top` of a slab or a pavement, `floor` for a space.", "`top` für die Oberseite einer Platte oder eines Gehwegs, `floor` für einen Raum."),
            "narrow_width": length("Least width of a narrow place", "Kleinste Breite einer Engstelle", "Without it no narrow place is allowed.", "Ohne Angabe ist keine Engstelle zulässig.", optional=True),
            "narrow_length": length("Greatest length of a narrow place", "Größte Länge einer Engstelle", "How long a narrow place may be.", "Wie lang eine Engstelle sein darf.", optional=True),
        },
        (m("narrowest_width;band_to=@height;obstacles=@obstacles;open_doors=@open_doors;with=@joined;on=@side") >= BY_PERSONS).called("wide enough")
        | (
            defined(P("narrow_width"))
            & (m("narrowest_width;band_to=@height;obstacles=@obstacles;open_doors=@open_doors;with=@joined;on=@side") >= P("narrow_width"))
            & (over("none", "narrow_places;below=@width;band_to=@height;obstacles=@obstacles;open_doors=@open_doors;with=@joined;on=@side", f("length") > P("narrow_length")))
        ),
    ),
    Composite(
        "walk-to-target",
        ("Walk to a target", "Laufweg zu einem Ziel"),
        (
            "From the farthest place of a space the nearest target, an exit, a toilet or an extinguisher, lies within a walk. A space no walk leads out of is left open.",
            "Von der entferntesten Stelle eines Raums liegt das nächste Ziel, ein Ausgang, eine Toilette oder ein Feuerlöscher, innerhalb eines Laufwegs. Ein Raum, aus dem kein Weg führt, bleibt offen.",
        ),
        WALK | {"distance": length("Greatest walk", "Größter Laufweg", "How long the walk may be.", "Wie lang der Weg sein darf.")},
        (over("max", ROUTE, f("walked")).called("walk") <= P("distance")),
    ),
    Composite(
        "vehicle-reaches-target",
        ("A vehicle reaches its targets", "Ein Fahrzeug erreicht seine Ziele"),
        (
            "A vehicle, a bed or a machine of a size gets from the object to each target over the surfaces, clear of the obstacles.",
            "Ein Fahrzeug, ein Bett oder eine Maschine gegebener Größe kommt vom Objekt aus über die Flächen zu jedem Ziel, frei von den Hindernissen.",
        ),
        {
            "targets": objects("Targets", "Ziele", "What it is to reach: each of them.", "Was es erreichen muss: jedes davon."),
            "surfaces": objects("Surfaces", "Flächen", "What it drives on.", "Worauf es fährt."),
            "obstacles": objects("Obstacles", "Hindernisse", "What stands in its way.", "Was ihm im Weg steht."),
            "side": words("Side", "Seite", "`top` of slabs and roads, `floor` for spaces.", "`top` für Platten und Straßen, `floor` für Räume."),
            "length": length("Length", "Länge", "The length of the vehicle.", "Die Länge des Fahrzeugs."),
            "width": length("Width", "Breite", "Its width.", "Seine Breite."),
            "wheelbase": length("Wheelbase", "Radstand", "The distance between its axles.", "Der Abstand seiner Achsen."),
            "front_overhang": length("Front overhang", "Vorderer Überhang", "How far it reaches past its front axle.", "Wie weit es über die Vorderachse hinausragt."),
            "turning_radius": length("Turning radius", "Wenderadius", "The least circle its outer front wheel runs on.", "Der kleinste Kreis, auf dem sein äußeres Vorderrad läuft."),
            "height": length("Height", "Höhe", "The height it needs clear.", "Die Höhe, die es frei braucht."),
        },
        over("all", "drivable_targets;to=@targets;over=@surfaces;obstacles=@obstacles;on=@side;length=@length;width=@width;wheelbase=@wheelbase;front_overhang=@front_overhang;turning_radius=@turning_radius;height=@height", f("reached")),
    ),
    Composite(
        "route-width",
        ("Width along a route", "Breite entlang eines Wegs"),
        (
            "Each part of the shortest walk to a target, with the doors it is entered by, is wide enough for the persons relying on it, and gets no narrower on the way where asked.",
            "Jeder Teil des kürzesten Wegs zu einem Ziel, samt den Türen, durch die er führt, ist breit genug für die Personen, die ihn nutzen, und wird, wo verlangt, unterwegs nicht schmaler.",
        ),
        WALK
        | {
            "width": length("Least width", "Kleinste Breite", "The width where no table gives one.", "Die Breite, wo keine Tabelle eine nennt."),
            "persons": PERSONS,
            "widths": WIDTHS,
            "narrowing": length("Greatest narrowing", "Größte Verengung", "By how much a part may be narrower than the one before; anything goes without it.", "Um wie viel ein Teil schmaler sein darf als der vorige; ohne Angabe beliebig.", optional=True),
        },
        over("all", ROUTE, implies(defined(f("width")), f("width") >= BY_PERSONS) & implies(defined(f("entrance_width")), f("entrance_width") >= BY_PERSONS))
        & implies(
            defined(P("narrowing")),
            pairs("none", ROUTE, f("leg"), defined(f("width")) & defined(before(f("width"))) & (f("width") + P("narrowing") < before(f("width")))),
        ),
    ),
    Composite(
        "slope-and-cross-fall",
        ("Slope and cross fall", "Längs- und Querneigung"),
        (
            "A way, a floor or a roof falls along its own axis and across it between bounds, given as rise over run.",
            "Ein Weg, ein Boden oder ein Dach ist längs und quer zur eigenen Achse zwischen Grenzen geneigt, angegeben als Höhe je Länge.",
        ),
        {
            "axis": words("Axis", "Achse", "`own_x` or `own_y`, `x` or `y`: along which the slope is read.", "`own_x` oder `own_y`, `x` oder `y`: entlang welcher die Längsneigung gelesen wird."),
            "least_slope": factor("Least slope", "Kleinste Längsneigung", "Such as 0.01 for 1 %.", "Etwa 0,01 für 1 %.", optional=True),
            "greatest_slope": factor("Greatest slope", "Größte Längsneigung", "Such as 0.06 for 6 %.", "Etwa 0,06 für 6 %.", optional=True),
            "least_cross_fall": factor("Least cross fall", "Kleinste Querneigung", "The least fall across.", "Die kleinste Neigung quer.", optional=True),
            "greatest_cross_fall": factor("Greatest cross fall", "Größte Querneigung", "The greatest fall across.", "Die größte Neigung quer.", optional=True),
        },
        all_of(
            implies(defined(P("least_slope")), call("abs", as_slope(m("slope_along;direction=@axis"))) >= P("least_slope")).called("steep enough"),
            implies(defined(P("greatest_slope")), call("abs", as_slope(m("slope_along;direction=@axis"))) <= P("greatest_slope")).called("not too steep"),
            implies(defined(P("least_cross_fall")), as_slope(m("cross_fall;axis=@axis")) >= P("least_cross_fall")).called("falls enough across"),
            implies(defined(P("greatest_cross_fall")), as_slope(m("cross_fall;axis=@axis")) <= P("greatest_cross_fall")).called("falls not too much across"),
        ),
    ),
    Composite(
        "corridor-length-limit",
        ("Length of a corridor", "Länge eines Flurs"),
        (
            "A corridor section is no longer than allowed, and the stretch from its farthest place with only one way to the exits stays short.",
            "Ein Flurabschnitt ist nicht länger als zulässig, und die Strecke von seiner entferntesten Stelle, auf der es nur einen Weg zu den Ausgängen gibt, bleibt kurz.",
        ),
        WALK
        | {
            "targets": objects("Exits", "Ausgänge", "The exits the ways lead to.", "Die Ausgänge, zu denen die Wege führen."),
            "greatest_length": length("Greatest length", "Größte Länge", "The length of the section along its footprint.", "Die Länge des Abschnitts entlang seines Grundrisses.", optional=True),
            "greatest_one_way": length("Greatest one-way stretch", "Längste Strecke in eine Richtung", "How far one may walk before there is another way.", "Wie weit man geht, bevor es einen anderen Weg gibt.", optional=True),
        },
        implies(defined(P("greatest_length")), m("length;axis=along") <= P("greatest_length")).called("short enough")
        & implies(defined(P("greatest_one_way")), over("sum", ROUTE, f("one_way")) <= P("greatest_one_way")).called("another way in time"),
    ),
    Composite(
        "ramp-transition",
        ("Transitions of a ramp", "Übergänge einer Rampe"),
        (
            "Where a flight of a ramp is steep, a flatter flight of a least length joins it at either end, so that a vehicle does not run aground. Each stretch of one slope is a flight of its own.",
            "Wo ein Lauf einer Rampe steil ist, schließt an beiden Enden ein flacherer Lauf mit einer Mindestlänge an, damit ein Fahrzeug nicht aufsetzt. Jede Strecke einer Neigung ist ein eigener Lauf.",
        ),
        {
            "steep": factor("Steep from", "Steil ab", "The slope above which transitions are needed, rise over run.", "Die Neigung, ab der Übergänge nötig sind, Höhe je Länge."),
            "flights": objects("Flights", "Läufe", "The flights and level parts that may join it.", "Die Läufe und ebenen Teile, die anschließen können."),
            "slope": factor("Greatest slope of a transition", "Größte Neigung eines Übergangs", "Rise over run.", "Höhe je Länge."),
            "length": length("Least length of a transition", "Kleinste Länge eines Übergangs", "Along the ramp.", "Entlang der Rampe."),
            "gap": length("Gap", "Fuge", "How far apart two flights may lie and still join.", "Wie weit zwei Läufe auseinanderliegen und noch anschließen."),
        },
        implies(
            as_slope(m("slope")) > P("steep"),
            over(
                "sum",
                picked("flights"),
                when((m("distance;to=@anchor") <= P("gap")) & (as_slope(m("slope")) <= P("slope")) & (m("length;axis=along") >= P("length")), 1.0, 0.0),
            ).called("transitions")
            >= 2.0,
        ),
    ),
    Composite(
        "sign-size-by-distance",
        ("Size of signs by distance", "Größe von Schildern nach Abstand"),
        (
            "The signs of a space are high enough for the greatest distance they are read from: the distance over a factor.",
            "Die Schilder eines Raums sind hoch genug für die größte Entfernung, aus der sie gelesen werden: der Abstand durch einen Faktor.",
        ),
        {
            "signs": objects("Signs", "Schilder", "The signs; from each place the nearest is read.", "Die Schilder; von jeder Stelle wird das nächste gelesen."),
            "way": steps("Path to the signs", "Weg zu den Schildern", "The relationship steps from the space to the signs in it.", "Die Beziehungsschritte vom Raum zu den Schildern darin."),
            "factor": factor("Factor", "Faktor", "How many times its height a sign is read from.", "Aus dem Wievielfachen seiner Höhe ein Schild lesbar ist."),
            "obstacles": OBSTACLES,
        },
        over("min", along("@way"), m("extent_z"), where=chosen("signs")).called("height of the smallest sign") * P("factor")
        >= m("farthest_distance;from=@signs;blockers=@obstacles"),
    ),
    Composite(
        "curve-radius-limit",
        ("Radius of curves", "Radius von Kurven"),
        (
            "The curves of a lane, a way or a ramp keep a least radius, at the inside or the outside of the bend.",
            "Die Kurven einer Spur, eines Wegs oder einer Rampe halten einen kleinsten Radius ein, an der Innen- oder Außenseite.",
        ),
        {
            "side": words("Side", "Seite", "`inner` or `outer`: at which edge of the bend.", "`inner` oder `outer`: an welchem Rand der Kurve."),
            "radius": length("Least radius", "Kleinster Radius", "The least radius of that edge.", "Der kleinste Radius dieses Rands."),
            "chord": length("Chord", "Sehne", "The length the bulge is measured over; no longer than twice the radius.", "Die Länge, über die der Stich gemessen wird; höchstens der doppelte Radius."),
        },
        over("none", "edge_curves;chord=@chord", f("side").eq(P("side")) & (f("radius") < P("radius"))),
    ),
    Composite(
        "device-along-route",
        ("Devices along a route", "Geräte entlang eines Wegs"),
        (
            "At each door the shortest walk to a target passes, and at each stair and ramp on it, stands a device: a light, a sign, a detector. The target itself is asked for by a rule of its own.",
            "An jeder Tür, durch die der kürzeste Weg zu einem Ziel führt, und an jeder Treppe und Rampe darauf steht ein Gerät: eine Leuchte, ein Schild, ein Melder. Das Ziel selbst braucht eine eigene Regel.",
        ),
        WALK
        | {
            "devices": objects("Devices", "Geräte", "The devices looked for.", "Die gesuchten Geräte."),
            "reach": length("Reach", "Reichweite", "How near to the door or stair one has to be.", "Wie nah an der Tür oder Treppe eines sein muss."),
        },
        over(
            "all",
            ROUTE,
            over("none", {"kind": "member", "field": "entrance"}, m("count_within;to=@devices;radius=@reach") < 1.0)
            & (~f("climbs") | over("all", {"kind": "member", "field": "object"}, m("count_within;to=@devices;radius=@reach") >= 1.0)),
        ),
    ),
    Composite(
        "headroom-above-way",
        ("Headroom above a way", "Lichte Höhe über einem Weg"),
        (
            "The free height above a way or a surface is large enough wherever something stands or hangs above it.",
            "Die freie Höhe über einem Weg oder einer Fläche ist groß genug, wo immer etwas darüber steht oder hängt.",
        ),
        {
            "above": objects("Above", "Darüber", "What may lie above: slabs, stairs, ducts, signs.", "Was darüber liegen kann: Decken, Treppen, Kanäle, Schilder."),
            "height": length("Least height", "Kleinste Höhe", "The least free height.", "Die kleinste freie Höhe."),
        },
        coalesce(m("headroom;obstacles=@above") >= P("height"), True),
    ),
    Composite(
        "rest-area-interval",
        ("Rests on a sloped way", "Ruheflächen auf geneigten Wegen"),
        (
            "A sloped way has a level rest after no more than a stated length, and each rest is long enough.",
            "Ein geneigter Weg hat nach höchstens einer angegebenen Länge eine ebene Ruhefläche, und jede ist lang genug.",
        ),
        {
            "slope": factor("Level up to", "Eben bis", "The slope up to which a stretch needs no rest.", "Die Neigung, bis zu der eine Strecke keine Ruhefläche braucht."),
            "interval": length("Greatest interval", "Größter Abstand", "How long a sloped stretch may be.", "Wie lang eine geneigte Strecke sein darf."),
            "rest": length("Least rest", "Kleinste Ruhefläche", "The length of a rest along the way.", "Die Länge einer Ruhefläche entlang des Wegs."),
            "rests": objects("Rests", "Ruheflächen", "What a rest lies on: the ramp itself, slabs, landings.", "Worauf eine Ruhefläche liegt: die Rampe selbst, Platten, Podeste."),
        },
        over("all", "runs", implies(f("slope") > P("slope"), f("length") <= P("interval")))
        & over("all", "landings;of=ramp;landing=@rests", f("outermost") | (f("present") & (f("depth") >= P("rest")))),
    ),
    Composite(
        "route-through-spaces",
        ("Spaces a route passes", "Räume, durch die ein Weg führt"),
        (
            "The shortest walk to a target passes only allowed spaces, or at most a number of others.",
            "Der kürzeste Weg zu einem Ziel führt nur durch zugelassene Räume oder durch höchstens eine Anzahl anderer.",
        ),
        WALK
        | {
            "allowed": objects("Allowed", "Zugelassen", "The spaces, stairs and ramps it may pass; its own space always counts as one.", "Die Räume, Treppen und Rampen, durch die er führen darf; der eigene Raum gehört immer dazu."),
            "others": whole("Others at most", "Andere höchstens", "How many other spaces it may pass.", "Durch wie viele andere Räume er führen darf."),
        },
        how_many(ROUTE, ~f("own") & over("count", {"kind": "member", "field": "object"}, where=chosen("allowed")).eq(0)) <= P("others") * 1.0,
    ),
    Composite(
        "units-served",
        ("Units a stair or lift serves", "Einheiten an einer Treppe oder einem Aufzug"),
        (
            "A stair, a lift or a lobby leads to at most, or at least, a number of units, each told by the space one enters it by.",
            "Eine Treppe, ein Aufzug oder ein Vorraum führt zu höchstens oder mindestens einer Anzahl von Einheiten, jede erkannt an dem Raum, durch den man sie betritt.",
        ),
        {
            "doors": objects("Doors", "Türen", "The doors and openings one passes.", "Die Türen und Öffnungen, durch die man geht."),
            "spaces": objects("Spaces", "Räume", "The spaces that count as such.", "Die Räume, die als solche zählen."),
            "units": objects("Entrances of units", "Eingänge der Einheiten", "The space each unit is entered by: a hall, a front room.", "Der Raum, durch den man jede Einheit betritt: eine Diele, ein Vorraum."),
            "start": steps("Path to the start", "Weg zum Anfang", "The relationship steps from a stair or lift to the space it stands in; a space starts in itself.", "Die Beziehungsschritte von einer Treppe oder einem Aufzug zu seinem Raum; ein Raum beginnt in sich selbst.", optional=True),
            "storey": steps("Path to the storeys", "Weg zu den Geschossen", "With it only units on the storeys it starts on count.", "Mit Angabe zählen nur Einheiten auf den Geschossen des Anfangs.", optional=True),
            "least": whole("At least", "Mindestens", "The least number of units.", "Die kleinste Anzahl von Einheiten.", optional=True),
            "most": whole("At most", "Höchstens", "The greatest number of units.", "Die größte Anzahl von Einheiten.", optional=True),
        },
        implies(defined(P("most")), how_many("reached_spaces;through=@doors;spaces=@spaces;stop=@units;from=@start;storey=@storey", f("stops")).called("units") <= P("most") * 1.0)
        & implies(defined(P("least")), how_many("reached_spaces;through=@doors;spaces=@spaces;stop=@units;from=@start;storey=@storey", f("stops")) >= P("least") * 1.0),
    ),
    Composite(
        "route-without-steps",
        ("Route without steps", "Weg ohne Stufen"),
        (
            "The shortest walk to a target has no single step above a height and no stretch steeper than a slope.",
            "Der kürzeste Weg zu einem Ziel hat keine Einzelstufe über einer Höhe und keine Strecke steiler als eine Neigung.",
        ),
        WALK
        | {
            "greatest_step": length("Greatest step", "Höchste Stufe", "How high a step or a threshold on it may be.", "Wie hoch eine Stufe oder Schwelle darauf sein darf."),
            "greatest_slope": factor("Greatest slope", "Größte Neigung", "Rise over run of a ramp on it.", "Höhe je Länge einer Rampe darauf."),
        },
        over("all", ROUTE, (call("abs", f("step")) <= P("greatest_step")) & (f("slope") <= P("greatest_slope"))),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("ways")
PROPERTIES = {"persons": ("number", None)}
s = SCENE


def hall(name: str, east: float, wide: float, column: float = 0.0) -> None:
    """A corridor 10 m long, with a column 0.3 m long narrowing it."""
    s.put("IfcSpace", name, s.box((east, east + 10), (0, wide), (0, 2.5)))
    if column:
        s.put("IfcColumn", f"column of {name}", s.box((east + 5, east + 5.3), (0, column), (0, 2.5)))


hall("way wide", 0, 2.0)
hall("way narrow", 20, 1.2)
hall("way pinched", 40, 2.0, 0.8)
hall("way for many", 60, 2.0)
s.states("way wide", persons=80)
s.states("way for many", persons=300)


def house(north: float, name: str, *, rise: float = 0.0, lights: bool = True) -> None:
    """A room, a corridor 20 m long, higher by `rise`, and a door out at its far end."""

    def y(low: float, high: float) -> tuple[float, float]:
        return low + north, high + north

    room, corridor = f"room {name}", f"corridor {name}"
    s.put("IfcSpace", corridor, s.box((0, 20), y(0, 2), (0, 2.5)))
    s.put("IfcSpace", room, s.box((0, 4), y(2.2, 6.2), (-rise, 2.5)))
    s.put("IfcDoor", f"room door {name}", s.box((0.2, 1.2), y(2.0, 2.2), (0, 2.1)))
    s.put("IfcDoor", f"exit {name}", s.box((20.0, 20.2), y(0.5, 1.5), (0, 2.1)))
    for index, x in enumerate(((1.2, 20.0), (0.0, 0.2))):
        s.put("IfcWall", f"wall {index} {name}", s.box(x, y(2.0, 2.2), (0, 2.5)))
    for space, door in ((corridor, "room door"), (room, "room door"), (corridor, "exit")):
        s.bounds(space, f"{door} {name}")
    if lights:
        s.put("IfcLightFixture", f"light {name}", s.box((0.5, 0.7), y(1.8, 1.9), (2.2, 2.3)))


house(20, "lit")
house(40, "dark", lights=False)
house(-20, "low", rise=0.1)
s.states("room lit", persons=30)
s.states("room dark", persons=30)
WALKED = {"clear_height": q(2, "m"), "step": q(0.02, "m"), "targets": names("exit *")}

# A yard with a gate wide enough for a car, and one that is not.
s.put("IfcSlab", "yard", s.box((0, 30), (60, 80), (-0.2, 0)))
s.put("IfcBuildingElementProxy", "drive", s.box((3, 4), (69.5, 70.5), (-0.1, 0)))
s.put("IfcBuildingElementProxy", "bay", s.box((25, 26), (69.5, 70.5), (-0.1, 0)))
s.put("IfcSlab", "closed yard", s.box((40, 70), (60, 80), (-0.2, 0)))
s.put("IfcBuildingElementProxy", "closed drive", s.box((43, 44), (69.5, 70.5), (-0.1, 0)))
s.put("IfcBuildingElementProxy", "closed bay", s.box((65, 66), (69.5, 70.5), (-0.1, 0)))
for east, gap, name in ((0, 4.0, "open"), (40, 1.5, "closed")):
    middle = 70.0
    s.put("IfcWall", f"fence south {name}", s.box((east + 15, east + 15.2), (60, middle - gap / 2), (0, 2)))
    s.put("IfcWall", f"fence north {name}", s.box((east + 15, east + 15.2), (middle + gap / 2, 80), (0, 2)))
CAR = {
    "surfaces": names("*yard"),
    "obstacles": names("fence *"),
    "side": {"type": "string", "value": "top"},
    "length": q(4.5, "m"),
    "width": q(1.8, "m"),
    "wheelbase": q(2.7, "m"),
    "front_overhang": q(0.9, "m"),
    "turning_radius": q(5.5, "m"),
    "height": q(1.8, "m"),
}

# Plates sloping 2 %, 8 % and not at all along x.
for index, (name, rise) in enumerate((("plate gentle", 0.2), ("plate steep", 0.8), ("plate level", 0.0))):
    s.put("IfcSlab", name, s.slanted((index * 20, index * 20 + 10), (100, 103), (0.0, rise), 0.2))


def ramp(name: str, north: float, runs: list[tuple[float, float]]) -> None:
    """A ramp of runs one after another, each so long and rising so far."""
    x = z = 0.0
    line = [(x, z)]
    for long, rise in runs:
        x, z = x + long, z + rise
        line.append((x, z))
    count = len(line)
    points = [(px, north + side, pz + up) for up in (0.0, -0.3) for side in (0.0, 3.0) for px, pz in line]
    faces = []
    for i in range(count - 1):
        a, b, c, d = i, i + 1, count + i + 1, count + i
        faces += [(a, b, c, d), (2 * count + a, 2 * count + d, 2 * count + c, 2 * count + b)]
        faces += [(a, 2 * count + a, 2 * count + b, b), (d, c, 2 * count + c, 2 * count + d)]
    faces += [(0, count, 3 * count, 2 * count), (count - 1, 3 * count - 1, 4 * count - 1, 2 * count - 1)]
    s.put("IfcRamp", name, s.mesh(points, faces), "$,.STRAIGHT_RUN_RAMP.")


for name, north, runs in (("with transitions", 120, ((2.0, 0.15), (10.0, 1.5), (2.0, 0.15))), ("without", 130, ((10.0, 1.5), (2.0, 0.0)))):
    east = height = 0.0
    for index, (long, rise) in enumerate(runs):
        plate = s.slanted((east, east + long), (north, north + 3), (height, height + rise), 0.3)
        s.put("IfcRampFlight", f"flight {index} {name}", plate, "$,.STRAIGHT.")
        east, height = east + long, height + rise
ramp("way with rests", 140, [(6.0, 0.36), (1.5, 0.0), (6.0, 0.36)])
ramp("way without rests", 150, [(13.5, 0.81)])
ramp("way with a short rest", 160, [(6.0, 0.36), (0.8, 0.0), (6.0, 0.36)])

# Signs 0.2 m and 0.05 m high at the end of a hall 10 m long.
for name, east, high in (("hall with sign", 0, 0.2), ("hall with small sign", 20, 0.05)):
    s.put("IfcSpace", name, s.box((east, east + 10), (180, 183), (0, 2.5)))
    s.put("IfcSign", f"sign of {name}", s.box((east, east + 0.02), (181, 182), (2.0, 2.0 + high)))
    s.relate("IfcRelContainedInSpatialStructure", name, [f"sign of {name}"], parts_last=False)


def bend(name: str, east: float, inner: float) -> None:
    """A lane 3 m wide through a quarter bend."""
    from math import cos, pi, sin

    arc = [pi / 2 * step / 24 for step in range(25)]
    ring = [(east + inner * sin(a), 200 - inner * cos(a) + inner) for a in arc]
    ring += [(east + (inner + 3) * sin(a), 200 - (inner + 3) * cos(a) + inner) for a in reversed(arc)]
    s.put("IfcSlab", name, s.prism(ring[::-1], 0, 0.2))


bend("bend wide", 0, 8.0)
bend("bend tight", 40, 3.0)

# A way under a duct at 2.3 m, one under a duct at 1.9 m, one in the open.
for name, east, low in (("path under", 0, 2.3), ("path too low", 20, 1.9), ("path open", 40, None)):
    s.put("IfcSlab", name, s.box((east, east + 10), (240, 242), (-0.2, 0)))
    if low:
        s.put("IfcDuctSegment", f"duct over {name}", s.box((east + 4, east + 4.4), (239, 243), (low, low + 0.3)))

# A stairwell with a corridor, and flats behind it.
for name, east, flats in (("landing small", 0, 2), ("landing large", 40, 4)):
    s.put("IfcSpace", name, s.box((east, east + 20), (260, 262), (0, 2.5)))
    for index in range(flats):
        x = east + 5 * index
        s.put("IfcSpace", f"front room {index} {name}", s.box((x, x + 4.8), (262.2, 265), (0, 2.5)))
        s.put("IfcDoor", f"flat door {index} {name}", s.box((x + 1, x + 2), (262.0, 262.2), (0, 2.1)))
        s.put("IfcSpace", f"living room {index} {name}", s.box((x, x + 4.8), (265.2, 270), (0, 2.5)))
        s.put("IfcDoor", f"inner door {index} {name}", s.box((x + 1, x + 2), (265.0, 265.2), (0, 2.1)))

TOP = {"type": "string", "value": "top"}
FLOOR = {"type": "string", "value": "floor"}
WAY = {"width": q(1.5, "m"), "height": q(2, "m"), "obstacles": names("column *"), "side": FLOOR}

CASES = [
    Case("clear-way-width", ["way wide", "way narrow", "way pinched"], WAY, fails=["way narrow", "way pinched"]),
    Case(
        "clear-way-width",
        ["way wide", "way pinched"],
        WAY | {"narrow_width": q(1.0, "m"), "narrow_length": q(1.5, "m")},
    ),
    Case(
        "clear-way-width",
        ["way wide", "way for many"],
        WAY | {"persons": reads("persons"), "widths": rows({"persons": 200.0, "width": q(1.2, "m")}, {"width": q(2.4, "m")})},
        fails=["way for many"],
    ),
    Case("walk-to-target", ["room lit"], WALKED | {"distance": q(30, "m")}),
    Case("walk-to-target", ["room lit"], WALKED | {"distance": q(20, "m")}, fails=["room lit"]),
    Case("vehicle-reaches-target", ["drive"], CAR | {"targets": names("bay")}),
    Case("vehicle-reaches-target", ["closed drive"], CAR | {"targets": names("closed bay")}, fails=["closed drive"]),
    Case("route-width", ["corridor lit"], WALKED | {"width": q(0.9, "m")}),
    Case("route-width", ["room lit"], WALKED | {"width": q(2.5, "m")}, fails=["room lit"]),
    Case(
        "slope-and-cross-fall",
        ["plate gentle", "plate steep", "plate level"],
        {"axis": {"type": "string", "value": "x"}, "least_slope": {"type": "number", "value": 0.01}, "greatest_slope": {"type": "number", "value": 0.06}},
        fails=["plate steep", "plate level"],
    ),
    Case(
        "slope-and-cross-fall",
        ["plate steep"],
        {"axis": {"type": "string", "value": "x"}, "greatest_cross_fall": {"type": "number", "value": 0.06}},
    ),
    Case(
        "slope-and-cross-fall",
        ["plate steep"],
        {"axis": {"type": "string", "value": "y"}, "greatest_cross_fall": {"type": "number", "value": 0.06}},
        fails=["plate steep"],
    ),
    Case("corridor-length-limit", ["corridor lit", "way wide"], WALKED | {"greatest_length": q(15, "m")}, fails=["corridor lit"]),
    Case("corridor-length-limit", ["corridor lit"], WALKED | {"greatest_one_way": q(10, "m")}, fails=["corridor lit"]),
    Case(
        "ramp-transition",
        ["flight *"],
        {"steep": {"type": "number", "value": 0.10}, "slope": {"type": "number", "value": 0.08}, "length": q(1.5, "m"), "flights": names("flight *"), "gap": q(0.01, "m")},
        fails=["flight 0 without"],
    ),
    Case(
        "sign-size-by-distance",
        ["hall with sign", "hall with small sign"],
        {"signs": names("sign *"), "way": path("IfcRelContainedInSpatialStructure"), "factor": {"type": "number", "value": 100}},
        fails=["hall with small sign"],
    ),
    Case(
        "curve-radius-limit",
        ["bend wide", "bend tight"],
        {"side": {"type": "string", "value": "inner"}, "radius": q(5, "m"), "chord": q(4, "m")},
        fails=["bend tight"],
    ),
    Case(
        "device-along-route",
        ["room lit", "room dark"],
        WALKED | {"targets": names("exit lit", "exit dark"), "devices": names("light *"), "reach": q(2, "m")},
        fails=["room dark"],
    ),
    Case("headroom-above-way", ["path under", "path too low", "path open"], {"above": names("duct *"), "height": q(2.1, "m")}, fails=["path too low"]),
    Case(
        "rest-area-interval",
        ["way with rests", "way without rests", "way with a short rest"],
        {"slope": {"type": "number", "value": 0.03}, "interval": q(6, "m"), "rest": q(1.5, "m"), "rests": names("way with*")},
        fails=["way without rests", "way with a short rest"],
    ),
    Case("route-through-spaces", ["room lit"], WALKED | {"allowed": names("corridor *"), "others": {"type": "integer", "value": 0}}),
    Case("route-through-spaces", ["room lit"], WALKED | {"allowed": names("way *"), "others": {"type": "integer", "value": 0}}, fails=["room lit"]),
    Case(
        "units-served",
        ["landing small", "landing large"],
        {"doors": names("flat door *", "inner door *"), "spaces": names("landing *", "front room *", "living room *"), "units": names("front room *"), "most": {"type": "integer", "value": 3}},
        fails=["landing large"],
    ),
    Case(
        "route-without-steps",
        ["room lit", "room low"],
        WALKED | {"step": q(0.15, "m"), "greatest_step": q(0.02, "m"), "greatest_slope": {"type": "number", "value": 0.06}},
        fails=["room low"],
    ),
    Case("route-without-steps", ["room low"], WALKED | {"step": q(0.15, "m"), "greatest_step": q(0.12, "m"), "greatest_slope": {"type": "number", "value": 0.06}}),
    Case("route-without-steps", ["corridor lit"], WALKED | {"greatest_step": q(0.02, "m"), "greatest_slope": {"type": "number", "value": 0.06}}),
]
