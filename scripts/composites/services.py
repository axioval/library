"""Composites for services and distribution networks (axioval/library#15)."""

from kit import (
    NOTHING,
    Case,
    Composite,
    P,
    Scene,
    along,
    angle,
    call,
    chosen,
    coalesce,
    defined,
    f,
    factor,
    flag,
    how_many,
    implies,
    length,
    lookup,
    m,
    member,
    names,
    objects,
    over,
    own,
    path,
    picked,
    power,
    prop,
    q,
    quantity,
    reads,
    rows,
    stated,
    steps,
    table,
    unit,
    volume,
    when,
    whole,
    words,
)

FALSE = {"type": "boolean", "value": False}


def word(text: str) -> dict:
    return {"type": "string", "value": text}


def flow(way: str, en: str, de: str):
    """The way through the network, by default along all of it in one direction."""
    return steps("Way through the network", "Weg durchs Netz", f"The relationship steps to {en}.", f"Die Beziehungsschritte zu {de}.", default={"type": "stringList", "value": [f"axioval:derived.flow:{way}"]})


DIRECTION = words("Direction", "Richtung", "`downstream`, `upstream` or `either`.", "`downstream` (mit dem Fluss), `upstream` (gegen ihn) oder `either` (beide).", default=word("downstream"))
ENDS = objects("Ends", "Enden", "Where a route ends.", "Wo eine Strecke endet.")
OTHERS = objects("Other runs", "Andere Leitungen", "The runs beside it.", "Die Leitungen daneben.")
SIZE = prop("Size", "Größe", "The size of a run, measured or stated.", "Die Größe einer Leitung, gemessen oder angegeben.")
ROUTE = "to=@ends;direction=@direction;elements=@elements"
#: Whether the run passes an opening; a round one is measured by its facets.
IN_THE_OPENING = m("distance;to=@anchor") <= unit(0.002, "m")


def sides_at_least(size):
    """Whether two of the three sides of a box reach a size: the depth of an opening may be any."""
    return sum(
        (when(side >= size, 1.0, 0.0) for side in (m("extent;axis=own_x"), m("extent;axis=own_y"))),
        start=when(m("extent;axis=own_z") >= size, 1.0, 0.0),
    ) >= 2.0


#: The size of the greatest pipe that lies in a trench.
GREATEST = over("max", picked("pipes"), when(m("distance;to=@anchor") <= unit(0, "m"), stated("size"), unit(0, "m"))).called("greatest pipe")
#: The section a flow runs through.
SECTION = coalesce(stated("section"), stated("diameter") * stated("diameter") * 0.785398163397448)

