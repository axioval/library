"""Composites for structure, repetition and tolerances (axioval/library#16)."""

from kit import (
    Case,
    Composite,
    P,
    Scene,
    along,
    angle,
    before,
    between_axes,
    call,
    chosen,
    coalesce,
    defined,
    f,
    factor,
    flag,
    implies,
    length,
    lookup,
    m,
    member,
    names,
    objects,
    over,
    own,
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
    words,
)

TOLERANCE = length("Tolerance", "Toleranz", "How far off it may lie.", "Wie weit es abweichen darf.")
SUPPORTS = objects("Supports", "Auflager", "What it rests on.", "Worauf es liegt.")


def word(text: str) -> dict:
    return {"type": "string", "value": text}


def way(en: str, de: str):
    return steps(f"Path to the {en}", f"Weg zu {de}", "The relationship steps from the checked object to them.", "Die Beziehungsschritte vom geprüften Objekt dorthin.")


SPACING = "line_spacing;members=@members;member_path=@way;along=@along;together=@together;gap=@measure"
#: The centre of the stiff parts of a plan, each by its area.
STIFF_AREA = over("sum", along("@way"), m("area"), where=chosen("stiff"))


def centre(axis: str):
    return over("sum", along("@way"), m(f"centroid;axis={axis}") * m("area"), where=chosen("stiff")) / STIFF_AREA


def offset(axis: str):
    return m(f"centroid;axis={axis};of=@of", of_subject=True) - m(f"centroid;axis={axis}")


SCAN = "direction=@direction;side=@side;reach=@reach;spacing=@spacing;coverage=@coverage"
#: How far the longer side turns from the direction asked for, and from the nearer axis of the plan.
TURNED = between_axes(m("bearing;axis=long"), P("direction"))
OFF_AXES = call("min", between_axes(m("bearing;axis=long"), unit(0, "deg")), between_axes(m("bearing;axis=long"), unit(90, "deg")))
STEEP = call("abs", f("slope"))
MASS = m("volume") * P("density")

