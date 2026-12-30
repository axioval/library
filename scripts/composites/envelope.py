"""Composites for roofs, the envelope and its layers (axioval/library#14)."""

from kit import (
    NOTHING,
    Case,
    Composite,
    P,
    Scene,
    along,
    angle,
    area,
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
    value,
    volume,
    when,
    words,
)

AROUND = objects("Around", "Ringsum", "What holds the water back: curbs, walls, parapets.", "Was das Wasser hält: Aufkantungen, Wände, Attiken.", default=NOTHING)
LAYER = coalesce(f("layer_category"), f("layer_name"), f("material"), "")
#: The layers of an element, inside first where a room lies on one side of it.
LAYERS = "layers;spaces=@rooms"
ROOMS = objects("Rooms", "Räume", "The rooms, which tell what is the inside of the element.", "Die Räume; sie sagen, wo die Innenseite des Bauteils ist.")
SIDE = lookup("layers", "side", layer=LAYER)


def of_materials(column: str, kind_en: str, kind_de: str):
    return table(
        "Materials", "Materialien",
        f"The {kind_en} of each material, by its name in the layers.",
        f"{kind_de} jedes Materials, nach seinem Namen in den Schichten.",
        ("material", "textPattern", True, "Material", "Material"),
        (column, "quantity", True, kind_en.capitalize(), kind_de),
    )


def of_layer(column: str):
    return lookup("materials", column, material=coalesce(f("material"), "air"))


LEVELS = over("sum", along("@way"), power(value(10.0), stated("level") / 10.0), where=chosen("parts"))
PASSING = over("sum", along("@way"), stated("area") * power(value(10.0), stated("level") / -10.0), where=chosen("parts"))
SURFACE = over("sum", along("@way"), stated("area"), where=chosen("parts"))
SITUATION = {"situation": coalesce(stated("situation"), ""), "up_to": coalesce(stated("height"), unit(0, "m"))}
STEP = {"up_to": "upTo"}
FAR = unit(1_000_000, "m")
EDGES = "guard_edges;barrier_gap=@gap;platform_gap=@reach;landing_gap=0;landing_width=1;climb_distance=0;climb_side=0;barriers=@devices"
LOWEST = over("min", EDGES, f("start_z"))
ROOF_AREA = over("sum", "face_pieces;face=top", f("area"))


def vents(line: str):
    return over(
        "sum",
        picked("vents"),
        when(m(f"distance_to_feature;feature={line};roofs=@anchor") <= P("reach"), stated("area"), unit(0, "m2")),
    )