COMPOSITES = [
    Composite(
        "network-limit",
        ("Limit along a route", "Grenze entlang einer Strecke"),
        (
            "Along the longest route from an element to each kind of end, the length, the volume or the sum of a number of the parts passed stays below a limit.",
            "Entlang der längsten Strecke von einem Element zu Enden einer Art bleibt die Länge, das Volumen oder die Summe einer Zahl der durchlaufenen Teile unter einer Grenze.",
        ),
        {
            "ends": ENDS,
            "elements": objects("Parts that count", "Teile, die zählen", "The pipes, ducts or fittings that count; every part without it.", "Die Rohre, Kanäle oder Formstücke, die zählen; ohne Angabe jedes Teil.", optional=True),
            "direction": DIRECTION,
            "length_of": prop("Length of a part", "Länge eines Teils", "The length each part states or measures.", "Die Länge, die jedes Teil angibt oder misst.", optional=True),
            "length": length("Greatest length", "Größte Länge", "Along one route.", "Entlang einer Strecke.", optional=True),
            "size": prop("Size of the run", "Größe der Leitung", "The size the element states, where the length is a multiple of it.", "Die Größe, die das Element angibt, wo die Länge ein Vielfaches davon ist.", optional=True),
            "factor": factor("Length by size", "Länge nach Größe", "How many times that size the route may be long, as a dead leg.", "Das Wievielfache dieser Größe die Strecke lang sein darf, wie eine Stichleitung.", optional=True),
            "volume_of": prop("Volume of a part", "Volumen eines Teils", "The volume each part states.", "Das Volumen, das jedes Teil angibt.", optional=True),
            "volume": volume("Greatest volume", "Größtes Volumen", "Along one route.", "Entlang einer Strecke.", optional=True),
            "number_of": prop("Number of a part", "Zahl eines Teils", "The number each part states, such as a loss of pressure.", "Die Zahl, die jedes Teil angibt, etwa ein Druckverlust.", optional=True),
            "number": factor("Greatest sum", "Größte Summe", "Along one route.", "Entlang einer Strecke.", optional=True),
            "count": whole("Greatest count", "Größte Anzahl", "How many such parts one route may pass.", "Wie viele solche Teile eine Strecke durchlaufen darf.", optional=True),
        },
        implies(defined(P("length")), m(f"network_length;{ROUTE};value=@length_of").called("length") <= P("length"))
        & implies(defined(P("factor")), m(f"network_length;{ROUTE};value=@length_of") <= stated("size") * P("factor"))
        & implies(defined(P("volume")), m(f"network_volume;{ROUTE};value=@volume_of").called("volume") <= P("volume"))
        & implies(defined(P("number")), m(f"network_sum;{ROUTE};value=@number_of").called("sum") <= P("number"))
        & implies(defined(P("count")), m(f"network_count;{ROUTE}").called("count") <= P("count")),
    ),
    Composite(
        "connected-ends",
        ("Ends that meet something", "Enden, die auf etwas treffen"),
        (
            "Both ends of a run, a wall, a beam or a barrier meet something of an allowed kind.",
            "Beide Enden einer Leitung, einer Wand, eines Trägers oder einer Schranke treffen auf etwas einer zulässigen Art.",
        ),
        {
            "ends": objects("Allowed ends", "Zulässige Enden", "What an end may meet.", "Worauf ein Ende treffen darf."),
            "along": words("Runs along", "Verläuft entlang", "`axis` for what is swept along a line, `long` for the longer side of the plan.", "`axis` für Gezogenes entlang seiner Achse, `long` für die längere Seite des Grundrisses.", default=word("axis")),
            "gap": length("Gap", "Fuge", "How far from an end it may lie.", "Wie weit vor einem Ende es liegen darf."),
        },
        over("none", "member_ends;with=@ends;along=@along;reach=@gap", f("free")),
    ),
    Composite(
        "terminal-above-roof",
        ("Terminal above the roof", "Mündung über Dach"),
        (
            "A flue or vent ends above the ridge, or far enough from the surface of the roof, and above every window near it.",
            "Eine Abgas- oder Lüftungsleitung mündet über dem First oder weit genug von der Dachfläche und über jedem Fenster in der Nähe.",
        ),
        {
            "roofs": objects("Roofs", "Dächer", "The roofs around it.", "Die Dächer ringsum."),
            "ridge": length("Above the ridge", "Über First", "How far above the highest point of the roofs.", "Wie weit über dem höchsten Punkt der Dächer."),
            "surface": length("Above the surface", "Über der Fläche", "In place of the ridge: how far above the roof beneath it.", "Statt über First: wie weit über dem Dach darunter.", optional=True),
            "windows": objects("Windows", "Fenster", "The windows that may lie near.", "Die Fenster, die in der Nähe liegen können.", default=NOTHING),
            "near": length("Near", "Nah", "How near a window counts.", "Wie nah ein Fenster zählt.", default=unit(0, "m")),
            "above": length("Above the windows", "Über den Fenstern", "How far above their top.", "Wie weit über ihrer Oberkante.", default=unit(0, "m")),
        },
        ((m("top") >= over("max", picked("roofs"), m("top")) + P("ridge")).called("above the ridge") | coalesce(m("height_above_surface;surface=@roofs") >= P("surface"), False).called("above the surface"))
        & over("none", picked("windows"), (m("distance;to=@anchor;projection=horizontal") < P("near")) & (m("top") + P("above") > m("top", of_subject=True))).called("above the windows near it"),
    ),
    Composite(
        "bend-radius",
        ("Bend radius", "Biegeradius"),
        (
            "A pipe, a cable or a bar bends no tighter than a radius, or than a multiple of its diameter.",
            "Ein Rohr, ein Kabel oder ein Stab ist nicht enger gebogen als ein Radius oder ein Vielfaches seines Durchmessers.",
        ),
        {
            "radius": length("Least radius", "Kleinster Radius", "Of the axis.", "Der Achse.", default=unit(0, "m")),
            "factor": factor("Factor", "Faktor", "How many times the diameter.", "Das Wievielfache des Durchmessers.", default={"type": "number", "value": 0.0}),
        },
        over("none", "bends", f("radius") < call("max", P("radius"), coalesce(f("section_radius"), unit(0, "m")) * 2.0 * P("factor"))),
    ),
    Composite(
        "fill-ratio",
        ("Filling of a duct or tray", "Füllgrad"),
        (
            "The sections of the cables, pipes or bars in a host fill at most, or at least, a share of its section.",
            "Die Querschnitte der Kabel, Rohre oder Stäbe in einem Körper füllen höchstens oder mindestens einen Anteil seines Querschnitts.",
        ),
        {
            "way": steps("Path to the members", "Weg zu den Teilen", "The relationship steps from the host to what lies in it.", "Die Beziehungsschritte vom Körper zu dem, was darin liegt."),
            "members": objects("Members", "Teile", "What fills it.", "Was ihn füllt."),
            "section": prop("Section of a member", "Querschnitt eines Teils", "Stated or measured, such as `section_area`.", "Angegeben oder gemessen, etwa `section_area`."),
            "host": prop("Section of the host", "Querschnitt des Körpers", "The free section it states.", "Der freie Querschnitt, den er angibt."),
            "least": factor("Least share", "Kleinster Anteil", "Such as for reinforcement.", "Etwa für Bewehrung.", optional=True),
            "most": factor("Greatest share", "Größter Anteil", "Such as for cables.", "Etwa für Kabel.", optional=True),
        },
        implies(defined(P("least")), over("sum", along("@way"), stated("section"), where=chosen("members")) >= stated("host") * P("least"))
        & implies(defined(P("most")), over("sum", along("@way"), stated("section"), where=chosen("members")).called("filled") <= stated("host") * P("most")),
    ),
    Composite(
        "bend-angle-limit",
        ("Angle of bends", "Winkel von Bögen"),
        (
            "Each change of direction of a run turns by an angle between bounds, with a straight stretch before and after it.",
            "Jede Richtungsänderung einer Leitung dreht um einen Winkel zwischen Grenzen, mit einer geraden Strecke davor und danach.",
        ),
        {
            "least": angle("At least", "Mindestens", "The least angle; what turns less is straight.", "Der kleinste Winkel; was weniger dreht, ist gerade.", default=unit(0, "deg")),
            "most": angle("At most", "Höchstens", "The greatest angle.", "Der größte Winkel."),
            "straight": length("Straight stretch", "Gerade Strecke", "Between two bends, and between a bend and an end.", "Zwischen zwei Bögen und zwischen einem Bogen und einem Ende.", default=unit(0, "m")),
        },
        over("none", "bends", (f("angle") > P("most")) | (f("angle") < P("least")) | (f("before") < P("straight")) | (f("after") < P("straight"))),
    ),
    Composite(
        "device-at-high-point",
        ("Device at high or low points", "Gerät an Hoch- oder Tiefpunkten"),
        (
            "A part of a network that lies higher than all it is connected to has a vent beside it, or one that lies lower a drain.",
            "Ein Teil eines Netzes, das höher liegt als alles, womit es verbunden ist, hat eine Entlüftung neben sich, oder eines, das tiefer liegt, eine Entleerung.",
        ),
        {
            "low": flag("Low points", "Tiefpunkte", "Whether low points count instead of high ones.", "Ob Tiefpunkte statt Hochpunkten zählen.", default=FALSE),
            "devices": objects("Devices", "Geräte", "The vents or drains.", "Die Entlüftungen oder Entleerungen."),
            "reach": length("Reach", "Reichweite", "How near one has to be.", "Wie nah eines sein muss."),
        },
        implies(
            when(
                P("low"),
                over("all", along("axioval:derived.flow:either"), (m("top") > m("top", of_subject=True)) & (m("bottom") >= m("bottom", of_subject=True))),
                over("all", along("axioval:derived.flow:either"), (m("bottom") < m("bottom", of_subject=True)) & (m("top") <= m("top", of_subject=True))),
            ),
            m("count_within;to=@devices;radius=@reach") >= 1,
        ),
    ),
    Composite(
        "fall-limit",
        ("Fall of a run", "Gefälle einer Leitung"),
        (
            "A pipe falls in the direction of flow at least as much as a table asks for by its size, and at most a limit.",
            "Ein Rohr fällt in Fließrichtung mindestens so stark, wie eine Tabelle nach seiner Größe verlangt, und höchstens bis zu einer Grenze.",
        ),
        {
            "size": SIZE,
            "falls": table("Falls", "Gefälle", "The least fall, rise over run, up to each size; a row without a size holds beyond the last.", "Das kleinste Gefälle, Höhe je Länge, bis zu jeder Größe; eine Zeile ohne Größe gilt darüber hinaus.", ("size", "quantity", False, "Size up to", "Größe bis"), ("fall", "number", True, "Least fall", "Kleinstes Gefälle")),
            "most": factor("Greatest fall", "Größtes Gefälle", "Rise over run.", "Höhe je Länge.", optional=True),
        },
        (m("fall_in_flow").called("fall") >= lookup("falls", "fall", {"size": "upTo"}, size=stated("size"))) & implies(defined(P("most")), m("fall_in_flow") <= P("most")),
    ),
    Composite(
        "flow-in-section",
        ("Speed in a section", "Geschwindigkeit im Querschnitt"),
        (
            "The flow a pipe or duct states, over its section, runs at a speed between bounds.",
            "Der Volumenstrom, den ein Rohr oder Kanal angibt, fließt durch seinen Querschnitt mit einer Geschwindigkeit zwischen Grenzen.",
        ),
        {
            "flow": prop("Flow", "Volumenstrom", "The volume in each unit of time it states.", "Das Volumen je Zeiteinheit, das es angibt."),
            "diameter": prop("Inner diameter", "Innendurchmesser", "Of a round one.", "Eines runden.", optional=True),
            "section": prop("Section", "Querschnitt", "The free area of any other.", "Die freie Fläche jedes anderen.", optional=True),
            "fall": prop("Fall", "Gefälle", "Rise over run, measured such as `fall_in_flow`, or stated.", "Höhe je Länge, gemessen wie `fall_in_flow` oder angegeben.", optional=True),
            "roughness": factor("Roughness", "Rauheit", "The coefficient of the Manning-Strickler formula, such as 75: a full round pipe takes no more flow than its fall lets through.", "Der Beiwert der Formel nach Manning-Strickler, etwa 75: Ein volles rundes Rohr nimmt nicht mehr auf, als sein Gefälle durchlässt.", optional=True),
            "least": quantity("Least speed", "Kleinste Geschwindigkeit", "Such as to keep it clean.", "Etwa zur Selbstreinigung.", optional=True),
            "most": quantity("Greatest speed", "Größte Geschwindigkeit", "Such as for noise.", "Etwa wegen des Geräuschs.", optional=True),
        },
        implies(defined(P("least")), stated("flow") / SECTION >= P("least")) & implies(defined(P("most")), (stated("flow") / SECTION).called("speed") <= P("most"))
        & implies(
            defined(P("roughness")),
            (stated("flow") / unit(1, "m3/s")).called("flow")
            <= (P("roughness") * (SECTION / unit(1, "m2")) * power(stated("diameter") / unit(4, "m"), 0.6666666666666666) * call("sqrt", stated("fall"))).called("what the fall lets through"),
        ),
    ),
    Composite(
        "network-device-between",
        ("Devices between two parts", "Geräte zwischen zwei Teilen"),
        (
            "On the way through the network to an end lie at least, or at most, so many devices of a kind.",
            "Auf dem Weg durchs Netz zu einem Ende liegen mindestens oder höchstens so viele Geräte einer Art.",
        ),
        {
            "ends": ENDS,
            "elements": objects("Devices", "Geräte", "The devices between.", "Die Geräte dazwischen."),
            "direction": DIRECTION,
            "least": whole("At least", "Mindestens", "On every route.", "Auf jeder Strecke.", optional=True),
            "most": whole("At most", "Höchstens", "On any route.", "Auf einer Strecke.", optional=True),
        },
        implies(defined(P("least")), coalesce(m(f"network_count;{ROUTE};measure=least"), 0) >= P("least")) & implies(defined(P("most")), coalesce(m(f"network_count;{ROUTE};measure=greatest"), 0) <= P("most")),
    ),
    Composite(
        "network-reaches",
        ("Reaches a target in the network", "Erreicht ein Ziel im Netz"),
        (
            "Along the network an element reaches a target, and nothing of a kind it must not reach.",
            "Durch das Netz erreicht ein Element ein Ziel und nichts von einer Art, die es nicht erreichen darf.",
        ),
        {
            "way": flow("forward+", "everything its flow passes to", "allem, wohin sein Fluss führt"),
            "targets": objects("Targets", "Ziele", "At least one of these.", "Mindestens eines davon."),
            "forbidden": objects("Not allowed", "Nicht zulässig", "None of these.", "Keines davon.", default=NOTHING),
        },
        over("any", along("@way"), True, where=chosen("targets")).called("a target reached") & ~over("any", along("@way"), True, where=chosen("forbidden")).called("something it must not reach"),
    ),
    Composite(
        "network-served-sum",
        ("Sum of what is served", "Summe des Versorgten"),
        (
            "What hangs on a run states values that together stay below a limit.",
            "Was an einer Leitung hängt, gibt Werte an, die zusammen unter einer Grenze bleiben.",
        ),
        {
            "way": flow("forward+", "what it serves", "dem, was sie versorgt"),
            "terminals": objects("Terminals", "Verbraucher", "What counts of it.", "Was davon zählt."),
            "load": prop("Load", "Last", "The value each states.", "Der Wert, den jeder angibt."),
            "limit": quantity("Limit", "Grenze", "The greatest sum; in the unit `1` for a plain number.", "Die größte Summe; bei einer reinen Zahl in der Einheit `1`."),
        },
        over("sum", along("@way"), stated("load"), where=chosen("terminals")).called("load") <= P("limit"),
    ),
    Composite(
        "opening-allowance",
        ("Opening for a run", "Öffnung für eine Leitung"),
        (
            "Where a run passes a wall or slab there is an opening, larger than the run by an allowance on each side.",
            "Wo eine Leitung eine Wand oder Decke durchquert, ist eine Öffnung, auf jeder Seite um ein Maß größer als die Leitung.",
        ),
        {
            "openings": objects("Openings", "Öffnungen", "The openings in the walls and slabs.", "Die Öffnungen in den Wänden und Decken."),
            "hosts": objects("Walls and slabs", "Wände und Decken", "What the run may pass.", "Was die Leitung durchqueren kann."),
            "size": SIZE,
            "allowance": length("Allowance", "Zugabe", "On each side of the run.", "Auf jeder Seite der Leitung."),
        },
        (how_many(picked("openings"), IN_THE_OPENING).called("openings") >= how_many("embedded_stretches;in=@hosts", f("inside")).called("parts passed")).called("an opening wherever it passes")
        & over("none", picked("openings"), IN_THE_OPENING & ~sides_at_least(own("size") + P("allowance") * 2.0)).called("each opening large enough"),
    ),
    Composite(
        "opening-in-use",
        ("Opening in use", "Genutzte Öffnung"),
        (
            "Something fills an opening, such as a door, or something of a kind passes through it.",
            "Etwas füllt eine Öffnung, etwa eine Tür, oder etwas einer Art führt hindurch.",
        ),
        {
            "way": steps("Path to what fills it", "Weg zur Füllung", "The relationship steps from the opening to what fills it.", "Die Beziehungsschritte von der Öffnung zu dem, was sie füllt.", default={"type": "stringList", "value": ["axioval:relationship.fills"]}),
            "services": objects("Services", "Leitungen", "What may pass through it.", "Was hindurchführen kann."),
            "reach": length("Reach", "Reichweite", "How near a service still passes through.", "Wie nah eine Leitung noch hindurchführt.", default=unit(0.001, "m")),
        },
        over("any", along("@way"), True).called("something fills it") | (m("count_within;to=@services;radius=@reach") >= 1).called("a service passes through"),
    ),
    Composite(
        "size-by-served-load",
        ("Size by the load served", "Größe nach versorgter Last"),
        (
            "A pipe, duct or cable is as large as a table asks for by the sum of the loads it serves.",
            "Ein Rohr, Kanal oder Kabel ist so groß, wie eine Tabelle nach der Summe der Lasten verlangt, die es versorgt.",
        ),
        {
            "size": SIZE,
            "way": flow("forward+", "what it serves", "dem, was sie versorgt"),
            "terminals": objects("Terminals", "Verbraucher", "What counts of it.", "Was davon zählt."),
            "load": prop("Load", "Last", "The number each states.", "Die Zahl, die jeder angibt."),
            "sizes": table("Sizes", "Größen", "The least size up to each load; a row without a load holds beyond the last.", "Die kleinste Größe bis zu jeder Last; eine Zeile ohne Last gilt darüber hinaus.", ("load", "number", False, "Load up to", "Last bis"), ("size", "quantity", True, "Least size", "Kleinste Größe")),
        },
        stated("size").called("size") >= lookup("sizes", "size", {"load": "upTo"}, load=coalesce(over("sum", along("@way"), stated("load"), where=chosen("terminals")), 0.0)).called("needed"),
    ),
    Composite(
        "network-order",
        ("Order of devices", "Reihenfolge von Geräten"),
        (
            "In the direction of flow a device comes after some and before others: none of the earlier ones follows it, and one of the later ones does.",
            "In Fließrichtung kommt ein Gerät nach den einen und vor den anderen: keines der früheren folgt auf es, und eines der späteren schon.",
        ),
        {
            "way": flow("forward+", "everything its flow passes to", "allem, wohin sein Fluss führt"),
            "earlier": objects("Earlier ones", "Frühere", "What may not follow it.", "Was nicht auf es folgen darf.", default=NOTHING),
            "later": objects("Later ones", "Spätere", "What has to follow it.", "Was auf es folgen muss.", optional=True),
        },
        ~over("any", along("@way"), True, where=chosen("earlier")).called("an earlier one after it") & over("any", along("@way"), True, where=chosen("later")).called("a later one after it"),
    ),
    Composite(
        "network-size-monotone",
        ("Size along the flow", "Größe entlang des Flusses"),
        (
            "The next part in the direction of flow is no smaller, or no larger, than this one.",
            "Das nächste Teil in Fließrichtung ist nicht kleiner oder nicht größer als dieses.",
        ),
        {
            "size": SIZE,
            "parts": objects("Parts", "Teile", "The parts that count.", "Die Teile, die zählen."),
            "shrinks": flag("May get smaller", "Darf kleiner werden", "Whether it may get smaller and no larger, as for supply.", "Ob sie kleiner und nicht größer werden darf, wie bei Versorgung.", default=FALSE),
        },
        over("none", along("axioval:derived.flow:forward"), when(P("shrinks"), stated("size") > own("size"), stated("size") < own("size")), where=chosen("parts")),
    ),
    Composite(
        "network-straight-before-device",
        ("Straight stretch at a device", "Gerade Strecke an einem Gerät"),
        (
            "Before and after a device, such as a meter, the run goes straight for a length: that far from the nearest bend or fitting.",
            "Vor und nach einem Gerät, etwa einem Zähler, verläuft die Leitung über eine Länge gerade: so weit vom nächsten Bogen oder Formstück.",
        ),
        {
            "bends": objects("Bends", "Bögen", "The bends, fittings and other disturbances.", "Die Bögen, Formstücke und anderen Störungen."),
            "pipes": objects("Pipes", "Rohre", "The straight parts whose length counts.", "Die geraden Teile, deren Länge zählt."),
            "length_of": prop("Length of a pipe", "Länge eines Rohrs", "Stated or measured.", "Angegeben oder gemessen."),
            "before": length("Before", "Davor", "The least length before the device.", "Die kleinste Länge vor dem Gerät."),
            "after": length("After", "Danach", "The least length after the device.", "Die kleinste Länge nach dem Gerät."),
        },
        coalesce(m("network_length;to=@bends;direction=upstream;measure=least;elements=@pipes;value=@length_of") >= P("before"), True).called("straight before")
        & coalesce(m("network_length;to=@bends;direction=downstream;measure=least;elements=@pipes;value=@length_of") >= P("after"), True).called("straight after"),
    ),
    Composite(
        "order-of-parallel-runs",
        ("One run above another", "Eine Leitung über der anderen"),
        (
            "Where two runs go side by side, this one lies above the other.",
            "Wo zwei Leitungen nebeneinander verlaufen, liegt diese über der anderen.",
        ),
        {
            "others": OTHERS,
            "reach": length("Reach", "Reichweite", "How far apart two axes still go side by side.", "Wie weit zwei Achsen auseinander noch nebeneinander verlaufen."),
        },
        over("none", "parallel_runs;with=@others;distance=@reach", (f("overlap") > unit(0, "m")) & over("any", member("other"), m("bottom") >= m("bottom", of_subject=True))),
    ),
    Composite(
        "separation-of-runs",
        ("Distance between parallel runs", "Abstand paralleler Leitungen"),
        (
            "Two runs side by side keep a clear distance that follows by a table how long they go together.",
            "Zwei Leitungen nebeneinander halten einen lichten Abstand, der nach einer Tabelle der Länge folgt, die sie gemeinsam verlaufen.",
        ),
        {
            "others": OTHERS,
            "reach": length("Reach", "Reichweite", "How far apart two axes still go side by side.", "Wie weit zwei Achsen auseinander noch nebeneinander verlaufen."),
            "distances": table("Distances", "Abstände", "The least distance up to each shared length; a row without a length holds beyond the last.", "Der kleinste Abstand bis zu jeder gemeinsamen Länge; eine Zeile ohne Länge gilt darüber hinaus.", ("length", "quantity", False, "Shared length up to", "Gemeinsame Länge bis"), ("distance", "quantity", True, "Least distance", "Kleinster Abstand")),
        },
        over("none", "parallel_runs;with=@others;distance=@reach", (f("overlap") > unit(0, "m")) & (coalesce(f("clear_distance"), f("axis_distance")) < lookup("distances", "distance", {"length": "upTo"}, length=f("overlap")))),
    ),
    Composite(
        "service-in-wrong-place",
        ("Runs out of place", "Leitungen am falschen Ort"),
        (
            "A run or device lies in no wall or slab and in no room of a kind it must stay out of.",
            "Eine Leitung oder ein Gerät liegt in keiner Wand oder Decke und in keinem Raum einer Art, von der sie fernbleiben muss.",
        ),
        {
            "parts": objects("Walls and slabs", "Wände und Decken", "The parts it must not touch.", "Die Bauteile, die sie nicht berühren darf.", default=NOTHING),
            "way": steps("Path to the rooms", "Weg zu den Räumen", "The relationship steps to the rooms it lies in.", "Die Beziehungsschritte zu den Räumen, in denen sie liegt."),
            "rooms": objects("Rooms", "Räume", "The rooms it must stay out of.", "Die Räume, von denen sie fernbleiben muss.", default=NOTHING),
        },
        coalesce(m("distance;to=@parts") > unit(0, "m"), True).called("clear of those parts") & ~over("any", along("@way"), True, where=chosen("rooms")).called("in such a room"),
    ),
    Composite(
        "trench-width",
        ("Width of a trench", "Breite eines Grabens"),
        (
            "A trench is as wide as a table asks for by the greatest pipe in it and by its depth.",
            "Ein Graben ist so breit, wie eine Tabelle nach dem größten Rohr darin und seiner Tiefe verlangt.",
        ),
        {
            "pipes": objects("Pipes", "Rohre", "The pipes that may lie in it.", "Die Rohre, die darin liegen können."),
            "size": SIZE,
            "widths": table("Widths", "Breiten", "The width beside the pipe, both sides together, up to each size and depth; a row without one holds beyond the last.", "Die Breite neben dem Rohr, beide Seiten zusammen, bis zu jeder Größe und Tiefe; eine Zeile ohne Angabe gilt darüber hinaus.", ("size", "quantity", False, "Size up to", "Größe bis"), ("depth", "quantity", False, "Depth up to", "Tiefe bis"), ("width", "quantity", True, "Width beside the pipe", "Breite neben dem Rohr")),
        },
        m("rectangle_side;side=width").called("width") >= GREATEST + lookup("widths", "width", {"size": "upTo", "depth": "upTo"}, size=GREATEST, depth=m("extent_z")),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("services")
PROPERTIES = {
    "long": ("quantity", "length"), "fall": ("number", None), "bore": ("quantity", "length"), "size": ("quantity", "length"), "load": ("number", None), "section": ("quantity", "area"),
    "flow": ("quantity", "volumetric_flow_rate"), "filling": ("quantity", "area"),
}
s = SCENE
N = lambda of: {"type": "number", "value": of}  # noqa: E731
I = lambda of: {"type": "integer", "value": of}  # noqa: E731, E741
YES = {"type": "boolean", "value": True}
LENGTH, AREA = "IFCLENGTHMEASURE", "IFCAREAMEASURE"
KINDS = {"heater": "IfcBoiler", "pipe": "IfcPipeSegment", "elbow": "IfcPipeFitting", "valve": "IfcValve", "tap": "IfcSanitaryTerminal", "top": "IfcPipeFitting"}


def chain(line: str, y: float, parts: list[tuple[str, float, float, dict]], z: float = 2.0) -> None:
    """Parts in a row along x, each flowing into the next: what it is, how long, how far it falls, what it states."""
    x, last = 0.0, None
    counts: dict[str, int] = {}
    for what, long, falls, more in parts:
        index = counts[what] = counts.get(what, 0) + 1
        name = f"{line} {what}" + (f" {index}" if what == "pipe" else "")
        s.put(KINDS[what], name, s.box((x, x + long), (y, y + 0.05), (z - falls - 0.02, z + 0.03) if falls >= 0 else (z - 0.02, z - falls + 0.03)))
        s.states(name, long=(LENGTH, long), **more)
        if last is not None:
            s.port(name, "SINK", (x, y, z))
            s.joins(last, name)
        if what != "tap":
            s.port(name, "SOURCE", (x + long, y, z - falls))
        x, z, last = x + long, z - falls, name


def sized(size: float, **more: object) -> dict:
    return {"size": (LENGTH, size)} | more


chain("near", 0, [("heater", 1, 0, {}), ("pipe", 10, 0.2, sized(0.05)), ("elbow", 0.2, 0, sized(0.05)), ("pipe", 5, 0.1, sized(0.05)), ("tap", 0.3, 0, {"load": 3})])
chain("far", 3, [("heater", 1, 0, {}), ("pipe", 20, 0, sized(0.05)), ("valve", 0.2, 0, sized(0.05)), ("pipe", 20, 0.4, sized(0.05)), ("elbow", 0.2, 0, sized(0.05)), ("tap", 0.3, 0, {"load": 8})])
chain("crooked", 6, [("heater", 1, 0, {}), ("pipe", 8, 0.16, sized(0.04)), ("elbow", 0.2, 0, sized(0.05)), ("pipe", 5, 0.1, sized(0.05)), ("valve", 0.2, 0, sized(0.05)), ("tap", 0.3, 0, {"load": 1})])
# Two humps, one of them with a vent.
for line, y in (("vented", 10), ("stuck", 13)):
    chain(line, y, [("heater", 1, 0, {}), ("pipe", 5, 0, {}), ("elbow", 0.2, -1.0, {}), ("top", 3, 0, {}), ("valve", 0.2, 1.0, {}), ("pipe", 5, 0, {}), ("tap", 0.3, 0, {})])
s.put("IfcValve", "vent", s.box((8, 8.1), (10, 10.1), (3.03, 3.1)))

# Pipes between two walls, and one ending short of the second.
for name, x, end in (("pipe from wall to wall", 0, 4.0), ("pipe ending in the air", 10, 3.0)):
    for wall in (0.0, 4.0):
        s.put("IfcWall", f"wall at {wall:.0f} of {name}", s.box((x + wall - 0.2 * (wall == 0), x + wall + 0.2 * (wall > 0)), (30, 32), (0, 3)))
    s.put("IfcPipeSegment", name, s.swept([(x, 31, 1), (x + end, 31, 1)], 0.05))

# Flues over a roof 5 m high: one tall, one short, and one tall beside a dormer window.
s.put("IfcRoof", "roof", s.box((0, 20), (40, 48), (4.8, 5)))
for name, x, top in (("tall flue", 2, 5.6), ("short flue", 8, 5.2), ("flue by a window", 14, 5.6)):
    s.put("IfcFlowTerminal", name, s.box((x, x + 0.2), (44, 44.2), (4, top)))
s.put("IfcWindow", "dormer window", s.box((14.5, 15.5), (44, 44.1), (5, 6)))

# Bent pipes: gently, sharply, and by half a right angle; and one bent near its end.
for name, y, radius, degrees, before_ in (("gentle bend", 60, 0.5, 90, 2.0), ("sharp bend", 65, 0.1, 90, 2.0), ("half bend", 70, 0.5, 45, 2.0), ("bend near the end", 75, 0.5, 45, 0.1)):
    s.put("IfcPipeSegment", name, s.bent((0, y, 0), before_, radius, degrees, 2.0, 0.05))

# Trays with cables.
for name, count in (("half-full tray", 4), ("crammed tray", 9)):
    s.token("IfcCableCarrierSegment", name)
    s.states(name, section=(AREA, 0.01))
    cables = [f"cable {index} in {name}" for index in range(count)]
    for cable in cables:
        s.token("IfcCableSegment", cable)
        s.states(cable, filling=(AREA, 0.001))
    s.relate("IfcRelAggregates", name, cables)

# Ducts of 0.1 m2 that carry 0.3 m3/s and 0.9 m3/s.
for name, runs in (("quiet duct", 0.3), ("loud duct", 0.9)):
    s.token("IfcDuctSegment", name)
    s.states(name, section=(AREA, 0.1), flow=("IFCVOLUMETRICFLOWRATEMEASURE", runs))

# Pipes of 0.1 m that fall by 1 % and carry 3 l/s and 9 l/s.
for name, runs in (("half-full drain", 0.003), ("overloaded drain", 0.009)):
    s.token("IfcPipeSegment", name)
    s.states(name, bore=(LENGTH, 0.1), fall=0.01, flow=("IFCVOLUMETRICFLOWRATEMEASURE", runs))

# Pipes through walls: with a large opening, with a tight one, and without.
for name, x, hole in (("pipe in a large opening", 0, 0.2), ("pipe in a tight opening", 5, 0.12), ("pipe without an opening", 10, 0.0)):
    s.put("IfcWall", f"wall passed by {name}", s.box((x, x + 3), (90, 90.3), (0, 3)))
    s.put("IfcPipeSegment", name, s.swept([(x + 1.5, 89, 1.5), (x + 1.5, 91, 1.5)], 0.05))
    s.states(name, size=(LENGTH, 0.1))
    if hole:
        s.put("IfcOpeningElement", f"opening for {name}", s.box((x + 1.5 - hole / 2, x + 1.5 + hole / 2), (90, 90.3), (1.5 - hole / 2, 1.5 + hole / 2)), "$,.OPENING.")
        s.relate("IfcRelVoidsElement", f"wall passed by {name}", [f"opening for {name}"])

# A wall with a door in one opening and nothing in the other.
s.put("IfcWall", "wall with openings", s.box((15, 21), (90, 90.3), (0, 3)))
for name, x in (("door opening", 16), ("unused opening", 19)):
    s.put("IfcOpeningElement", name, s.box((x, x + 1), (90, 90.3), (0, 2.1)), "$,.OPENING.")
s.relate("IfcRelVoidsElement", "wall with openings", ["door opening", "unused opening"])
s.put("IfcDoor", "door", s.box((16, 17), (90.1, 90.15), (0, 2.1)))
s.relate("IfcRelFillsElement", "door opening", ["door"])

# Water beside waste: above and below; and power beside data, close and apart.
for name, y, high, gap in (("water above", 100, 1.5, 0.5), ("water below", 105, 0.5, 0.5), ("data close to power", 110, 1.0, 0.1), ("data apart from power", 115, 1.0, 0.4)):
    s.put("IfcPipeSegment", name, s.swept([(0, y, high), (10, y, high)], 0.02))
    s.put("IfcPipeSegment", f"other beside {name}", s.swept([(0, y + gap, 1.0), (10, y + gap, 1.0)], 0.02))

# Pipes in a kitchen and in a server room.
for name, x in (("pipe in the kitchen", 0), ("pipe in the server room", 10)):
    s.put("IfcSpace", name.replace("pipe in the ", ""), s.box((x, x + 5), (130, 134), (0, 3)))
    s.put("IfcPipeSegment", name, s.box((x + 1, x + 4), (131, 131.1), (2, 2.1)))

# Trenches 1 m and 0.6 m wide around a pipe of 0.3 m.
for name, y, wide in (("wide trench", 140, 1.0), ("narrow trench", 145, 0.6)):
    s.put("IfcBuildingElementProxy", name, s.box((0, 20), (y, y + wide), (-1.5, 0)))
    s.put("IfcPipeSegment", f"pipe in {name}", s.box((0, 20), (y + wide / 2 - 0.15, y + wide / 2 + 0.15), (-1.4, -1.1)))
    s.states(f"pipe in {name}", size=(LENGTH, 0.3))

HEATERS, TAPS = ["near heater", "far heater"], names("near tap", "far tap", "crooked tap")
PIPES, ELBOWS = names("* pipe *"), names("* elbow")
SPLIT = {"others": names("other beside *"), "reach": q(1, "m")}
CASES = [
    Case("network-limit", HEATERS, {"ends": TAPS, "elements": PIPES, "length_of": reads("long"), "length": q(25, "m")}, fails=["far heater"]),
    Case("network-limit", HEATERS, {"ends": TAPS, "elements": names("* valve"), "count": I(0)}, fails=["far heater"]),
    Case("connected-ends", ["pipe from wall to wall", "pipe ending in the air"], {"ends": names("wall at *"), "gap": q(0.05, "m")}, fails=["pipe ending in the air"]),
    Case("terminal-above-roof", ["tall flue", "short flue", "flue by a window"], {"roofs": names("roof"), "ridge": q(0.4, "m"), "windows": names("dormer window"), "near": q(3, "m")}, fails=["short flue", "flue by a window"]),
    Case("terminal-above-roof", ["tall flue", "short flue"], {"roofs": names("roof"), "ridge": q(1, "m"), "surface": q(0.5, "m")}, fails=["short flue"]),
    Case("bend-radius", ["gentle bend", "sharp bend"], {"factor": N(3.0)}, fails=["sharp bend"]),
    Case("bend-angle-limit", ["gentle bend", "half bend", "bend near the end"], {"most": q(60, "deg"), "straight": q(0.5, "m")}, fails=["gentle bend", "bend near the end"]),
    Case("fill-ratio", ["half-full tray", "crammed tray"], {"way": path("axioval:relationship.aggregation"), "members": names("cable *"), "section": reads("filling"), "host": reads("section"), "most": N(0.6)}, fails=["crammed tray"]),
    Case("device-at-high-point", ["vented top", "stuck top", "vented pipe 1"], {"devices": names("vent"), "reach": q(0.5, "m")}, fails=["stuck top"]),
    Case("fall-limit", ["near pipe 1", "far pipe 1"], {"size": reads("size"), "falls": rows({"size": q(0.1, "m"), "fall": 0.015}, {"fall": 0.01})}, fails=["far pipe 1"]),
    Case("flow-in-section", ["quiet duct", "loud duct"], {"flow": reads("flow"), "section": reads("section"), "most": q(5, "m/s")}, fails=["loud duct"]),
    Case("flow-in-section", ["half-full drain", "overloaded drain"], {"flow": reads("flow"), "diameter": reads("bore"), "fall": reads("fall"), "roughness": N(75.0)}, fails=["overloaded drain"]),
    Case("network-limit", ["near pipe 1", "far pipe 1"], {"ends": TAPS, "elements": PIPES, "length_of": reads("long"), "size": reads("size"), "factor": N(200.0)}, fails=["far pipe 1"]),
    Case("network-device-between", HEATERS, {"ends": TAPS, "elements": names("* valve"), "least": I(1)}, fails=["near heater"]),
    Case("network-reaches", HEATERS, {"targets": names("far tap")}, fails=["near heater"]),
    Case("network-reaches", HEATERS, {"targets": TAPS, "forbidden": names("* valve")}, fails=["far heater"]),
    Case("network-served-sum", HEATERS, {"terminals": TAPS, "load": reads("load"), "limit": q(5, "1")}, fails=["far heater"]),
    Case("opening-allowance", ["pipe in a *", "pipe without an opening"], {"openings": names("opening for *"), "hosts": names("wall passed by *"), "size": reads("size"), "allowance": q(0.03, "m")}, fails=["pipe in a tight opening", "pipe without an opening"]),
    Case("opening-in-use", ["opening for pipe in a tight opening", "door opening", "unused opening"], {"services": names("pipe in a *")}, fails=["unused opening"]),
    Case("size-by-served-load", ["near pipe 1", "far pipe 1"], {"size": reads("size"), "terminals": TAPS, "load": reads("load"), "sizes": rows({"load": 5.0, "size": q(0.04, "m")}, {"size": q(0.08, "m")})}, fails=["far pipe 1"]),
    Case("network-order", ["far valve", "crooked valve"], {"later": ELBOWS}, fails=["crooked valve"]),
    Case("network-order", ["far valve", "crooked valve"], {"earlier": ELBOWS, "later": TAPS}, fails=["far valve"]),
    Case("network-size-monotone", ["near pipe 1", "crooked pipe 1"], {"size": reads("size"), "parts": names("* pipe *", "* elbow"), "shrinks": YES}, fails=["crooked pipe 1"]),
    Case("network-straight-before-device", ["far valve", "crooked valve"], {"bends": ELBOWS, "pipes": PIPES, "length_of": reads("long"), "before": q(10, "m"), "after": q(5, "m")}, fails=["crooked valve"]),
    Case("order-of-parallel-runs", ["water above", "water below"], SPLIT, fails=["water below"]),
    Case("separation-of-runs", ["data *"], SPLIT | {"distances": rows({"length": q(5, "m"), "distance": q(0.05, "m")}, {"distance": q(0.2, "m")})}, fails=["data close to power"]),
    Case("service-in-wrong-place", ["pipe in the *"], {"way": path("axioval:derived.contained-in-space"), "rooms": names("server room")}, fails=["pipe in the server room"]),
    Case("trench-width", ["wide trench", "narrow trench"], {"pipes": names("pipe in * trench"), "size": reads("size"), "widths": rows({"size": q(0.25, "m"), "width": q(0.4, "m")}, {"depth": q(1.75, "m"), "width": q(0.5, "m")}, {"width": q(0.7, "m")})}, fails=["narrow trench"]),
]