COMPOSITES = [
    Composite(
        "spacing-along-line",
        ("Spacing along a line", "Abstand entlang einer Linie"),
        (
            "Members repeat along their host, its longer side, its outline or its axis, at a spacing between bounds, and the first and last lie near its ends.",
            "Teile wiederholen sich entlang ihres Bauteils, seiner längeren Seite, seines Umrisses oder seiner Achse in einem Abstand zwischen Grenzen, und das erste und das letzte liegen nah an seinen Enden.",
        ),
        {
            "way": way("members", "den Teilen"),
            "members": objects("Members", "Teile", "The bars, posts, studs or joints.", "Die Stäbe, Pfosten, Ständer oder Fugen."),
            "along": words("Along", "Entlang", "`long`, `outline`, `axis`, or an axis of its own: `own_x`, `own_y`, `own_z`.", "`long` (längere Seite), `outline` (Umriss), `axis` (Achse) oder eine eigene Achse: `own_x`, `own_y`, `own_z`.", default=word("long")),
            "measure": words("Measured", "Gemessen", "`centre` from centre to centre, `clear` between faces.", "`centre` von Mitte zu Mitte, `clear` zwischen den Flächen.", default=word("centre")),
            "together": length("One row", "Eine Reihe", "Members no farther apart along the line are one row.", "Teile, die entlang der Linie nicht weiter auseinanderliegen, sind eine Reihe.", optional=True),
            "least": length("At least", "Mindestens", "The least spacing.", "Der kleinste Abstand.", optional=True),
            "most": length("At most", "Höchstens", "The greatest spacing.", "Der größte Abstand.", optional=True),
            "end": length("At the ends", "An den Enden", "The greatest distance of the first and last from an end.", "Der größte Abstand des ersten und letzten von einem Ende.", optional=True),
            "zone": length("Closer near the ends", "Enger nah an den Enden", "How far from the beginning and the end members stand closer, as stirrups by a support.", "Wie weit von Anfang und Ende Teile enger stehen, wie Bügel am Auflager.", optional=True),
            "closer": length("Closer spacing", "Engerer Abstand", "The greatest spacing there.", "Der größte Abstand dort.", optional=True),
        },
        over(
            "all",
            SPACING,
            coalesce(f("gap") >= P("least"), True) & coalesce(f("gap") <= P("most"), True) & coalesce(f("start_gap") <= P("end"), True) & coalesce(f("end_gap") <= P("end"), True)
            & coalesce(~((f("station") <= P("zone")) | (f("station") - f("gap") >= m("rectangle_side;side=length") - P("zone"))) | (f("gap") <= P("closer")), True),
        ),
    ),
    Composite(
        "grid-and-module",
        ("Grid and module", "Raster und Modul"),
        (
            "A member stands on an axis or a crossing of the grid, its size is a multiple of a module, and it stands over another of its kind.",
            "Ein Bauteil steht auf einer Achse oder einem Kreuzungspunkt des Rasters, seine Größe ist ein Vielfaches eines Moduls, und es steht über einem anderen seiner Art.",
        ),
        {
            "to": words("On", "Auf", "`axis` or `crossing`.", "`axis` (Achse) oder `crossing` (Kreuzungspunkt).", default=word("axis")),
            "tolerance": TOLERANCE,
            "turn": angle("Greatest turn", "Größte Verdrehung", "How far its longer side may turn from an axis it stands on.", "Wie weit seine längere Seite von einer Achse abweichen darf, auf der es steht.", optional=True),
            "size": prop("Size", "Größe", "The size that follows the module.", "Die Größe, die dem Modul folgt.", optional=True),
            "module": length("Module", "Modul", "The size is a multiple of it.", "Die Größe ist ein Vielfaches davon.", optional=True),
            "below": objects("Below", "Darunter", "The members it stands over.", "Die Bauteile, über denen es steht.", optional=True),
            "share": factor("Share over them", "Anteil darüber", "The least share of its plan over one of them.", "Der kleinste Anteil seines Grundrisses über einem davon.", default={"type": "number", "value": 0.95}),
        },
        (m("grid_distance;to=@to") <= P("tolerance")).called("on the grid")
        & implies(defined(P("turn")), over("any", "grid_axes", (f("offset") <= P("tolerance")) & (f("offset") >= P("tolerance") * -1.0) & (f("angle") <= P("turn")))).called("along an axis")
        & coalesce(call("abs", stated("size") - call("round", stated("size"), step=P("module").node)) <= P("tolerance"), True).called("a multiple of the module")
        & coalesce(m("plan_overlap;with=@below") >= m("area") * P("share"), True).called("over one below"),
    ),
    Composite(
        "share-of-host-size",
        ("Share of the size of its host", "Anteil an der Größe des Bauteils"),
        (
            "A notch, a pipe or a device takes at most a share of the size of what it lies in.",
            "Eine Kerbe, ein Rohr oder ein Gerät nimmt höchstens einen Anteil der Größe dessen ein, worin es liegt.",
        ),
        {
            "way": way("hosts", "den Bauteilen, in denen es liegt"),
            "hosts": objects("Hosts", "Bauteile", "What it lies in.", "Worin es liegt."),
            "size": prop("Size", "Größe", "Its size, measured or stated.", "Seine Größe, gemessen oder angegeben."),
            "host_size": prop("Size of the host", "Größe des Bauteils", "The size of the host that counts, such as its thickness.", "Die Größe des Bauteils, die zählt, etwa seine Dicke."),
            "share": factor("Greatest share", "Größter Anteil", "Such as 0.25 for a quarter.", "Etwa 0,25 für ein Viertel."),
        },
        over("none", along("@way"), own("size") > stated("host_size") * P("share"), where=chosen("hosts")),
    ),
    Composite(
        "slope-by-class",
        ("Slope by table", "Böschung nach Tabelle"),
        (
            "The faces of a slope, a dam or a ditch are no steeper than a table allows for its class, such as the soil, up to each height.",
            "Die Flächen einer Böschung, eines Damms oder eines Grabens sind nicht steiler, als eine Tabelle für ihre Klasse, etwa den Boden, bis zu jeder Höhe erlaubt.",
        ),
        {
            "class": prop("Class", "Klasse", "The class the object states.", "Die Klasse, die das Objekt angibt.", optional=True),
            "slopes": table("Slopes", "Neigungen", "The steepest angle for each class up to each height; a row without a height holds beyond the last.", "Der steilste Winkel für jede Klasse bis zu jeder Höhe; eine Zeile ohne Höhe gilt darüber hinaus.", ("class", "textPattern", False, "Class", "Klasse"), ("height", "quantity", False, "Height up to", "Höhe bis"), ("slope", "quantity", True, "Steepest angle", "Steilster Winkel")),
        },
        over("max", "face_pieces;face=top", f("slope")).called("steepest") <= lookup("slopes", "slope", {"height": "upTo"}, height=m("extent_z"), **{"class": coalesce(stated("class"), "")}).called("allowed"),
    ),
    Composite(
        "built-tolerance",
        ("Tolerance of what was built", "Toleranz des Gebauten"),
        (
            "By a scan the sides of a part lie near where they were planned, are flat under a straight edge and stand plumb.",
            "Nach einem Scan liegen die Seiten eines Bauteils nah an ihrer geplanten Lage, sind unter einer Richtlatte eben und stehen im Lot.",
        ),
        {
            "direction": words("Direction", "Richtung", "The axis whose sides are compared: `across` or `along` the plan, `own_x`, `own_y`, `own_z`, `x`, `y` or `z`.", "Die Achse, deren Seiten verglichen werden: `across` (quer) oder `along` (längs), `own_x`, `own_y`, `own_z`, `x`, `y` oder `z`."),
            "side": words("Side", "Seite", "`front`, `back`, `both`, or `seen` for those the scan has.", "`front`, `back`, `both` oder `seen` für die gescannten.", default=word("seen")),
            "reach": length("Reach", "Reichweite", "How far from the side a point still belongs to it.", "Wie weit vor der Seite ein Punkt noch zu ihr gehört.", default=unit(0.05, "m")),
            "spacing": length("Spacing of the points", "Punktabstand", "How near a point has to be for a place to count as scanned.", "Wie nah ein Punkt sein muss, damit eine Stelle als gescannt gilt."),
            "coverage": factor("Scanned share", "Gescannter Anteil", "How much of the side has to be scanned.", "Wie viel der Seite gescannt sein muss.", default={"type": "number", "value": 1.0}),
            "off": length("Greatest deviation", "Größte Abweichung", "From where it was planned.", "Von der geplanten Lage.", optional=True),
            "edge": length("Straight edge", "Richtlatte", "The length of the edge laid on it.", "Die Länge der aufgelegten Latte.", optional=True),
            "flatness": length("Greatest gap", "Größtes Stichmaß", "Under the straight edge.", "Unter der Richtlatte.", optional=True),
            "lean": length("Greatest lean", "Größte Schiefstellung", "Over its height.", "Über seine Höhe.", optional=True),
        },
        implies(defined(P("off")), m(f"scan_deviation;{SCAN}") <= P("off")).called("in place")
        & implies(defined(P("flatness")), m(f"scan_flatness;{SCAN};edge=@edge") <= P("flatness")).called("flat")
        & implies(defined(P("lean")), m(f"scan_lean;{SCAN}") <= P("lean")).called("plumb"),
    ),
    Composite(
        "slenderness-limit",
        ("Slenderness", "Schlankheit"),
        (
            "The height or span of a member over its thickness or depth stays within a limit, or within that of its class.",
            "Die Höhe oder Stützweite eines Bauteils im Verhältnis zu seiner Dicke oder Höhe bleibt in einer Grenze oder in der seiner Klasse.",
        ),
        {
            "size": prop("Height or span", "Höhe oder Stützweite", "Measured or stated.", "Gemessen oder angegeben."),
            "thickness": prop("Thickness or depth", "Dicke oder Bauhöhe", "Measured or stated.", "Gemessen oder angegeben."),
            "limit": factor("Greatest ratio", "Größtes Verhältnis", "Where no table applies.", "Wo keine Tabelle gilt.", optional=True),
            "class": prop("Class", "Klasse", "The class the table goes by.", "Die Klasse, nach der sich die Tabelle richtet.", optional=True),
            "limits": table("Limits", "Grenzen", "The greatest ratio of each class.", "Das größte Verhältnis jeder Klasse.", ("class", "textPattern", True, "Class", "Klasse"), ("limit", "number", True, "Greatest ratio", "Größtes Verhältnis"), optional=True),
        },
        (stated("size") / stated("thickness")).called("ratio") <= coalesce(lookup("limits", "limit", **{"class": stated("class")}), P("limit")).called("limit"),
    ),
    Composite(
        "bearing-length",
        ("Bearing length", "Auflagerlänge"),
        (
            "A beam, a lintel or a slab rests on each of enough supports over a length.",
            "Ein Träger, ein Sturz oder eine Decke liegt auf jedem von genug Auflagern über eine Länge auf.",
        ),
        {
            "supports": SUPPORTS,
            "joint": length("Joint", "Fuge", "The thickest layer of mortar or bearing between.", "Die dickste Mörtelschicht oder das dickste Lager dazwischen.", default=unit(0.02, "m")),
            "length": length("Least length", "Kleinste Länge", "Along the beam, on each support.", "Entlang des Trägers, auf jedem Auflager."),
            "share": factor("Share of the support", "Anteil des Auflagers", "The least length as a share of the thickness of each support as well.", "Die kleinste Länge auch als Anteil der Dicke jedes Auflagers.", default={"type": "number", "value": 0.0}),
            "width": prop("Width of the beam", "Breite des Trägers", "Measured or stated; its bearing area over it is the length.", "Gemessen oder angegeben; die Auflagerfläche geteilt durch sie ist die Länge."),
            "number": factor("Supports", "Auflager", "How many it needs.", "Wie viele es braucht.", default={"type": "number", "value": 2.0}),
        },
        over("sum", "facing_gaps;to=@supports;reach=@joint", when(f("area") >= call("max", P("length"), over("max", member("other"), m("thickness;direction=across")) * P("share")) * stated("width"), 1.0, 0.0)).called("supports long enough") >= P("number"),
    ),
    Composite(
        "foundation-depth-offset",
        ("Foundations of different depth", "Gründungen verschiedener Tiefe"),
        (
            "Of two foundations or pits side by side the deeper keeps a distance that grows with the difference in depth.",
            "Von zwei Gründungen oder Gruben nebeneinander hält die tiefere einen Abstand, der mit dem Höhenunterschied wächst.",
        ),
        {
            "others": objects("Others", "Andere", "The foundations and pits beside it.", "Die Gründungen und Gruben daneben."),
            "factor": factor("Distance by depth", "Abstand je Tiefe", "How far apart for each metre of difference, such as 1.73 for 30 degrees.", "Wie weit auseinander je Meter Unterschied, etwa 1,73 für 30 Grad."),
        },
        over("none", picked("others"), m("distance;to=@anchor;projection=horizontal") < call("abs", m("bottom") - m("bottom", of_subject=True)) * P("factor")),
    ),
    Composite(
        "lap-offset",
        ("Laps of bars", "Stöße von Stäben"),
        (
            "Bars side by side lap over a length a table asks for by their size, and the laps along one bar lie apart.",
            "Nebeneinanderliegende Stäbe übergreifen sich über eine Länge, die eine Tabelle nach ihrer Größe verlangt, und die Stöße entlang eines Stabs liegen auseinander.",
        ),
        {
            "bars": objects("Bars", "Stäbe", "The bars it may lap with.", "Die Stäbe, mit denen er stoßen kann."),
            "reach": length("Reach", "Reichweite", "How far apart two axes still lap.", "Wie weit zwei Achsen auseinander noch einen Stoß bilden."),
            "size": prop("Diameter", "Durchmesser", "Measured or stated.", "Gemessen oder angegeben."),
            "laps": table("Lap lengths", "Übergreifungslängen", "The least lap up to each diameter; a row without a diameter holds beyond the last.", "Die kleinste Übergreifung bis zu jedem Durchmesser; eine Zeile ohne Durchmesser gilt darüber hinaus.", ("size", "quantity", False, "Diameter up to", "Durchmesser bis"), ("lap", "quantity", True, "Least lap", "Kleinste Übergreifung")),
            "stagger": length("Apart", "Versatz", "How far the beginnings of two laps along one bar lie apart.", "Wie weit die Anfänge zweier Stöße entlang eines Stabs auseinanderliegen.", optional=True),
        },
        over("none", "parallel_runs;with=@bars;distance=@reach", (f("overlap") > unit(0, "m")) & (f("overlap") < lookup("laps", "lap", {"size": "upTo"}, size=stated("size")))).called("long enough")
        & implies(defined(P("stagger")), coalesce(pairs("min", "parallel_runs;with=@bars;distance=@reach", f("from"), f("from") - before(f("from"))) >= P("stagger"), True)).called("staggered"),
    ),
    Composite(
        "plan-eccentricity",
        ("Eccentricity on a support", "Ausmitte auf dem Auflager"),
        (
            "The centre of a part, of its plan or its body, lies near the centre of what it stands on.",
            "Der Schwerpunkt eines Bauteils, seines Grundrisses oder seines Körpers, liegt nah an dem dessen, worauf es steht.",
        ),
        {
            "supports": SUPPORTS,
            "of": words("Centre of", "Schwerpunkt", "`footprint` or `body`.", "`footprint` (Grundriss) oder `body` (Körper).", default=word("footprint")),
            "share": factor("Greatest share", "Größter Anteil", "Of the shorter side of the support.", "Der kürzeren Seite des Auflagers."),
        },
        over(
            "any",
            picked("supports"),
            (m("distance;to=@anchor;projection=horizontal") <= unit(0, "m"))
            & (call("sqrt", offset("x") * offset("x") + offset("y") * offset("y")) <= m("rectangle_side;side=width") * P("share")),
        ),
    ),
    Composite(
        "plan-regularity",
        ("Regular plan", "Regelmäßiger Grundriss"),
        (
            "The plan of a storey fills most of its convex outline, and the centre of its stiff parts lies near its own.",
            "Der Grundriss eines Geschosses füllt den größten Teil seines konvexen Umrisses, und der Schwerpunkt seiner aussteifenden Teile liegt nah an seinem eigenen.",
        ),
        {
            "share": factor("Least share", "Kleinster Anteil", "Of the convex outline.", "Des konvexen Umrisses."),
            "way": way("stiff parts", "den aussteifenden Teilen"),
            "stiff": objects("Stiff parts", "Aussteifende Teile", "The walls and cores.", "Die Wände und Kerne."),
            "eccentricity": factor("Greatest eccentricity", "Größte Ausmitte", "As a share of the side of the plan along the model's x and y axes.", "Als Anteil der Seite des Grundrisses entlang der x- und y-Achse des Modells."),
        },
        over("all", "joined_outline", f("outer_area") >= f("convex_area") * P("share")).called("compact")
        & (call("abs", centre("x") - m("centroid;axis=x")) <= m("extent_x") * P("eccentricity")).called("centred along x")
        & (call("abs", centre("y") - m("centroid;axis=y")) <= m("extent_y") * P("eccentricity")).called("centred along y"),
    ),
    Composite(
        "direction-of-object",
        ("Direction of an object", "Richtung eines Objekts"),
        (
            "The longer side of an object runs in a stated direction, or square to it, or its run is level or upright; and it is not turned by a tiny angle from the axes of the plan.",
            "Die längere Seite eines Objekts verläuft in einer angegebenen Richtung oder quer dazu, oder sein Verlauf ist waagerecht oder senkrecht; und es ist nicht um einen winzigen Winkel gegen die Achsen des Plans verdreht.",
        ),
        {
            "direction": angle("Direction", "Richtung", "Clockwise from the y axis of the plan.", "Im Uhrzeigersinn von der y-Achse des Plans.", optional=True),
            "square": flag("Square to it as well", "Auch quer dazu", "Whether it may also run at a right angle to the direction.", "Ob es auch im rechten Winkel zur Richtung verlaufen darf.", default={"type": "boolean", "value": False}),
            "tolerance": angle("Tolerance", "Toleranz", "How far it may turn from it.", "Wie weit es davon abweichen darf.", default=unit(1, "deg")),
            "upright": flag("Level or upright", "Waagerecht oder senkrecht", "Whether what is swept along a line must be level or upright at both ends, as a cable in a wall.", "Ob Gezogenes an beiden Enden waagerecht oder senkrecht sein muss, wie ein Kabel in der Wand.", default={"type": "boolean", "value": False}),
            "least_turn": angle("Least turn", "Kleinste Verdrehung", "What turns less from the axes of the plan, and does turn, is a mistake.", "Was weniger gegen die Achsen des Plans verdreht ist, aber verdreht ist, ist ein Fehler.", optional=True),
        },
        implies(defined(P("direction")), (TURNED <= P("tolerance")) | (P("square") & (TURNED >= unit(90, "deg") - P("tolerance")))).called("in the direction asked for")
        & (~P("upright") | over("none", "member_ends;with=@anchor;along=axis", (STEEP > P("tolerance")) & (STEEP < unit(90, "deg") - P("tolerance")))).called("level or upright")
        & implies(defined(P("least_turn")), (OFF_AXES <= unit(0.0001, "deg")) | (OFF_AXES >= P("least_turn"))).called("not turned by a tiny angle"),
    ),
    Composite(
        "size-and-mass-limit",
        ("Size and mass of a part", "Größe und Masse eines Teils"),
        (
            "A part stays below a length, a width, a height and a mass, so that it can be made, carried or lifted.",
            "Ein Teil bleibt unter einer Länge, einer Breite, einer Höhe und einer Masse, damit es hergestellt, getragen oder gehoben werden kann.",
        ),
        {
            "length": length("Greatest length", "Größte Länge", "Its longer side in plan.", "Die längere Seite im Grundriss.", optional=True),
            "width": length("Greatest width", "Größte Breite", "Its shorter side in plan.", "Die kürzere Seite im Grundriss.", optional=True),
            "height": length("Greatest height", "Größte Höhe", "From bottom to top.", "Von unten bis oben.", optional=True),
            "density": quantity("Density", "Dichte", "Of its material.", "Seines Materials.", optional=True),
            "mass": quantity("Greatest mass", "Größte Masse", "Its volume times the density.", "Sein Volumen mal der Dichte.", optional=True),
        },
        implies(defined(P("length")), m("rectangle_side;side=length") <= P("length")).called("short enough")
        & implies(defined(P("width")), m("rectangle_side;side=width") <= P("width")).called("narrow enough")
        & implies(defined(P("height")), m("extent_z") <= P("height")).called("low enough")
        & implies(defined(P("mass")), MASS.called("mass") <= P("mass")).called("light enough"),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("structure")
PROPERTIES = {"class": ("string", None), "size": ("quantity", "length")}
s = SCENE
T = word
N = lambda of: {"type": "number", "value": of}  # noqa: E731
MEASURED = lambda name: {"type": "propertyReference", "propertySet": "axioval:measured", "property": name}  # noqa: E731
LENGTH = "IFCLENGTHMEASURE"

# Rails with posts every metre, and with a gap of two.
for name, x, places in (("evenly posted rail", 0, (0.1, 1.1, 2.1, 3.1, 3.9)), ("rail with a gap", 10, (0.1, 1.1, 3.1, 3.9))):
    s.put("IfcRailing", name, s.box((x, x + 4), (0, 0.05), (0.9, 1)), "$,.GUARDRAIL.")
    posts = [f"post {index} of {name}" for index in range(len(places))]
    for post, place in zip(posts, places, strict=True):
        s.put("IfcMember", post, s.box((x + place - 0.02, x + place + 0.02), (0, 0.05), (0, 0.9)))
    s.relate("IfcRelAggregates", name, posts)


def axis(tag: str, ends: tuple[tuple[float, float], tuple[float, float]]) -> int:
    points = [s.add(f"IFCCARTESIANPOINT(({float(x)!r},{float(y)!r}))") for x, y in ends]
    line = s.add(f"IFCPOLYLINE((#{points[0]},#{points[1]}))")
    return s.add(f"IFCGRIDAXIS('{tag}',#{line},.T.)")


across = [axis(tag, ((-5, y), (60, y))) for tag, y in (("A", 20), ("B", 26))]
upright = [axis(tag, ((x, 15), (x, 40))) for tag, x in (("1", 0), ("2", 6), ("3", 12), ("4", 18))]
listed = [",".join(f"#{one}" for one in some) for some in (across, upright)]
s.root("IfcGrid", "grid", "$", "#13", "$", f"({listed[0]})", f"({listed[1]})", "$", "$")
# Columns on the grid, off it, of an odd size, and over nothing.
for name, x, side, under in (("column on the grid", 0, 0.4, True), ("column off the grid", 6.3, 0.4, True), ("column of an odd size", 12, 0.43, True), ("column over nothing", 18, 0.4, False)):
    s.put("IfcColumn", name, s.box((x - side / 2, x + side / 2), (20 - side / 2, 20 + side / 2), (3, 6)))
    if under:
        s.put("IfcColumn", f"base of {name}", s.box((x - side / 2, x + side / 2), (20 - side / 2, 20 + side / 2), (0, 2.8)))

# Pipes in walls of 0.24 m: a thin one and a thick one.
for name, x, size in (("thin pipe", 0, 0.04), ("thick pipe", 5, 0.1)):
    s.put("IfcWall", f"wall about {name}", s.box((x, x + 3), (50, 50.24), (0, 3)))
    s.put("IfcPipeSegment", name, s.box((x + 1, x + 1 + size), (50.05, 50.05 + size), (0, 3)))
    s.states(name, size=(LENGTH, size))
    s.add(f"IFCRELCONNECTSELEMENTS('{s.guid('holds ' + name)}',$,$,$,$,#{s.ids[name]},#{s.ids['wall about ' + name]})")

# Slopes of sand: gentle, and steep.
for name, x, rise in (("gentle slope", 0, 2.0), ("steep slope", 20, 6.0)):
    s.put("IfcEarthworksFill", name, s.mesh(
        [(x, 60, 0), (x + 4, 60, 0), (x + 4, 65, 0), (x, 65, 0), (x + 4, 60, rise), (x + 4, 65, rise)],
        [(0, 3, 2, 1), (1, 2, 5, 4), (0, 4, 5, 3), (0, 1, 4), (3, 5, 2)],
    ))
    s.states(name, **{"class": "sand"})

# Bits of wall as built: in place, and 40 mm off.
scanned = []
for name, x, off in (("wall in place", 0, 0.002), ("wall out of place", 10, 0.04)):
    s.put("IfcWall", name, s.box((x, x + 0.5), (80, 80.2), (0, 0.5)))
    scanned += [(x + 0.01 * i, 80 - off, 0.01 * k) for i in range(51) for k in range(51)]
s.scan(scanned, 0.001)

# Walls 3 m high, 0.24 m and 0.1 m thick.
for name, x, thick in (("stout wall", 0, 0.24), ("slender wall", 5, 0.1)):
    s.put("IfcWall", name, s.box((x, x + 3), (90, 90 + thick), (0, 3)))
    s.states(name, **{"class": "masonry"})

# Lintels that rest 0.2 m and 0.05 m on the wall at their second end.
for name, x, rests in (("lintel resting well", 0, 0.2), ("lintel barely resting", 10, 0.05)):
    s.put("IfcWall", f"left of {name}", s.box((x - 1, x), (100, 100.24), (0, 2)))
    s.put("IfcWall", f"right of {name}", s.box((x + 1.5, x + 2.5), (100, 100.24), (0, 2)))
    s.put("IfcBeam", name, s.box((x - 0.2, x + 1.5 + rests), (100, 100.24), (2, 2.2)))

# Footings beside a pit 3 m deep.
s.put("IfcFooting", "pit", s.box((0, 4), (110, 114), (-3, -2.5)))
for name, x in (("footing far from the pit", 9), ("footing near the pit", 5)):
    s.put("IfcFooting", name, s.box((x, x + 1), (110 if x < 9 else 112, 111 if x < 9 else 113), (-1, 0)))

# Bars that lap by 0.8 m and by 0.3 m.
for name, y, laps in (("well lapped bar", 120, 0.8), ("badly lapped bar", 125, 0.3)):
    s.put("IfcReinforcingBar", name, s.swept([(0, y, 0), (4, y, 0)], 0.008))
    s.put("IfcReinforcingBar", f"next to {name}", s.swept([(4 - laps, y + 0.016, 0), (8 - laps, y + 0.016, 0)], 0.008))
    s.states(name, size=(LENGTH, 0.016))
s.put("IfcReinforcingBar", "before well lapped bar", s.swept([(-3.2, 120.016, 0), (0.8, 120.016, 0)], 0.008))

# Columns in the middle of their pads, and at the edge.
for name, x, off in (("centred column", 0, 0.0), ("eccentric column", 5, 0.5)):
    s.put("IfcFooting", f"pad of {name}", s.box((x - 1, x + 1), (139, 141), (-0.5, 0)))
    s.put("IfcColumn", name, s.box((x + off - 0.2, x + off + 0.2), (139.8, 140.2), (0, 3)))

# Storeys: square with a core in the middle, an L, and a square with its core at the side.
for name, x, ring, core in (
    ("regular storey", 0, [(0, 0), (12, 0), (12, 12), (0, 12)], (5, 5)),
    ("angled storey", 20, [(0, 0), (12, 0), (12, 3), (3, 3), (3, 12), (0, 12)], (3.2, 3.2)),
    ("lopsided storey", 40, [(0, 0), (12, 0), (12, 12), (0, 12)], (10, 5)),
):
    s.put("IfcSlab", name, s.prism([(float(x + a), float(160 + b)) for a, b in ring], 0, 0.2))
    s.put("IfcWall", f"core of {name}", s.box((x + core[0], x + core[0] + 2), (160 + core[1], 160 + core[1] + 2), (0.2, 3)))
    s.relate("IfcRelAggregates", name, [f"core of {name}"])

# Panels of 3 m by 2 m, and one too long and too heavy.
for name, x, long in (("handy panel", 0, 3.0), ("bulky panel", 10, 9.0)):
    s.put("IfcPlate", name, s.box((x, x + long), (180, 180.2), (0, 2)))

# Walls along the axes, and one turned by a tenth of a degree; walls on axis B, and square to it.
for name, x, degrees in (("wall to the north", 60, 90.0), ("wall to the east", 70, 0.0), ("wall slightly turned", 80, 0.1)):
    s.put("IfcWall", name, s.box((-2, 2), (-0.1, 0.1), (0, 3)), place=s.placed(x, 200, 0, degrees))
s.put("IfcWall", "wall along the axis", s.box((1, 5), (25.9, 26.1), (0, 3)))
s.put("IfcWall", "wall across the axis", s.box((2.9, 3.1), (24, 28), (4, 7)))
# Cables in a wall: upright, and slanting.
for name, x, lean in (("upright cable", 60, 0.0), ("slanting cable", 65, 1.0)):
    s.put("IfcCableSegment", name, s.swept([(x, 210, 0), (x + lean, 210, 2)], 0.01))
# A beam with stirrups 0.3 m apart, closer by its supports; and one without.
for name, x, places in (
    ("beam with closer stirrups", 90, (0.1, 0.2, 0.3, 0.4, 0.5, 0.8, 1.1, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9)),
    ("beam with even stirrups", 95, (0.1, 0.4, 0.7, 1.0, 1.3, 1.6, 1.9)),
):
    s.put("IfcBeam", name, s.box((x, x + 2), (0, 0.24), (3, 3.4)))
    stirrups = [f"stirrup {index} of {name}" for index in range(len(places))]
    for stirrup, place in zip(stirrups, places, strict=True):
        s.put("IfcReinforcingBar", stirrup, s.box((x + place - 0.004, x + place + 0.004), (0.02, 0.22), (3.02, 3.38)))
    s.relate("IfcRelAggregates", name, stirrups)

POSTS = {"way": path("axioval:relationship.aggregation"), "members": names("post *")}
CASES = [
    Case("spacing-along-line", ["evenly posted rail", "rail with a gap"], POSTS | {"most": q(1.2, "m"), "end": q(0.15, "m")}, fails=["rail with a gap"]),
    Case("spacing-along-line", ["beam with *"], {"way": path("axioval:relationship.aggregation"), "members": names("stirrup *"), "most": q(0.31, "m"), "zone": q(0.5, "m"), "closer": q(0.11, "m")}, fails=["beam with even stirrups"]),
    Case("grid-and-module", ["wall along the axis", "wall across the axis"], {"tolerance": q(0.01, "m"), "turn": q(1, "deg")}, fails=["wall across the axis"]),
    Case("direction-of-object", ["wall to the north", "wall to the east"], {"direction": q(0, "deg")}, fails=["wall to the east"]),
    Case("direction-of-object", ["wall to the *", "wall slightly turned"], {"least_turn": q(1, "deg")}, fails=["wall slightly turned"]),
    Case("direction-of-object", ["upright cable", "slanting cable"], {"upright": {"type": "boolean", "value": True}}, fails=["slanting cable"]),
    Case(
        "grid-and-module",
        ["column *"],
        {"to": T("crossing"), "tolerance": q(0.01, "m"), "size": MEASURED("extent_x"), "module": q(0.1, "m"), "below": names("base of *")},
        fails=["column off the grid", "column of an odd size", "column over nothing"],
    ),
    Case("share-of-host-size", ["thin pipe", "thick pipe"], {"way": path("axioval:relationship.connection"), "hosts": names("wall about *"), "size": reads("size"), "host_size": MEASURED("thickness;direction=across"), "share": N(0.25)}, fails=["thick pipe"]),
    Case("slope-by-class", ["gentle slope", "steep slope"], {"class": reads("class"), "slopes": rows({"class": "sand", "height": q(3, "m"), "slope": q(45, "deg")}, {"class": "sand", "slope": q(35, "deg")})}, fails=["steep slope"]),
    Case("built-tolerance", ["wall in place", "wall out of place"], {"direction": T("across"), "spacing": q(0.02, "m"), "off": q(0.025, "m")}, fails=["wall out of place"]),
    Case("slenderness-limit", ["stout wall", "slender wall"], {"size": MEASURED("extent_z"), "thickness": MEASURED("thickness;direction=across"), "class": reads("class"), "limits": rows({"class": "masonry", "limit": 25.0})}, fails=["slender wall"]),
    Case("slenderness-limit", ["stout wall", "slender wall"], {"size": MEASURED("extent_z"), "thickness": MEASURED("thickness;direction=across"), "limit": N(10.0)}, fails=["stout wall", "slender wall"]),
    Case("bearing-length", ["lintel *"], {"supports": names("left of *", "right of *"), "length": q(0.115, "m"), "width": MEASURED("rectangle_side;side=width")}, fails=["lintel barely resting"]),
    Case("bearing-length", ["lintel *"], {"supports": names("left of *", "right of *"), "length": q(0.02, "m"), "share": N(0.5), "width": MEASURED("rectangle_side;side=width")}, fails=["lintel barely resting"]),
    Case("foundation-depth-offset", ["footing *"], {"others": names("pit"), "factor": N(1.73)}, fails=["footing near the pit"]),
    Case("lap-offset", ["well lapped bar", "badly lapped bar"], {"bars": names("next to *", "before *"), "reach": q(0.05, "m"), "size": reads("size"), "laps": rows({"size": q(0.012, "m"), "lap": q(0.5, "m")}, {"lap": q(0.7, "m")}), "stagger": q(1, "m")}, fails=["badly lapped bar"]),
    Case("lap-offset", ["well lapped bar"], {"bars": names("next to *", "before *"), "reach": q(0.05, "m"), "size": reads("size"), "laps": rows({"lap": q(0.7, "m")}), "stagger": q(5, "m")}, fails=["well lapped bar"]),
    Case("plan-eccentricity", ["centred column", "eccentric column"], {"supports": names("pad of *"), "share": N(0.1667)}, fails=["eccentric column"]),
    Case("plan-regularity", ["regular storey", "angled storey", "lopsided storey"], {"share": N(0.85), "way": path("axioval:relationship.aggregation"), "stiff": names("core of *"), "eccentricity": N(0.2)}, fails=["angled storey", "lopsided storey"]),
    Case("size-and-mass-limit", ["handy panel", "bulky panel"], {"length": q(9.5, "m"), "height": q(3.2, "m"), "density": q(2400, "kg/m3"), "mass": q(5000, "kg")}, fails=["bulky panel"]),
]