COMPOSITES = [
    Composite(
        "height-above-surface-limit",
        ("Height above the surface beside it", "Höhe über der Fläche daneben"),
        (
            "An upstand, a kerb, a terminal or a parapet rises between two heights above the surface beside it, or as high as a table asks for by another value.",
            "Eine Aufkantung, ein Bord, ein Auslass oder eine Attika ragt zwischen zwei Höhen über die Fläche daneben oder so hoch, wie eine Tabelle nach einem anderen Wert verlangt.",
        ),
        {
            "surfaces": objects("Surfaces", "Flächen", "The surfaces it rises above.", "Die Flächen, über die es ragt."),
            "edge": words("Edge", "Kante", "`top` or `bottom`: the edge measured from.", "`top` (oben) oder `bottom` (unten): die Kante, von der gemessen wird."),
            "least": length("At least", "Mindestens", "The least height.", "Die kleinste Höhe.", optional=True),
            "most": length("At most", "Höchstens", "The greatest height.", "Die größte Höhe.", optional=True),
            "by": prop("By", "Nach", "The value the table goes by, such as the pitch of the roof.", "Der Wert, nach dem sich die Tabelle richtet, etwa die Dachneigung.", optional=True),
            "heights": table("Heights", "Höhen", "The least height up to each value; a row without a value holds beyond the last.", "Die kleinste Höhe bis zu jedem Wert; eine Zeile ohne Wert gilt darüber hinaus.", ("by", "quantity", False, "Up to", "Bis"), ("height", "quantity", True, "Least height", "Kleinste Höhe"), optional=True),
        },
        implies(defined(P("least")), m("height_above_surface;surface=@surfaces;edge=@edge") >= P("least")).called("high enough")
        & implies(defined(P("most")), m("height_above_surface;surface=@surfaces;edge=@edge") <= P("most")).called("low enough")
        & coalesce(m("height_above_surface;surface=@surfaces;edge=@edge") >= lookup("heights", "height", {"by": "upTo"}, by=stated("by")), True).called("as high as the table asks for"),
    ),
    Composite(
        "basin-capacity",
        ("Capacity of a basin", "Fassungsvermögen eines Beckens"),
        (
            "A basin, a bund or a floor holds a volume, or what the tanks in it state they hold times a factor, before water runs over.",
            "Ein Becken, eine Auffangwanne oder ein Boden fasst ein Volumen oder das, was die Behälter darin angeben, mal einem Faktor, bevor Wasser überläuft.",
        ),
        {
            "around": AROUND,
            "level": length("Water level", "Wasserstand", "How high it may stand in the model; up to where it runs over without it.", "Wie hoch es im Modell stehen darf; ohne Angabe bis zum Überlauf.", optional=True),
            "volume": volume("Volume", "Volumen", "The least volume.", "Das kleinste Volumen.", default=unit(0, "m3")),
            "tanks": objects("Tanks", "Behälter", "The tanks standing in it.", "Die Behälter, die darin stehen.", default=NOTHING),
            "contents": prop("Contents", "Inhalt", "The volume each tank states.", "Das Volumen, das jeder Behälter angibt.", optional=True),
            "factor": factor("Factor", "Faktor", "How much of the greatest tank it has to hold.", "Wie viel des größten Behälters es fassen muss.", default={"type": "number", "value": 1.0}),
        },
        over("sum", "water_basins;with=@around;level=@level", f("volume")).called("volume held")
        >= call("max", P("volume"), coalesce(over("max", picked("tanks"), stated("contents")), unit(0, "m3")) * P("factor")).called("volume needed"),
    ),
    Composite(
        "layer-continuity",
        ("Layer that runs on", "Durchlaufende Schicht"),
        (
            "The insulation, the airtight or the waterproof layer of an element runs on into every element it meets, with no gap wider than allowed.",
            "Die Dämmung, die luftdichte oder die abdichtende Schicht eines Bauteils läuft in jedes Bauteil weiter, auf das es trifft, ohne breiteren Spalt als zulässig.",
        ),
        {
            "others": objects("Elements it meets", "Angrenzende Bauteile", "The walls, slabs and roofs it may meet.", "Die Wände, Decken und Dächer, auf die es treffen kann."),
            "layer": words("Layer", "Schicht", "A regular expression for the category, name or material of the layer, such as `.*nsulation.*`.", "Ein regulärer Ausdruck für Kategorie, Name oder Material der Schicht, etwa `.*nsulation.*`."),
            "gap": length("Greatest gap", "Größter Spalt", "How far apart the layers may lie.", "Wie weit die Schichten auseinanderliegen dürfen."),
        },
        over("none", "layer_junctions;with=@others;layer=@layer", coalesce(f("gap") > P("gap"), True)),
    ),
    Composite(
        "drainage-of-surface",
        ("Drainage of a surface", "Entwässerung einer Fläche"),
        (
            "Water reaches an outlet from every point of a surface with a least fall, and no point lies farther from one than allowed.",
            "Von jeder Stelle einer Fläche erreicht Wasser mit einem Mindestgefälle einen Ablauf, und keine Stelle liegt weiter davon entfernt als zulässig.",
        ),
        {
            "outlets": objects("Outlets", "Abläufe", "The drains and gutters.", "Die Abläufe und Rinnen."),
            "fall": factor("Least fall", "Mindestgefälle", "Rise over run.", "Höhe je Länge."),
            "area": area("Area without drainage", "Fläche ohne Abfluss", "What may stay undrained.", "Was nicht entwässert sein darf.", default=unit(0.01, "m2")),
            "way": length("Longest way", "Längster Weg", "The longest way of the water.", "Der längste Weg des Wassers.", optional=True),
        },
        (m("undrained_area;outlets=@outlets;minimum_fall=@fall").called("undrained") <= P("area")).called("drained everywhere")
        & implies(defined(P("way")), m("drainage_path;outlets=@outlets;minimum_fall=@fall") <= P("way")).called("near enough to an outlet"),
    ),
    Composite(
        "outlet-capacity-by-catchment",
        ("Capacity of an outlet", "Leistung eines Ablaufs"),
        (
            "An outlet can take the rain that falls on the part of a surface whose water reaches it.",
            "Ein Ablauf kann den Regen aufnehmen, der auf den Teil einer Fläche fällt, dessen Wasser ihn erreicht.",
        ),
        {
            "surfaces": objects("Surfaces", "Flächen", "The roofs and floors that may drain into it.", "Die Dächer und Böden, die in ihn entwässern können."),
            "capacity": prop("Capacity", "Leistung", "The number the outlet states, such as litres a second.", "Die Zahl, die der Ablauf angibt, etwa Liter je Sekunde."),
            "rain": factor("Rain", "Regen", "How much falls on each square metre, in the unit of the capacity, with the runoff coefficient.", "Wie viel auf jeden Quadratmeter fällt, in der Einheit der Leistung, samt Abflussbeiwert."),
        },
        stated("capacity").called("capacity")
        >= (over("sum", picked("surfaces"), m("plan_area") - m("undrained_area;outlets=@anchor")).called("area drained") / unit(1, "m2") * P("rain")).called("needed"),
    ),
    Composite(
        "closed-loop",
        ("Closed loop", "Geschlossener Ring"),
        (
            "The parts of a tape, a conductor or a seal meet another at both ends, and the loop is no larger than allowed.",
            "Die Teile eines Bands, eines Leiters oder einer Dichtung treffen an beiden Enden auf ein anderes, und der Ring ist nicht größer als zulässig.",
        ),
        {
            "parts": objects("Parts", "Teile", "All parts of the loop.", "Alle Teile des Rings."),
            "gap": length("Gap", "Fuge", "How far apart two ends may lie and still meet.", "Wie weit zwei Enden auseinanderliegen und noch zusammentreffen."),
            "length": length("Greatest length", "Größte Länge", "The longer side of the loop.", "Die längere Seite des Rings.", optional=True),
            "width": length("Greatest width", "Größte Breite", "Its shorter side.", "Seine kürzere Seite.", optional=True),
        },
        over("none", "member_ends;with=@parts;along=axis;reach=@gap", f("free")).called("no open end")
        & implies(defined(P("length")), over("all", "joined_outline;of=@parts", f("length") <= P("length"))).called("short enough")
        & implies(defined(P("width")), over("all", "joined_outline;of=@parts", f("width") <= P("width"))).called("narrow enough"),
    ),
    Composite(
        "composed-sound-level",
        ("Sound of several parts", "Schall mehrerer Teile"),
        (
            "The sound reduction of a wall composed of parts, each by its area, reaches a value; or the levels of several sources add up to at most one.",
            "Die Schalldämmung einer aus Teilen zusammengesetzten Wand, jedes nach seiner Fläche, erreicht einen Wert; oder die Pegel mehrerer Quellen ergeben zusammen höchstens einen.",
        ),
        {
            "way": steps("Path to the parts", "Weg zu den Teilen", "The relationship steps to the parts or sources.", "Die Beziehungsschritte zu den Teilen oder Quellen."),
            "parts": objects("Parts", "Teile", "Those of them that count.", "Die davon, die zählen."),
            "level": prop("Level", "Pegel", "The number in decibels each states: its reduction, or its level.", "Die Zahl in Dezibel, die jedes angibt: seine Dämmung oder seinen Pegel."),
            "area": prop("Area", "Fläche", "The area of each part.", "Die Fläche jedes Teils.", optional=True),
            "reduction": factor("Least reduction", "Kleinste Dämmung", "The least reduction of all parts together.", "Die kleinste Dämmung aller Teile zusammen.", optional=True),
            "most": factor("Greatest level", "Größter Pegel", "The greatest level of all sources together.", "Der größte Pegel aller Quellen zusammen.", optional=True),
        },
        implies(defined(P("reduction")), (call("log10", PASSING / SURFACE) * -10.0).called("reduction") >= P("reduction"))
        & implies(defined(P("most")), (call("log10", LEVELS) * 10.0).called("level") <= P("most")),
    ),
    Composite(
        "decoupling-gap",
        ("Decoupled from its neighbours", "Von Nachbarn entkoppelt"),
        (
            "A part keeps a gap to its neighbours, or a strip lies between them that touches both.",
            "Ein Bauteil hält einen Spalt zu seinen Nachbarn, oder ein Streifen liegt dazwischen, der beide berührt.",
        ),
        {
            "neighbours": objects("Neighbours", "Nachbarn", "What it must not touch.", "Was es nicht berühren darf."),
            "gap": length("Gap", "Spalt", "The least gap.", "Der kleinste Spalt."),
            "strips": objects("Strips", "Streifen", "The strips or bearings between.", "Die Streifen oder Lager dazwischen.", default=NOTHING),
            "touch": length("Touching", "Berührung", "How near counts as touching.", "Wie nah als Berührung zählt.", default=unit(0.002, "m")),
        },
        over(
            "none",
            picked("neighbours"),
            (m("distance;to=@anchor") < P("gap"))
            & ((m("distance;to=@anchor") <= unit(0, "m")) | ~(coalesce(m("distance;to=@strips") <= P("touch"), False) & coalesce(m("distance;to=@strips", of_subject=True) <= P("touch"), False))),
        ),
    ),
    Composite(
        "insulation-by-place",
        ("Insulation by place", "Dämmung nach Ort"),
        (
            "The insulation of a pipe or duct is as thick as a table asks for by its size and by the class of each space it runs through.",
            "Die Dämmung eines Rohrs oder Kanals ist so dick, wie eine Tabelle nach seiner Größe und der Klasse jedes Raums verlangt, durch den es verläuft.",
        ),
        {
            "way": steps("Path to the spaces", "Weg zu den Räumen", "The relationship steps to the spaces it runs through.", "Die Beziehungsschritte zu den Räumen, durch die es verläuft."),
            "insulation": prop("Insulation", "Dämmung", "The thickness the pipe states.", "Die Dicke, die das Rohr angibt."),
            "size": prop("Size", "Größe", "Its size, measured or stated.", "Seine Größe, gemessen oder angegeben."),
            "class": prop("Class of the space", "Klasse des Raums", "The class each space states, such as heated.", "Die Klasse, die jeder Raum angibt, etwa beheizt."),
            "thicknesses": table("Thicknesses", "Dicken", "The least thickness for each class up to each size; a row without a size holds beyond the last.", "Die kleinste Dicke für jede Klasse bis zu jeder Größe; eine Zeile ohne Größe gilt darüber hinaus.", ("class", "textPattern", True, "Class", "Klasse"), ("size", "quantity", False, "Size up to", "Größe bis"), ("thickness", "quantity", True, "Least thickness", "Kleinste Dicke")),
        },
        over(
            "none",
            along("@way"),
            coalesce(own("insulation"), unit(0, "m")) < lookup("thicknesses", "thickness", {"size": "upTo"}, size=own("size"), **{"class": coalesce(stated("class"), "")}),
        ),
    ),
    Composite(
        "lightning-protection",
        ("Protected from lightning", "Vor Blitzschlag geschützt"),
        (
            "Air terminals leave no face, edge or corner of an object open to a rolling sphere, or to a strike outside their protection angle.",
            "Fangeinrichtungen lassen keine Fläche, Kante oder Ecke eines Objekts für eine Blitzkugel oder einen Einschlag außerhalb ihres Schutzwinkels frei.",
        ),
        {
            "terminals": objects("Air terminals", "Fangeinrichtungen", "The rods, wires and meshes.", "Die Stangen, Drähte und Maschen."),
            "others": objects("Others around", "Andere ringsum", "What else a sphere rests against.", "Woran eine Kugel sonst anliegt.", optional=True),
            "radius": length("Radius of the sphere", "Radius der Kugel", "Either this or the angle.", "Entweder dies oder der Winkel.", optional=True),
            "angle": angle("Protection angle", "Schutzwinkel", "From the vertical.", "Gegen die Senkrechte.", optional=True),
            "ground": length("Height of the ground", "Höhe des Geländes", "In the model; the sphere rests on it.", "Im Modell; die Kugel liegt darauf auf.", optional=True),
        },
        how_many("strike_places;terminals=@terminals;others=@others;radius=@radius;angle=@angle;ground=@ground").called("places open to a strike") <= 0,
    ),
    Composite(
        "mass-per-area",
        ("Mass for each square metre", "Flächenbezogene Masse"),
        (
            "The layers of an element, each its thickness times the density of its material, weigh between bounds for each square metre.",
            "Die Schichten eines Bauteils, jede ihre Dicke mal der Dichte ihres Materials, wiegen je Quadratmeter zwischen Grenzen.",
        ),
        {
            "materials": of_materials("density", "density", "Dichte"),
            "least": quantity("At least", "Mindestens", "The least mass for each square metre.", "Die kleinste Masse je Quadratmeter.", optional=True),
            "most": quantity("At most", "Höchstens", "The greatest mass for each square metre.", "Die größte Masse je Quadratmeter.", optional=True),
        },
        implies(defined(P("least")), over("sum", "layers", f("thickness") * of_layer("density")).called("mass") >= P("least"))
        & implies(defined(P("most")), over("sum", "layers", f("thickness") * of_layer("density")) <= P("most")),
    ),
    Composite(
        "shading-angle",
        ("Shading angle", "Verschattungswinkel"),
        (
            "What stands before a window, or a projection above it, rises to an angle over the horizon between bounds.",
            "Was vor einem Fenster steht oder darüber auskragt, steigt auf einen Winkel über dem Horizont zwischen Grenzen.",
        ),
        {
            "obstacles": objects("Obstacles", "Hindernisse", "The buildings, trees and projections.", "Die Gebäude, Bäume und Auskragungen."),
            "sector": angle("Sector", "Sektor", "How wide it is looked out of the window.", "Wie weit aus dem Fenster geblickt wird."),
            "least": angle("At least", "Mindestens", "The least angle, for shading.", "Der kleinste Winkel, für Verschattung.", optional=True),
            "most": angle("At most", "Höchstens", "The greatest angle, for daylight.", "Der größte Winkel, für Tageslicht.", optional=True),
        },
        implies(defined(P("least")), m("obstruction_angle;obstacles=@obstacles;sector=@sector") >= P("least"))
        & implies(defined(P("most")), m("obstruction_angle;obstacles=@obstacles;sector=@sector") <= P("most")),
    ),
    Composite(
        "thermal-transmittance",
        ("Thermal transmittance", "Wärmedurchgangskoeffizient"),
        (
            "One over the thermal resistance of the layers and of both surfaces stays within a limit.",
            "Der Kehrwert des Wärmedurchlasswiderstands der Schichten samt beiden Übergängen bleibt in einer Grenze.",
        ),
        {
            "materials": of_materials("lambda", "thermal conductivity", "Wärmeleitfähigkeit"),
            "surfaces": quantity("Resistance of the surfaces", "Übergangswiderstände", "Of the inner and the outer surface together, in m2 K/W.", "Der inneren und der äußeren Oberfläche zusammen, in m2 K/W."),
            "limit": quantity("Greatest transmittance", "Größter Durchgang", "In W/(m2 K).", "In W/(m2 K)."),
        },
        (value(1.0) / (over("sum", "layers", f("thickness") / of_layer("lambda")) + P("surfaces"))).called("transmittance") <= P("limit"),
    ),
    Composite(
        "compactness-limit",
        ("Compactness and glazing", "Kompaktheit und Verglasung"),
        (
            "The envelope of a building is small for its volume, and its windows take at most a share of the envelope towards a direction.",
            "Die Hülle eines Gebäudes ist klein für sein Volumen, und seine Fenster nehmen höchstens einen Anteil der Hülle in einer Himmelsrichtung ein.",
        ),
        {
            "envelope": objects("Envelope", "Hülle", "The walls, roofs, slabs, windows and doors around the building.", "Die Wände, Dächer, Decken, Fenster und Türen um das Gebäude."),
            "compactness": factor("Greatest ratio", "Größtes Verhältnis", "Area over volume, per metre.", "Fläche durch Volumen, je Meter.", optional=True),
            "windows": objects("Windows", "Fenster", "The glazed parts.", "Die verglasten Teile.", optional=True),
            "toward": words("Direction", "Himmelsrichtung", "`north`, `east`, `south` or `west`; every direction without it.", "`north`, `east`, `south` oder `west`; ohne Angabe jede.", optional=True),
            "share": factor("Greatest share of windows", "Größter Fensteranteil", "Of the envelope looking there.", "An der Hülle, die dorthin blickt.", optional=True),
        },
        implies(defined(P("compactness")), m("compactness;elements=@envelope") <= P("compactness")).called("compact enough")
        & implies(defined(P("share")), m("envelope_area;elements=@windows;toward=@toward") <= m("envelope_area;elements=@envelope;toward=@toward") * P("share")).called("windows small enough"),
    ),
    Composite(
        "exposure-class-by-situation",
        ("Class by situation", "Klasse nach Lage"),
        (
            "The exposure or use class a part states is one a table allows for where it lies: its situation and its height.",
            "Die Expositions- oder Nutzungsklasse, die ein Bauteil angibt, ist eine, die eine Tabelle für seine Lage zulässt: seine Situation und seine Höhe.",
        ),
        {
            "situation": prop("Situation", "Situation", "The text that tells where it lies, stated or derived.", "Der Text, der sagt, wo es liegt, angegeben oder abgeleitet.", optional=True),
            "height": prop("Height", "Höhe", "The height that counts, measured or stated.", "Die Höhe, die zählt, gemessen oder angegeben.", optional=True),
            "class": prop("Class", "Klasse", "The class the part states.", "Die Klasse, die das Bauteil angibt."),
            "classes": table("Classes", "Klassen", "For each situation and height one row with the class allowed, `*` standing for any part of it; a row without a height holds beyond the last.", "Für jede Situation und Höhe eine Zeile mit der zulässigen Klasse, in der `*` für jeden Teil steht; eine Zeile ohne Höhe gilt darüber hinaus.", ("situation", "textPattern", True, "Situation", "Situation"), ("up_to", "quantity", False, "Height up to", "Höhe bis"), ("class", "textPattern", True, "Allowed class", "Zulässige Klasse")),
        },
        (
            defined(lookup("classes", "class", STEP, **SITUATION, **{"class": coalesce(stated("class"), "")}))
            & coalesce(lookup("classes", "up_to", STEP, **SITUATION, **{"class": coalesce(stated("class"), "")}), FAR).eq(coalesce(lookup("classes", "up_to", STEP, **SITUATION), FAR))
        ).called("the class allowed there"),
    ),
    Composite(
        "layer-order",
        ("Order of layers", "Reihenfolge der Schichten"),
        (
            "Some layers of an element lie inside of others, such as the vapour barrier inside of the insulation.",
            "Bestimmte Schichten eines Bauteils liegen innen vor anderen, etwa die Dampfsperre vor der Dämmung.",
        ),
        {
            "layers": table("Layers", "Schichten", "Each layer by its category, name or material, and its side: `inner` or `outer`.", "Jede Schicht nach Kategorie, Name oder Material und ihre Seite: `inner` (innen) oder `outer` (außen).", ("layer", "textPattern", True, "Layer", "Schicht"), ("side", "string", True, "Side", "Seite")),
            "rooms": ROOMS,
        },
        over("any", LAYERS, coalesce(SIDE.eq("inner"), False)).called("an inner layer")
        & over("any", LAYERS, coalesce(SIDE.eq("outer"), False)).called("an outer layer")
        & (
            over("max", LAYERS, when(coalesce(SIDE.eq("inner"), False), f("from_inside"), unit(-1000, "m")))
            < over("min", LAYERS, when(coalesce(SIDE.eq("outer"), False), f("from_inside"), unit(1000, "m")))
        ).called("the inner before the outer"),
    ),
    Composite(
        "line-device-along-edge",
        ("Device along an edge", "Vorrichtung entlang einer Kante"),
        (
            "Along each open edge of a slab or roof, or along its lowest alone, a guard, a rail or a gutter runs over a share of the length.",
            "An jeder freien Kante einer Decke oder eines Dachs oder nur an der tiefsten verläuft über einen Anteil der Länge ein Geländer, eine Schiene oder eine Rinne.",
        ),
        {
            "devices": objects("Devices", "Vorrichtungen", "The guards, rails or gutters.", "Die Geländer, Schienen oder Rinnen."),
            "reach": length("Reach", "Reichweite", "How far from the edge they may run.", "Wie weit von der Kante sie verlaufen dürfen."),
            "gap": length("Gap", "Lücke", "The widest gap that does not break them.", "Die breiteste Lücke, die sie nicht unterbricht."),
            "share": factor("Share", "Anteil", "The least share of each edge.", "Der kleinste Anteil jeder Kante."),
            "lowest": flag("Lowest edge only", "Nur tiefste Kante", "Whether only the lowest edge counts, as for a gutter.", "Ob nur die tiefste Kante zählt, wie bei einer Rinne.", default={"type": "boolean", "value": False}),
        },
        over(
            "none",
            EDGES,
            (~P("lowest") | ((f("start_z") <= LOWEST + unit(0.01, "m")) & (f("end_z") <= LOWEST + unit(0.01, "m")))) & (coalesce(f("barrier_share"), 0.0) < P("share")),
        ),
    ),
    Composite(
        "ponding-depth",
        ("Depth of standing water", "Tiefe stehenden Wassers"),
        (
            "Water on a roof or floor stands nowhere deeper than allowed before it runs over.",
            "Wasser auf einem Dach oder Boden steht nirgends tiefer als zulässig, bevor es überläuft.",
        ),
        {
            "around": AROUND,
            "depth": length("Greatest depth", "Größte Tiefe", "How deep it may stand.", "Wie tief es stehen darf."),
        },
        over("none", "water_basins;with=@around", f("depth") > P("depth")),
    ),
    Composite(
        "roof-ventilation",
        ("Ventilation of a roof", "Belüftung eines Dachs"),
        (
            "The vents near the eaves of a roof, and those near its ridge, each amount to a share of the area of the roof.",
            "Die Lüftungsöffnungen an der Traufe eines Dachs und die an seinem First ergeben jeweils einen Anteil der Dachfläche.",
        ),
        {
            "vents": objects("Vents", "Lüftungsöffnungen", "The vents.", "Die Lüftungsöffnungen."),
            "area": prop("Free area", "Freier Querschnitt", "The area each vent states.", "Die Fläche, die jede Öffnung angibt."),
            "reach": length("Reach", "Reichweite", "How near to the line a vent counts.", "Wie nah an der Linie eine Öffnung zählt."),
            "eaves": factor("Share at the eaves", "Anteil an der Traufe", "Of the area of the roof.", "Der Dachfläche."),
            "ridge": factor("Share at the ridge", "Anteil am First", "Of the area of the roof.", "Der Dachfläche."),
        },
        (vents("eaves").called("vents at the eaves") >= ROOF_AREA * P("eaves")) & (vents("ridge").called("vents at the ridge") >= ROOF_AREA * P("ridge")),
    ),
    Composite(
        "zone-by-edge-distance",
        ("Value by distance from an edge", "Wert nach Abstand vom Rand"),
        (
            "The nearer a part lies to an edge or a corner, the higher the value it has to state, by a table, such as fixings against wind.",
            "Je näher ein Teil an einem Rand oder einer Ecke liegt, desto höher ist nach einer Tabelle der Wert, den es angeben muss, etwa Befestigungen gegen Wind.",
        ),
        {
            "edges": objects("Edges", "Ränder", "The parts that stand at the edge, such as a parapet.", "Die Teile, die am Rand stehen, etwa eine Attika."),
            "value": prop("Value", "Wert", "The number the part states.", "Die Zahl, die das Teil angibt."),
            "values": table("Values", "Werte", "The least value up to each distance; a row without a distance holds beyond the last.", "Der kleinste Wert bis zu jedem Abstand; eine Zeile ohne Abstand gilt darüber hinaus.", ("distance", "quantity", False, "Distance up to", "Abstand bis"), ("value", "number", True, "Least value", "Kleinster Wert")),
        },
        stated("value") >= lookup("values", "value", {"distance": "upTo"}, distance=m("distance;to=@edges;projection=horizontal")).called("needed"),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("envelope")
PROPERTIES = {
    "contents": ("quantity", "volume"), "capacity": ("number", None), "level": ("number", None), "size": ("quantity", "length"),
    "insulation": ("quantity", "length"), "class": ("string", None), "situation": ("string", None), "area": ("quantity", "area"), "fixings": ("number", None),
}
s = SCENE
T = lambda of: {"type": "string", "value": of}  # noqa: E731
N = lambda of: {"type": "number", "value": of}  # noqa: E731
YES = {"type": "boolean", "value": True}
MEASURED = lambda name: {"type": "propertyReference", "propertySet": "axioval:measured", "property": name}  # noqa: E731
LENGTH, AREA, VOLUME = "IFCLENGTHMEASURE", "IFCAREAMEASURE", "IFCVOLUMEMEASURE"


def frame(kind: str, name: str, x: tuple[float, float], y: tuple[float, float], z: tuple[float, float], thick: float, tail: str | None = None, sides: int = 4) -> None:
    """Upright parts along the inside of a rectangle."""
    (x0, x1), (y0, y1) = x, y
    parts = [((x0, x1), (y0, y0 + thick)), ((x0, x1), (y1 - thick, y1)), ((x0, x0 + thick), (y0 + thick, y1 - thick)), ((x1 - thick, x1), (y0 + thick, y1 - thick))]
    for index, (across, along_) in enumerate(parts[:sides]):
        s.put(kind, f"{name} {index}", s.box(across, along_, z), tail)


# Curbs 0.2 m and 0.1 m high on a roof.
s.put("IfcSlab", "flat roof", s.box((0, 10), (0, 5), (-0.2, 0)))
for name, x, high in (("high curb", 2, 0.2), ("low curb", 6, 0.1)):
    s.put("IfcBuildingElementProxy", name, s.box((x, x + 1), (2, 2.2), (0, high)))

# Trays 4 m by 4 m, with rims of 0.3 m and 0.1 m, and a tank each.
for name, x, high in (("deep tray", 0, 0.3), ("shallow tray", 20, 0.1)):
    s.put("IfcSlab", name, s.box((x, x + 4.4), (20, 24.4), (-0.2, 0)))
    frame("IfcWall", f"rim of {name}", (x, x + 4.4), (20, 24.4), (0, high), 0.2)
s.token("IfcTank", "tank")
s.states("tank", contents=(VOLUME, 3.0))

# Two pairs of walls in a line: the insulation of one runs on, that of the other stops.
for name, y, other in (("insulated wall", 40, "Mineral wool"), ("interrupted wall", 50, "Brick")):
    s.put("IfcWall", name, s.box((0, 5), (y, y + 0.4), (0, 3)))
    s.put("IfcWall", f"next to {name}", s.box((5, 10), (y, y + 0.4), (0, 3)))
    s.layered(name, ("", "Concrete", 0.2), ("", "Mineral wool", 0.2))
    s.layered(f"next to {name}", ("", "Concrete", 0.2), ("", other, 0.2))

# A roof falling to a gutter, and a level one; gutters that take 2 l/s and 1 l/s.
for name, x, low, capacity in (("falling roof", 0, 0.3, 2.0), ("level roof", 30, 0.0, 1.0), ("falling roof with a small gutter", 60, 0.3, 1.0)):
    s.put("IfcSlab", name, s.slanted((x, x + 10), (60, 65), (low, 0.0), 0.2))
    s.put("IfcWasteTerminal", f"gutter of {name}", s.box((x + 9.8, x + 10.2), (59.9, 65.1), (-0.3, 0.05)))
    s.states(f"gutter of {name}", capacity=capacity)

# A tape in a closed square, and one open at a side.
for name, x, sides in (("closed", 0, 4), ("open", 10, 3)):
    corners = [(x + 0.0, 80.0), (x + 3.0, 80.0), (x + 3.0, 83.0), (x + 0.0, 83.0), (x + 0.0, 80.0)]
    for index in range(sides):
        (ax, ay), (bx, by) = corners[index], corners[index + 1]
        s.put("IfcCableSegment", f"tape {index} {name}", s.swept([(ax, ay, 0.0), (bx, by, 0.0)], 0.01))

# A wall of 10 m2 with a window of 2 m2 in it, and a stronger one; two machines.
for name, wall, window in (("quiet facade", 55.0, 40.0), ("loud facade", 55.0, 30.0)):
    s.token("IfcCurtainWall", name)
    for part, size, level in (("wall", 8.0, wall), ("window", 2.0, window)):
        s.token("IfcMember", f"{part} of {name}")
        s.states(f"{part} of {name}", area=(AREA, size), level=level)
    s.relate("IfcRelAggregates", name, [f"wall of {name}", f"window of {name}"])

# Screeds: with a strip to the wall, without, and touching it.
for name, x, gap, strip in (("screed with a strip", 0, 0.01, True), ("screed without a strip", 10, 0.004, False), ("screed at the wall", 20, 0.0, False)):
    s.put("IfcWall", f"wall by {name}", s.box((x - 0.2, x), (100, 104), (0, 3)))
    s.put("IfcCovering", name, s.box((x + gap, x + 4), (100, 104), (0, 0.06)))
    if strip:
        s.put("IfcCovering", "edge strip", s.box((x, x + gap), (100, 104), (0, 0.07)))

# Pipes in a heated and in an unheated room.
for name, x, room, thick in (("pipe in the heated room", 0, "heated", 0.02), ("pipe in the cellar", 10, "unheated", 0.02)):
    s.put("IfcSpace", f"space of {name}", s.box((x, x + 5), (120, 124), (0, 2.5)))
    s.states(f"space of {name}", **{"class": room})
    s.put("IfcPipeSegment", name, s.box((x + 1, x + 4), (121, 121.04), (2, 2.04)))
    s.states(name, insulation=(LENGTH, thick), size=(LENGTH, 0.04))

# Blocks under a mast of 3 m: a slim one, and one whose edges lie open.
for name, x, half in (("slim block", 0, 1.6), ("wide block", 100, 4.5)):
    s.put("IfcBuildingElementProxy", name, s.box((x - half, x + half), (150 - half, 150 + half), (0, 6)))
    s.put("IfcColumn", f"mast on {name}", s.box((x - 0.005, x + 0.005), (149.995, 150.005), (6, 9)))

# Rooms behind a wall whose vapour barrier lies inside, and one where it lies outside.
BARRIER, WOOL, BRICK = ("", "Vapour barrier", 0.001), ("", "Mineral wool", 0.2), ("", "Brick", 0.199)
for name, x, order in (("wall with the barrier inside", 0, (BARRIER, WOOL, BRICK)), ("wall with the barrier outside", 20, (BRICK, WOOL, BARRIER))):
    s.put("IfcWall", name, s.box((x, x + 5), (180, 180.4), (0, 3)))
    s.put("IfcSpace", f"room behind {name}", s.box((x, x + 5), (176, 180), (0, 3)))
    s.layered(name, *order)
s.put("IfcWall", "thin wall", s.box((40, 45), (180, 180.1), (0, 3)))
s.layered("thin wall", ("", "Brick", 0.1))

# Rooms with a window to the south, before a high and a low block.
for name, x, high in (("window behind a high block", 0, 20.0), ("window behind a low block", 60, 5.0)):
    s.put("IfcSpace", f"room of {name}", s.box((x, x + 5), (220.3, 225), (0, 3)))
    s.put("IfcWindow", name, s.box((x, x + 5), (220, 220.3), (0, 3)))
    s.put("IfcBuildingElementProxy", f"block before {name}", s.box((x - 10, x + 15), (190, 200), (0, high)))

# Parts in the ground and by the sea.
for name, situation, stated_ in (("footing", "in the ground", "XC2"), ("quay wall", "by the sea", "XC4")):
    s.token("IfcBuildingElementProxy", name)
    s.states(name, situation=situation, **{"class": stated_})

# Slabs with a railing on all four sides, and on two.
for name, x, sides in (("guarded slab", 0, 4), ("half-guarded slab", 20, 2)):
    s.put("IfcSlab", name, s.box((x, x + 6), (250, 256), (2.8, 3.0)))
    frame("IfcRailing", f"rail on {name}", (x, x + 6), (250, 256), (3.0, 4.0), 0.05, "$,.GUARDRAIL.", sides)

# Gable roofs of 12 m by 10 m: with enough vents, and with too few at the ridge.
for name, x, ridge in (("ventilated roof", 0, 0.1), ("stuffy roof", 40, 0.01)):
    profile = [(280.0, 3.0), (284.0, 6.0), (288.0, 3.0), (288.0, 2.8), (284.0, 5.8), (280.0, 2.8)]
    s.put("IfcRoof", name, s.across(profile, (x, x + 12)))
    for place, y, z, size in (("eaves", 280.2, 3.2, 0.2), ("ridge", 283.8, 5.9, ridge)):
        s.put("IfcAirTerminal", f"vent at the {place} of {name}", s.box((x + 5, x + 5.2), (y, y + 0.2), (z, z + 0.2)))
        s.states(f"vent at the {place} of {name}", area=(AREA, size))

# Panels on a roof with a parapet: near it with many fixings, near it with few, and far from it.
s.put("IfcWall", "parapet", s.box((0, 30), (300, 300.3), (0, 0.5)))
for name, x, y, fixings in (("panel at the edge", 0, 300.5, 8.0), ("panel with few fixings", 5, 300.5, 4.0), ("panel in the field", 10, 306.0, 4.0)):
    s.put("IfcCovering", name, s.box((x, x + 2), (y, y + 1), (0, 0.05)))
    s.states(name, fixings=fixings)

# A house of six parts, its south side of glass.
for name, kind, box in (
    ("glass front", "IfcWindow", ((0, 10), (330, 330.3), (0, 3))), ("north wall", "IfcWall", ((0, 10), (337.7, 338), (0, 3))),
    ("west wall", "IfcWall", ((0, 0.3), (330.3, 337.7), (0, 3))), ("east wall", "IfcWall", ((9.7, 10), (330.3, 337.7), (0, 3))),
    ("ground slab", "IfcSlab", ((0, 10), (330, 338), (-0.3, 0))), ("top slab", "IfcSlab", ((0, 10), (330, 338), (3, 3.3))),
):
    s.put(kind, f"house {name}", s.box(*box))
s.put("IfcSpace", "house inside", s.box((0.3, 9.7), (330.3, 337.7), (0, 3)))

DENSITIES = rows({"material": "Vapour*", "density": q(900, "kg/m3")}, {"material": "Mineral*", "density": q(50, "kg/m3")}, {"material": "Brick", "density": q(1800, "kg/m3")})
LAMBDAS = rows({"material": "Vapour*", "lambda": q(0.4, "W/(m·K)")}, {"material": "Mineral*", "lambda": q(0.035, "W/(m·K)")}, {"material": "Brick", "lambda": q(0.8, "W/(m·K)")})
WALLS = ["wall with the barrier *", "thin wall"]
SOUND = {"way": path("axioval:relationship.aggregation"), "parts": names("wall of *", "window of *"), "level": reads("level"), "area": reads("area")}
BEHIND = names("room behind *")

CASES = [
    Case("height-above-surface-limit", ["high curb", "low curb"], {"surfaces": names("flat roof"), "edge": T("top"), "least": q(0.15, "m")}, fails=["low curb"]),
    Case("height-above-surface-limit", ["high curb", "low curb"], {"surfaces": names("flat roof"), "edge": T("top"), "by": MEASURED("extent_x"), "heights": rows({"by": q(0.5, "m"), "height": q(0.05, "m")}, {"height": q(0.15, "m")})}, fails=["low curb"]),
    Case("basin-capacity", ["deep tray", "shallow tray"], {"around": names("rim of *"), "volume": q(3, "m3")}, fails=["shallow tray"]),
    Case("basin-capacity", ["deep tray", "shallow tray"], {"around": names("rim of *"), "tanks": names("tank"), "contents": reads("contents"), "factor": N(1.1)}, fails=["shallow tray"]),
    Case("layer-continuity", ["insulated wall", "interrupted wall"], {"others": names("next to *"), "layer": T(".*wool.*"), "gap": q(0.001, "m")}, fails=["interrupted wall"]),
    Case("drainage-of-surface", ["falling roof", "level roof"], {"outlets": names("gutter of *"), "fall": N(0.02)}, fails=["level roof"]),
    Case("drainage-of-surface", ["falling roof"], {"outlets": names("gutter of *"), "fall": N(0.02), "way": q(8, "m")}, fails=["falling roof"]),
    Case("outlet-capacity-by-catchment", ["gutter of falling roof*"], {"surfaces": names("falling roof*"), "capacity": reads("capacity"), "rain": N(0.03)}, fails=["gutter of falling roof with a small gutter"]),
    Case("closed-loop", ["tape *"], {"parts": names("tape *"), "gap": q(0.02, "m")}, fails=["tape 0 open", "tape 2 open"]),
    Case("composed-sound-level", ["quiet facade", "loud facade"], SOUND | {"reduction": N(42.0)}, fails=["loud facade"]),
    Case("composed-sound-level", ["quiet facade", "loud facade"], SOUND | {"most": N(55.1)}, fails=["quiet facade"]),
    Case("decoupling-gap", ["screed *"], {"neighbours": names("wall by *"), "gap": q(0.02, "m"), "strips": names("edge strip")}, fails=["screed without a strip", "screed at the wall"]),
    Case("insulation-by-place", ["pipe in *"], {"way": path("axioval:derived.contained-in-space"), "insulation": reads("insulation"), "size": reads("size"), "class": reads("class"), "thicknesses": rows({"class": "heated", "thickness": q(0.01, "m")}, {"class": "unheated", "size": q(0.022, "m"), "thickness": q(0.02, "m")}, {"class": "unheated", "thickness": q(0.03, "m")})}, fails=["pipe in the cellar"]),
    Case("lightning-protection", ["slim block", "wide block"], {"terminals": names("mast on *"), "radius": q(20, "m"), "ground": q(0, "m")}, fails=["wide block"]),
    Case("mass-per-area", WALLS, {"materials": DENSITIES, "least": q(300, "kg/m2")}, fails=["thin wall"]),
    Case("shading-angle", ["window behind *"], {"obstacles": names("block before *"), "sector": q(60, "deg"), "most": q(30, "deg")}, fails=["window behind a high block"]),
    Case("thermal-transmittance", WALLS, {"materials": LAMBDAS, "surfaces": q(0.17, "m2·K/W"), "limit": q(0.24, "W/(m2·K)")}, fails=["thin wall"]),
    Case("compactness-limit", ["house inside"], {"envelope": names("house * wall", "house * slab", "house glass front"), "compactness": N(1.2)}),
    Case("compactness-limit", ["house inside"], {"envelope": names("house * wall", "house * slab", "house glass front"), "windows": names("house glass front"), "toward": T("south"), "share": N(0.6)}, fails=["house inside"]),
    Case("exposure-class-by-situation", ["footing", "quay wall"], {"situation": reads("situation"), "class": reads("class"), "classes": rows({"situation": "in the ground", "class": "XC2"}, {"situation": "by the sea", "class": "XS*"})}, fails=["quay wall"]),
    Case("layer-order", ["wall with the barrier *"], {"rooms": BEHIND, "layers": rows({"layer": "Vapour*", "side": "inner"}, {"layer": "Mineral*", "side": "outer"})}, fails=["wall with the barrier outside"]),
    Case("line-device-along-edge", ["guarded slab", "half-guarded slab"], {"devices": names("rail on *"), "reach": q(0.1, "m"), "gap": q(0.1, "m"), "share": N(0.95)}, fails=["half-guarded slab"]),
    Case("ponding-depth", ["deep tray", "shallow tray"], {"around": names("rim of *"), "depth": q(0.15, "m")}, fails=["deep tray"]),
    Case("roof-ventilation", ["ventilated roof", "stuffy roof"], {"vents": names("vent at *"), "area": reads("area"), "reach": q(0.6, "m"), "eaves": N(0.001), "ridge": N(0.0005)}, fails=["stuffy roof"]),
    Case("zone-by-edge-distance", ["panel *"], {"edges": names("parapet"), "value": reads("fixings"), "values": rows({"distance": q(2, "m"), "value": 6.0}, {"value": 3.0})}, fails=["panel with few fixings"]),
]
