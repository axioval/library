"""Composites for rooms and their use (axioval/library#9)."""

from kit import (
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
    implies,
    length,
    lookup,
    m,
    member,
    names,
    objects,
    over,
    path,
    picked,
    prop,
    q,
    quantity,
    reads,
    rounded,
    rows,
    stated,
    steps,
    table,
    unit,
    volume,
    when,
)

AREA = prop("Area", "Fläche", "The area read on each object, stated or measured.", "Die Fläche, die an jedem Objekt gelesen wird, angegeben oder gemessen.")
KIND = prop("Class", "Klasse", "The class or use the object states, as the table names it.", "Die Klasse oder Nutzung, die das Objekt angibt, wie die Tabelle sie nennt.")


def way(en: str, de: str, optional: bool = False):
    return steps(f"Path to the {en}", f"Weg zu {de}", "The relationship steps from the checked object to them.", "Die Beziehungsschritte vom geprüften Objekt dorthin.", optional=optional)


ABSORBING = over("sum", along("@way"), stated("area") * coalesce(stated("coefficient"), 0.0), where=chosen("surfaces"))
#: Those of a population that meet its condition.
BOTH = {"kind": "selector", "selector": {"kind": "allOf", "operands": [chosen("population"), chosen("met")]}}

COMPOSITES = [
    Composite(
        "area-per-person",
        ("Area for each person", "Fläche je Person"),
        (
            "A space has enough area, volume or opening area for the persons, beds or work places in it: a value for each, and another for the first where stated.",
            "Ein Raum hat genug Fläche, Volumen oder Öffnungsfläche für die Personen, Betten oder Arbeitsplätze darin: einen Wert für jede und, wo angegeben, einen anderen für die erste.",
        ),
        {
            "quantity": prop("Quantity", "Größe", "What is shared out: a stated or measured area or volume.", "Was aufgeteilt wird: eine angegebene oder gemessene Fläche oder ein Volumen."),
            "persons": prop("Number", "Anzahl", "How many persons, beds or places the space states.", "Wie viele Personen, Betten oder Plätze der Raum angibt."),
            "each": quantity("For each", "Für jede", "The least for each one.", "Das Mindeste für jede."),
            "first": quantity("For the first", "Für die erste", "The least for the first one; as for each without it.", "Das Mindeste für die erste; ohne Angabe wie für jede.", optional=True),
        },
        (stated("quantity")).called("available") >= (coalesce(P("first"), P("each")) + P("each") * (stated("persons") - 1.0)).called("needed"),
    ),
    Composite(
        "area-by-class",
        ("Weighted area by class", "Gewichtete Fläche nach Klasse"),
        (
            "The areas of the parts of an object, each times the factor of its class, add up to an amount between bounds, as living area with half of a balcony.",
            "Die Flächen der Teile eines Objekts, jede mal dem Faktor ihrer Klasse, ergeben zusammen einen Betrag zwischen Grenzen, wie Wohnfläche mit der Hälfte eines Balkons.",
        ),
        {
            "way": way("parts", "den Teilen"),
            "parts": objects("Parts", "Teile", "The spaces or surfaces that count.", "Die Räume oder Flächen, die zählen."),
            "area": AREA,
            "class": KIND,
            "factors": table("Factors", "Faktoren", "The factor of each class; a row without a class takes every other.", "Der Faktor jeder Klasse; eine Zeile ohne Klasse gilt für jede andere.", ("class", "textPattern", False, "Class", "Klasse"), ("factor", "number", True, "Factor", "Faktor")),
            "least": quantity("At least", "Mindestens", "The least area.", "Die kleinste Fläche.", optional=True),
            "most": quantity("At most", "Höchstens", "The greatest area.", "Die größte Fläche.", optional=True),
        },
        implies(defined(P("least")), over("sum", along("@way"), stated("area") * lookup("factors", "factor", **{"class": stated("class")}), where=chosen("parts")).called("weighted area") >= P("least"))
        & implies(defined(P("most")), over("sum", along("@way"), stated("area") * lookup("factors", "factor", **{"class": stated("class")}), where=chosen("parts")) <= P("most")),
    ),
    Composite(
        "window-to-floor-ratio",
        ("Windows by floor area", "Fensterfläche nach Grundfläche"),
        (
            "The windows of a room together take at least, or at most, a share of its floor or of its outer wall.",
            "Die Fenster eines Raums haben zusammen mindestens oder höchstens einen Anteil seiner Grundfläche oder seiner Außenwand.",
        ),
        {
            "way": way("windows", "den Fenstern"),
            "windows": objects("Windows", "Fenster", "The windows that count.", "Die Fenster, die zählen."),
            "window_area": prop("Window area", "Fensterfläche", "The area read on each window.", "Die Fläche, die an jedem Fenster gelesen wird."),
            "area": prop("Reference area", "Bezugsfläche", "The area read on the room: its floor or its outer wall.", "Die Fläche, die am Raum gelesen wird: sein Boden oder seine Außenwand."),
            "least": factor("Least share", "Kleinster Anteil", "Such as 0.125 for an eighth.", "Etwa 0,125 für ein Achtel.", optional=True),
            "most": factor("Greatest share", "Größter Anteil", "The greatest share.", "Der größte Anteil.", optional=True),
        },
        implies(defined(P("least")), over("sum", along("@way"), stated("window_area"), where=chosen("windows")).called("window area") >= stated("area") * P("least"))
        & implies(defined(P("most")), over("sum", along("@way"), stated("window_area"), where=chosen("windows")) <= stated("area") * P("most")),
    ),
    Composite(
        "count-by-stepped-table",
        ("Number by a table", "Anzahl nach Tabelle"),
        (
            "An object has as many of a kind, toilets, showers, exits or extinguishers, as a table asks for by a number or size it states, up to each step, and by its class where the table names one.",
            "Ein Objekt hat so viele von einer Art, Toiletten, Duschen, Ausgänge oder Feuerlöscher, wie eine Tabelle nach einer angegebenen Zahl oder Größe bis zu jeder Stufe verlangt, und nach seiner Klasse, wo die Tabelle eine nennt.",
        ),
        {
            "way": way("counted objects", "den gezählten Objekten"),
            "counted": objects("Counted objects", "Gezählte Objekte", "What is counted.", "Was gezählt wird."),
            "base": prop("Base", "Bezugsgröße", "The number the table is read by: persons, beds, square metres.", "Die Zahl, nach der die Tabelle gelesen wird: Personen, Betten, Quadratmeter."),
            "class": prop("Class", "Klasse", "The class the table may name.", "Die Klasse, die die Tabelle nennen kann.", optional=True),
            "numbers": table(
                "Numbers",
                "Anzahlen",
                "The least number up to each step of the base; a row without a step holds beyond the last.",
                "Die Mindestzahl bis zu jeder Stufe der Bezugsgröße; eine Zeile ohne Stufe gilt darüber hinaus.",
                ("class", "textPattern", False, "Class", "Klasse"),
                ("up_to", "number", False, "Up to", "Bis"),
                ("number", "number", True, "At least", "Mindestens"),
            ),
        },
        over("sum", along("@way"), 1.0, where=chosen("counted")).called("counted") >= lookup("numbers", "number", {"up_to": "upTo"}, up_to=stated("base"), **{"class": coalesce(stated("class"), "")}).called("needed"),
    ),
    Composite(
        "volume-per-load",
        ("Room volume for a load", "Raumvolumen nach Last"),
        (
            "A room, with those joined to it by openings, has enough volume for a load it states, such as the power of a heater or the charge of a refrigerant.",
            "Ein Raum hat samt den Räumen, die durch Öffnungen mit ihm verbunden sind, genug Volumen für eine angegebene Last, etwa die Leistung eines Heizgeräts oder die Füllmenge eines Kältemittels.",
        ),
        {
            "load": prop("Load", "Last", "The number the room states, such as kilowatts or kilograms.", "Die Zahl, die der Raum angibt, etwa Kilowatt oder Kilogramm."),
            "each": volume("Volume for each unit", "Volumen je Einheit", "How much volume each unit of the load needs.", "Wie viel Volumen jede Einheit der Last braucht."),
            "openings": objects("Joining openings", "Verbindende Öffnungen", "The openings through which rooms count together.", "Die Öffnungen, durch die Räume zusammen zählen.", optional=True),
            "rooms": objects("Rooms", "Räume", "The rooms that may count together.", "Die Räume, die zusammen zählen dürfen.", optional=True),
        },
        (m("volume") + over("sum", "reached_spaces;through=@openings;spaces=@rooms", over("sum", member("space"), m("volume")))).called("volume") >= (P("each") * stated("load")).called("needed"),
    ),
    Composite(
        "lift-size",
        ("Size of a lift car or shaft", "Größe eines Fahrkorbs oder Schachts"),
        (
            "A lift car, a shaft or a pit is as wide, as deep and as high as a table asks for by its class.",
            "Ein Fahrkorb, ein Schacht oder eine Grube ist so breit, so tief und so hoch, wie eine Tabelle nach seiner Klasse verlangt.",
        ),
        {
            "class": KIND,
            "sizes": table(
                "Sizes",
                "Größen",
                "The least sizes of each class; what a row leaves blank is not asked for.",
                "Die Mindestmaße jeder Klasse; was eine Zeile leer lässt, wird nicht verlangt.",
                ("class", "textPattern", False, "Class", "Klasse"),
                ("width", "quantity", False, "Shorter side", "Kürzere Seite"),
                ("length", "quantity", False, "Longer side", "Längere Seite"),
                ("height", "quantity", False, "Height", "Höhe"),
            ),
        },
        implies(defined(lookup("sizes", "width", **{"class": stated("class")})), m("rectangle_side;side=width") >= lookup("sizes", "width", **{"class": stated("class")})).called("wide enough")
        & implies(defined(lookup("sizes", "length", **{"class": stated("class")})), m("rectangle_side;side=length") >= lookup("sizes", "length", **{"class": stated("class")})).called("long enough")
        & implies(defined(lookup("sizes", "height", **{"class": stated("class")})), m("extent_z") >= lookup("sizes", "height", **{"class": stated("class")})).called("high enough"),
    ),
    Composite(
        "absorption-by-volume",
        ("Sound absorption of a room", "Schallabsorption eines Raums"),
        (
            "The absorbing area of a room's surfaces, each area times its coefficient, over the volume of the room reaches 1 / (a + b · log10(height in metres)).",
            "Die Absorptionsfläche der Oberflächen eines Raums, jede Fläche mal ihrem Absorptionsgrad, erreicht im Verhältnis zum Raumvolumen 1 / (a + b · log10(Höhe in Metern)).",
        ),
        {
            "way": way("surfaces", "den Oberflächen"),
            "surfaces": objects("Surfaces", "Oberflächen", "The surfaces that absorb: ceilings, coverings, furniture.", "Die absorbierenden Oberflächen: Decken, Beläge, Möbel."),
            "area": AREA,
            "coefficient": prop("Absorption coefficient", "Absorptionsgrad", "The number each surface states.", "Die Zahl, die jede Oberfläche angibt."),
            "a": factor("a", "a", "The constant of the formula for the use of the room.", "Die Konstante der Formel für die Nutzung des Raums."),
            "b": factor("b", "b", "Its factor for the height; 0 where the height does not count.", "Ihr Faktor für die Höhe; 0, wo die Höhe nicht zählt."),
        },
        ABSORBING.called("absorbing area") * (P("a") + P("b") * call("log10", m("clear_height") / unit(1, "m"))) * unit(1, "m") >= m("volume"),
    ),
    Composite(
        "capacity-against-demand",
        ("Capacity against demand", "Kapazität gegen Bedarf"),
        (
            "What one group of objects states to provide covers what another needs, with a factor for reserve or diversity.",
            "Was eine Gruppe von Objekten zu leisten angibt, deckt, was eine andere braucht, mit einem Faktor für Reserve oder Gleichzeitigkeit.",
        ),
        {
            "providers": objects("Providers", "Bereitsteller", "The objects that provide.", "Die Objekte, die bereitstellen."),
            "capacity": prop("Capacity", "Kapazität", "What each of them provides.", "Was jedes davon bereitstellt."),
            "users": objects("Users", "Verbraucher", "The objects that need.", "Die Objekte, die brauchen."),
            "demand": prop("Demand", "Bedarf", "What each of them needs.", "Was jedes davon braucht."),
            "factor": factor("Factor", "Faktor", "What the demand is multiplied by.", "Womit der Bedarf multipliziert wird."),
        },
        over("sum", picked("providers"), stated("capacity")).called("capacity") >= (over("sum", picked("users"), stated("demand")) * P("factor")).called("demand"),
    ),
    Composite(
        "position-in-room-height",
        ("Position in the height of a room", "Lage in der Raumhöhe"),
        (
            "An opening, an outlet or a detector lies within a part of the height of its room, such as the upper third.",
            "Eine Öffnung, ein Auslass oder ein Melder liegt in einem Teil der Höhe seines Raums, etwa im oberen Drittel.",
        ),
        {
            "way": way("room", "dem Raum"),
            "rooms": objects("Rooms", "Räume", "The spaces that count as its room.", "Die Räume, die als sein Raum zählen."),
            "from": factor("From", "Von", "The share of the height it starts at or above: 0 at the floor, 1 at the ceiling.", "Der Anteil der Höhe, ab dem es beginnt: 0 am Boden, 1 an der Decke."),
            "to": factor("To", "Bis", "The share it ends at or below.", "Der Anteil, bei dem es spätestens endet."),
        },
        ((m("bottom") - over("min", along("@way"), m("bottom"), where=chosen("rooms"))) >= P("from") * over("min", along("@way"), m("extent_z"), where=chosen("rooms")))
        & ((m("top") - over("min", along("@way"), m("bottom"), where=chosen("rooms"))) <= P("to") * over("min", along("@way"), m("extent_z"), where=chosen("rooms"))),
    ),
    Composite(
        "room-height-by-area",
        ("Room height by floor area", "Raumhöhe nach Grundfläche"),
        (
            "The clear height of a room follows its floor area by a table, or holds over a share of the floor.",
            "Die lichte Höhe eines Raums folgt seiner Grundfläche nach einer Tabelle oder gilt über einem Anteil des Bodens.",
        ),
        {
            "heights": table("Heights", "Höhen", "The least clear height up to each floor area; a row without one holds beyond the last.", "Die kleinste lichte Höhe bis zu jeder Grundfläche; eine Zeile ohne Fläche gilt darüber hinaus.", ("area", "quantity", False, "Floor area up to", "Grundfläche bis"), ("height", "quantity", True, "Least height", "Kleinste Höhe"), optional=True),
            "height": length("Height", "Höhe", "The height that holds over a share of the floor.", "Die Höhe, die über einem Anteil des Bodens gilt.", optional=True),
            "share": factor("Share", "Anteil", "The share of the floor it holds over.", "Der Anteil des Bodens, über dem sie gilt.", optional=True),
        },
        implies(defined(P("share")), m("floor_area_by_height;from=@height") >= m("plan_area") * P("share")).called("high enough over its share")
        & implies(defined(lookup("heights", "height", {"area": "upTo"}, area=m("plan_area"))), m("clear_height") >= lookup("heights", "height", {"area": "upTo"}, area=m("plan_area"))).called("high enough"),
    ),
    Composite(
        "share-of-population",
        ("Share of a population", "Anteil an einer Menge"),
        (
            "Of all objects of a kind at least, or at most, a share meets a condition, as one in ten dwellings is accessible.",
            "Von allen Objekten einer Art erfüllt mindestens oder höchstens ein Anteil eine Bedingung, wie jede zehnte Wohnung barrierefrei ist.",
        ),
        {
            "population": objects("Population", "Grundgesamtheit", "All the objects that count.", "Alle Objekte, die zählen."),
            "met": objects("Meeting the condition", "Bedingung erfüllt", "Those that meet it.", "Die, die sie erfüllen."),
            "least": factor("Least share", "Kleinster Anteil", "Such as 0.1 for a tenth.", "Etwa 0,1 für ein Zehntel.", optional=True),
            "most": factor("Greatest share", "Größter Anteil", "The greatest share.", "Der größte Anteil.", optional=True),
        },
        implies(defined(P("least")), over("sum", BOTH, 1.0).called("meeting it") >= rounded(over("sum", picked("population"), 1.0) * P("least")))
        & implies(defined(P("most")), over("sum", BOTH, 1.0) <= rounded(over("sum", picked("population"), 1.0) * P("most"))),
    ),
    Composite(
        "cross-ventilation-openings",
        ("Openings for cross ventilation", "Öffnungen für Querlüftung"),
        (
            "Opposite an opening of a room lies another of enough area, near enough, and both are large enough.",
            "Gegenüber einer Öffnung eines Raums liegt eine zweite mit genug Fläche, nah genug, und beide sind groß genug.",
        ),
        {
            "way": way("openings of the same room", "den Öffnungen desselben Raums"),
            "openings": objects("Openings", "Öffnungen", "The openings that count.", "Die Öffnungen, die zählen."),
            "area": AREA,
            "least": quantity("Least area", "Kleinste Fläche", "The least area of either.", "Die kleinste Fläche jeder der beiden."),
            "distance": length("Greatest distance", "Größter Abstand", "How far apart the two may lie.", "Wie weit die beiden auseinanderliegen dürfen."),
            "tolerance": angle("Tolerance", "Toleranz", "How far from opposite they may face.", "Wie weit ihre Richtungen von gegenüber abweichen dürfen."),
        },
        (stated("area") >= P("least"))
        & over(
            "any",
            along("@way"),
            (stated("area") >= P("least"))
            & (m("distance;to=@anchor;projection=horizontal") <= P("distance"))
            & (call("abs", call("abs", m("azimuth;reference=project_north") - m("azimuth;reference=project_north", of_subject=True)) - unit(180, "deg")) <= P("tolerance")),
            where=chosen("openings"),
        ).called("an opening opposite"),
    ),
    Composite(
        "load-per-area",
        ("Load for each square metre", "Last je Quadratmeter"),
        (
            "A load the parts of an object state adds up to no more than allowed for each square metre of the object, as a fire load.",
            "Eine Last, die die Teile eines Objekts angeben, ergibt zusammen höchstens den zulässigen Wert je Quadratmeter des Objekts, wie eine Brandlast.",
        ),
        {
            "way": way("parts", "den Teilen"),
            "parts": objects("Parts", "Teile", "The parts that carry a load.", "Die Teile, die eine Last tragen."),
            "load": prop("Load", "Last", "The number each part states.", "Die Zahl, die jedes Teil angibt."),
            "area": AREA,
            "limit": factor("Limit", "Grenzwert", "The most for each square metre, in the unit of the load.", "Das Höchste je Quadratmeter, in der Einheit der Last."),
        },
        over("sum", along("@way"), coalesce(stated("load"), 0.0), where=chosen("parts")).called("load") <= P("limit") * (stated("area") / unit(1, "m2")),
    ),
    Composite(
        "opening-per-storey",
        ("An opening on each storey", "Eine Öffnung in jedem Geschoss"),
        (
            "A storey of a stairwell or a shaft has openings of a kind that together have a least area.",
            "Ein Geschoss eines Treppenraums oder Schachts hat Öffnungen einer Art, die zusammen eine Mindestfläche haben.",
        ),
        {
            "way": way("openings", "den Öffnungen"),
            "openings": objects("Openings", "Öffnungen", "The openings that count.", "Die Öffnungen, die zählen."),
            "area": AREA,
            "least": quantity("Least area", "Kleinste Fläche", "What they have together.", "Was sie zusammen haben."),
        },
        over("sum", along("@way"), stated("area"), where=chosen("openings")).called("area of its openings") >= P("least"),
    ),
    Composite(
        "property-order-across-doors",
        ("Order of a value across doors", "Reihenfolge eines Werts über Türen"),
        (
            "From the space on one side of a door to that on the other a stated value falls by at least a step, as pressure or cleanliness.",
            "Vom Raum auf der einen Seite einer Tür zu dem auf der anderen fällt ein angegebener Wert um mindestens eine Stufe, wie Druck oder Reinheit.",
        ),
        {
            "way": way("spaces on both sides", "den Räumen auf beiden Seiten"),
            "first": objects("Higher side", "Höhere Seite", "The spaces that must have the higher value.", "Die Räume, die den höheren Wert haben müssen."),
            "second": objects("Lower side", "Niedrigere Seite", "The spaces that must have the lower value.", "Die Räume, die den niedrigeren Wert haben müssen."),
            "value": prop("Value", "Wert", "The value each space states.", "Der Wert, den jeder Raum angibt."),
            "step": quantity("Least step", "Kleinste Stufe", "By how much it falls at least.", "Um wie viel er mindestens fällt."),
        },
        (over("min", along("@way"), stated("value"), where=chosen("first")) - over("max", along("@way"), stated("value"), where=chosen("second"))).called("step") >= P("step"),
    ),
    Composite(
        "room-depth-by-height",
        ("Depth of a room by its height", "Raumtiefe nach Raumhöhe"),
        (
            "No place of a room lies farther from its windows than a multiple of its clear height.",
            "Keine Stelle eines Raums liegt weiter von seinen Fenstern entfernt als ein Vielfaches seiner lichten Höhe.",
        ),
        {
            "windows": objects("Windows", "Fenster", "The windows of the rooms; for each place the nearest counts.", "Die Fenster der Räume; für jede Stelle zählt das nächste."),
            "factor": factor("Factor", "Faktor", "How many times the height.", "Das Wievielfache der Höhe."),
        },
        m("farthest_distance;from=@windows").called("depth") <= m("clear_height") * P("factor"),
    ),
    Composite(
        "separation-between-uses",
        ("Separation between two uses", "Trennung zwischen zwei Nutzungen"),
        (
            "A wall or slab with a space of one kind on one side and one of another kind on the other states a value that is high enough, as sound insulation between dwellings.",
            "Eine Wand oder Decke mit einem Raum der einen Art auf der einen und einem der anderen Art auf der anderen Seite gibt einen ausreichend hohen Wert an, wie Schalldämmung zwischen Wohnungen.",
        ),
        {
            "way": way("spaces on both sides", "den Räumen auf beiden Seiten"),
            "first": objects("First use", "Erste Nutzung", "The spaces of the one kind.", "Die Räume der einen Art."),
            "second": objects("Second use", "Zweite Nutzung", "The spaces of the other kind.", "Die Räume der anderen Art."),
            "value": prop("Value", "Wert", "The number the wall or slab states.", "Die Zahl, die die Wand oder Decke angibt."),
            "least": factor("Least value", "Kleinster Wert", "The least it has to be.", "Was er mindestens sein muss."),
        },
        implies(
            (over("sum", along("@way"), 1.0, where=chosen("first")) >= 1.0) & (over("sum", along("@way"), 1.0, where=chosen("second")) >= 1.0),
            defined(stated("value")) & (stated("value") >= P("least")),
        ),
    ),
    Composite(
        "size-by-door-swing",
        ("Size of a cubicle by its door", "Größe einer Kabine nach ihrer Tür"),
        (
            "The cubicle behind a door is long enough: longer where the door opens into it than where it opens outwards.",
            "Die Kabine hinter einer Tür ist lang genug: länger, wo die Tür in sie hineinschlägt, als wo sie nach außen aufgeht.",
        ),
        {
            "way": way("spaces on both sides", "den Räumen auf beiden Seiten"),
            "cubicles": objects("Cubicles", "Kabinen", "The spaces whose size is asked for.", "Die Räume, nach deren Größe gefragt wird."),
            "inwards": length("Length, opening inwards", "Länge bei Aufschlag nach innen", "The least longer side where the door swings into the cubicle.", "Die kleinste längere Seite, wo die Tür in die Kabine schlägt."),
            "outwards": length("Length, opening outwards", "Länge bei Aufschlag nach außen", "The least longer side where it does not.", "Die kleinste längere Seite, wo sie es nicht tut."),
        },
        over(
            "all",
            "swing_spaces;path=@way;towards=@cubicles",
            implies(
                f("towards"),
                when(
                    f("into"),
                    over("all", member("space"), m("rectangle_side;side=length") >= P("inwards")),
                    over("all", member("space"), m("rectangle_side;side=length") >= P("outwards")),
                ),
            ),
        ),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("rooms")
s = SCENE
NUMBER, TEXT = ("number", None), ("string", None)
PROPERTIES = {
    "persons": NUMBER, "class": TEXT, "load": NUMBER, "alpha": NUMBER, "power": NUMBER, "pressure": NUMBER,
    "insulation": NUMBER, "accessible": TEXT, "size": ("quantity", "area"),
}
CONTAINED = "IfcRelContainedInSpatialStructure"


def room(name: str, east: float, north: float, wide: float = 5.0, deep: float = 4.0, high: float = 2.6, **states: object) -> None:
    s.put("IfcSpace", name, s.box((east, east + wide), (north, north + deep), (0, high)))
    if states:
        s.states(name, **states)


# Offices of 20 m2 for two and for four.
room("office for two", 0, 0, persons=2)
room("office for four", 10, 0, persons=4)

# Flats of rooms and balconies.
for name, east, balcony in (("flat with balcony", 0, 20.0), ("flat with loggia", 20, 4.0)):
    s.root("IfcZone", name, "$", "$")
    parts = [f"living room of {name}", f"outside of {name}"]
    for part, kind, area in zip(parts, ("Living", "Balcony"), (30.0, balcony), strict=True):
        s.token("IfcSpace", part)
        s.states(part, **{"class": kind}, size=("IFCAREAMEASURE", area))
    s.relate("IfcRelAssignsToGroup", name, parts, parts_last=False)

# Rooms with windows of 3 m2 and of 1 m2 in the wall towards y = 20.
for name, east, wide in (("bright room", 0, 2.0), ("dim room", 10, 0.7)):
    room(name, east, 20)
    s.put("IfcWindow", f"window of {name}", s.box((east + 1, east + 1 + wide), (19.8, 19.9), (0.9, 2.4)))
    s.states(f"window of {name}", size=("IFCAREAMEASURE", wide * 1.5))
    s.bounds(name, f"window of {name}")

# Storeys with toilets.
for name, east, toilets in (("storey with toilets", 0, 3), ("storey with one toilet", 20, 1)):
    s.root("IfcBuildingStorey", name, "$", "#13", "$", "$", ".ELEMENT.", "0.")
    s.states(name, persons=40)
    of = [f"toilet {index} on {name}" for index in range(toilets)]
    for index, toilet in enumerate(of):
        s.put("IfcSanitaryTerminal", toilet, s.box((east + index, east + index + 0.4), (40, 40.6), (0, 0.4)))
    s.relate(CONTAINED, name, of, parts_last=False)

# A boiler room of 15.6 m3 alone, and one with a hall behind an opening.
room("boiler room", 0, 60, wide=3.0, deep=2.0, power=20)
room("open boiler room", 20, 60, wide=3.0, deep=2.0, power=20)
room("hall beside", 23.2, 60, wide=10.0, deep=4.0)
s.put("IfcOpeningElement", "gap to the hall", s.box((23.0, 23.2), (60.5, 61.5), (0, 2.1)), "$,.OPENING.")

# Lift cars.
room("car large", 0, 80, wide=1.1, deep=2.1, high=2.2, **{"class": "Bed"})
room("car small", 10, 80, wide=1.1, deep=1.4, high=2.2, **{"class": "Bed"})

# Classrooms with a ceiling that absorbs, and with one that does not.
for name, east, alpha in (("quiet classroom", 0, 0.9), ("loud classroom", 20, 0.1)):
    room(name, east, 100, wide=9.0, deep=7.0, high=3.0)
    s.put("IfcCovering", f"ceiling of {name}", s.box((east, east + 9), (100, 107), (3.0, 3.1)))
    s.states(f"ceiling of {name}", alpha=alpha)
    s.bounds(name, f"ceiling of {name}")

# A plant and what it feeds.
s.root("IfcBuilding", "house with a plant", "$", "#13", "$", "$", ".ELEMENT.", "$", "$", "$")
for name, power in (("boiler", 30.0), ("radiator one", 12.0), ("radiator two", 14.0)):
    s.token("IfcBuildingElementProxy", name)
    s.states(name, power=power)

# Vents high and low in a room 3 m high.
room("garage", 0, 120, high=3.0)
for name, low in (("vent high", 2.6), ("vent low", 0.2)):
    s.put("IfcOpeningElement", name, s.box((5.0, 5.2), (121, 121.4), (low, low + 0.2)), "$,.OPENING.")
    s.bounds("garage", name)

# Rooms of 20 m2 and of 60 m2, each 2.6 m high.
room("small hall", 0, 140)
room("large hall", 20, 140, wide=10.0, deep=6.0)

# Ten dwellings, one of them accessible; five others, none.
for group, count in (("first", 10), ("second", 5)):
    for index in range(count):
        dwelling = f"{group} dwelling {index}"
        s.token("IfcSpace", dwelling)
        s.states(dwelling, accessible="yes" if group == "first" and index == 0 else "no")

# Openings opposite one another across a stable, and in one wall only.
for name, north in (("cross", 160), ("one-sided", 180)):
    room(f"{name} stable", 0, north, wide=8.0, deep=6.0)
    for index, (east, y) in enumerate(((2, north - 0.2), (2, north + 6.0) if name == "cross" else (5, north - 0.2))):
        opening = f"{name} shutter {index}"
        s.put("IfcWindow", opening, s.box((east, east + 1), (y, y + 0.2), (1, 2)))
        s.states(opening, size=("IFCAREAMEASURE", 1.0))
        s.bounds(f"{name} stable", opening)

# Stores with goods of 400 and of 4000.
for name, east, load in (("light store", 0, 200), ("full store", 10, 2000)):
    room(name, east, 200)
    goods = [f"goods {index} in {name}" for index in range(2)]
    for good in goods:
        s.token("IfcBuildingElementProxy", good)
        s.states(good, load=load)
    s.relate(CONTAINED, name, goods, parts_last=False)

# Doors of an operating theatre: pressure falls outwards, or not.
for name, east, outside in (("good", 0, 5.0), ("bad", 20, 20.0)):
    room(f"theatre {name}", east, 220, pressure=15.0)
    room(f"corridor {name}", east, 224.2, pressure=outside)
    s.put("IfcDoor", f"theatre door {name}", s.box((east + 1, east + 2), (224.0, 224.2), (0, 2.1)))

# Deep rooms behind a window.
for name, east, deep in (("shallow room", 0, 5.0), ("deep room", 20, 12.0)):
    room(name, east, 240, deep=deep)
    s.put("IfcWindow", f"front of {name}", s.box((east, east + 5), (239.8, 239.9), (0.9, 2.4)))

# Walls between two flats and within one.
for name, east, insulation in (("party wall", 0, 55.0), ("thin party wall", 20, 42.0)):
    s.put("IfcWall", name, s.box((east + 5, east + 5.2), (260, 264), (0, 2.6)))
    s.states(name, insulation=insulation)
    room(f"flat A beside {name}", east, 260)
    room(f"flat B beside {name}", east + 5.2, 260)

# Cubicles 1.2 m and 1.6 m long, their doors opening in.
for name, east, deep in (("short cubicle", 0, 1.2), ("long cubicle", 20, 1.6)):
    room(name, east, 280.2, wide=1.0, deep=deep)
    room(f"lobby before {name}", east - 1, 277, wide=3.0, deep=3.1)
    s.put("IfcDoor", f"door of {name}", s.box((0, 0.8), (0, 0.1), (0, 2.1)), place=s.placed(east + 0.1, 280.1))
OUT = s.placed(40.9, 280.2, 0.0, 180.0)
room("cubicle opening outwards", 40, 280.2, wide=1.0, deep=1.2)
room("lobby before it", 39, 277, wide=3.0, deep=3.1)
s.put("IfcDoor", "door opening outwards", s.box((0, 0.8), (0, 0.1), (0, 2.1)), place=OUT)

SIDES = path("axioval:derived.adjacent-space")
MEASURED = lambda name: {"type": "propertyReference", "propertySet": "axioval:measured", "property": name}  # noqa: E731
N = lambda value: {"type": "number", "value": value}  # noqa: E731

CASES = [
    Case("area-per-person", ["office for *"], {"quantity": MEASURED("plan_area"), "persons": reads("persons"), "first": q(8, "m2"), "each": q(6, "m2")}, fails=["office for four"]),
    Case(
        "area-by-class",
        ["flat with *"],
        {"way": path("axioval:relationship.group"), "parts": names("living room *", "outside *"), "area": reads("size"), "class": reads("class"),
         "factors": rows({"class": "Living", "factor": 1.0}, {"class": "Balcony", "factor": 0.5}), "least": q(35, "m2")},
        fails=["flat with loggia"],
    ),
    Case(
        "window-to-floor-ratio",
        ["bright room", "dim room"],
        {"way": path("axioval:relationship.space-boundary"), "windows": names("window *"), "window_area": reads("size"), "area": MEASURED("plan_area"), "least": N(0.125)},
        fails=["dim room"],
    ),
    Case(
        "count-by-stepped-table",
        ["storey with *"],
        {"way": path(CONTAINED), "counted": names("toilet *"), "base": reads("persons"),
         "numbers": rows({"up_to": 25.0, "number": 2.0}, {"up_to": 50.0, "number": 3.0}, {"number": 5.0})},
        fails=["storey with one toilet"],
    ),
    Case(
        "volume-per-load",
        ["boiler room", "open boiler room"],
        {"load": reads("power"), "each": q(4, "m3"), "openings": names("gap *"), "rooms": names("hall beside", "open boiler room")},
        fails=["boiler room"],
    ),
    Case("lift-size", ["car *"], {"class": reads("class"), "sizes": rows({"class": "Bed", "width": q(1.1, "m"), "length": q(2.1, "m")})}, fails=["car small"]),
    Case(
        "absorption-by-volume",
        ["quiet classroom", "loud classroom"],
        {"way": path("axioval:relationship.space-boundary"), "surfaces": names("ceiling *"), "area": MEASURED("plan_area"), "coefficient": reads("alpha"), "a": N(3.2), "b": N(1.17)},
        fails=["loud classroom"],
    ),
    Case("capacity-against-demand", ["house with a plant"], {"providers": names("boiler"), "capacity": reads("power"), "users": names("radiator *"), "demand": reads("power"), "factor": N(1.0)}),
    Case("capacity-against-demand", ["house with a plant"], {"providers": names("boiler"), "capacity": reads("power"), "users": names("radiator *"), "demand": reads("power"), "factor": N(1.2)}, fails=["house with a plant"]),
    Case("position-in-room-height", ["vent high", "vent low"], {"way": path("axioval:relationship.space-boundary:backward"), "rooms": names("garage"), "from": N(0.67), "to": N(1.0)}, fails=["vent low"]),
    Case("room-height-by-area", ["small hall", "large hall"], {"heights": rows({"area": q(50, "m2"), "height": q(2.5, "m")}, {"height": q(2.75, "m")})}, fails=["large hall"]),
    Case("room-height-by-area", ["small hall"], {"height": q(2.2, "m"), "share": N(0.5)}),
    Case("share-of-population", ["house with a plant"], {"population": names("first dwelling *"), "met": {"type": "selector", "value": {"kind": "property", "propertySet": "axioval:test.set", "property": "axioval:test.accessible", "operator": "equals", "value": {"type": "string", "value": "yes"}}}, "least": N(0.1)}),
    Case("share-of-population", ["house with a plant"], {"population": names("second dwelling *"), "met": {"type": "selector", "value": {"kind": "property", "propertySet": "axioval:test.set", "property": "axioval:test.accessible", "operator": "equals", "value": {"type": "string", "value": "yes"}}}, "least": N(0.1)}, fails=["house with a plant"]),
    Case(
        "cross-ventilation-openings",
        ["cross shutter 0", "one-sided shutter 0"],
        {"way": path("IfcRelSpaceBoundary:backward", "IfcRelSpaceBoundary"), "openings": names("* shutter *"), "area": reads("size"), "least": q(0.8, "m2"), "distance": q(10, "m"), "tolerance": q(20, "deg")},
        fails=["one-sided shutter 0"],
    ),
    Case("load-per-area", ["light store", "full store"], {"way": path(CONTAINED), "parts": names("goods *"), "load": reads("load"), "area": MEASURED("plan_area"), "limit": N(50.0)}, fails=["full store"]),
    Case("opening-per-storey", ["bright room", "dim room"], {"way": path("axioval:relationship.space-boundary"), "openings": names("window *"), "area": reads("size"), "least": q(1.5, "m2")}, fails=["dim room"]),
    Case("property-order-across-doors", ["theatre door *"], {"way": SIDES, "first": names("theatre good", "theatre bad"), "second": names("corridor good", "corridor bad"), "value": reads("pressure"), "step": {"type": "quantity", "value": 5, "unit": "1"}}, fails=["theatre door bad"]),
    Case("room-depth-by-height", ["shallow room", "deep room"], {"windows": names("front of *"), "factor": N(3.0)}, fails=["deep room"]),
    Case("separation-between-uses", ["party wall", "thin party wall"], {"way": path("axioval:derived.adjacent-across"), "first": names("flat A *"), "second": names("flat B *"), "value": reads("insulation"), "least": N(53.0)}, fails=["thin party wall"]),
    Case(
        "size-by-door-swing",
        ["door of *", "door opening outwards"],
        {"way": SIDES, "cubicles": names("* cubicle", "cubicle *"), "inwards": q(1.5, "m"), "outwards": q(1.2, "m")},
        fails=["door of short cubicle"],
    ),
]
