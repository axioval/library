"""Composites for the site, distances and heights (axioval/library#13)."""

from kit import (
    Case,
    Composite,
    P,
    Scene,
    along,
    angle,
    between_axes,
    between_ways,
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
    names,
    objects,
    over,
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
    volume,
    when,
    whole,
    words,
    zone,
)

GROUND = words("Ground", "Gelände", "`original` for the ground before construction, `finished` for the ground after it.", "`original` für das ursprüngliche, `finished` für das fertige Gelände.")
ZONE = words("Zone", "Zone", "The id of the zone beside the model.", "Die Kennung der Zone neben dem Modell.", optional=True)
KIND = words("Kind of zone", "Art der Zone", "In place of the zone: the kind of the one the object stands in, such as `parcel`.", "Statt der Zone: die Art derjenigen, in der das Objekt steht, etwa `parcel`.", optional=True)
IN = "zone=@zone;stands_in=@kind"
LINE = words("Roof line", "Dachlinie", "`eaves`, `ridge`, `verge`, `valley`, `hip` or `abutment`.", "`eaves` (Traufe), `ridge` (First), `verge` (Ortgang), `valley` (Kehle), `hip` (Grat) oder `abutment` (Anschluss).")


def least_and_most(what, dimension=quantity, *, en: str = "", de: str = ""):
    """Two bounds, either of which a rule may leave out."""
    return {
        "least": dimension("At least", "Mindestens", f"The least {en or what}.", f"Mindestens so viel{de and ' ' + de}.", optional=True),
        "most": dimension("At most", "Höchstens", f"The greatest {en or what}.", f"Höchstens so viel{de and ' ' + de}.", optional=True),
    }


def bounded(operand):
    return implies(defined(P("least")), operand >= P("least")) & implies(defined(P("most")), operand <= P("most"))


#: The height a rule asks about: of a roof line above the ground, or of the top.
HEIGHT = when(
    defined(P("line")),
    over("max", "roof_features;feature=@line", f("high")) - m("mean_terrain_height;terrain=@ground"),
    m("above_terrain;terrain=@ground;of=top"),
).called("height")
#: What counts towards a ratio, and the plot it is a ratio of.
AMOUNT = when(
    P("together"),
    m("zone_footprint_area;zone=@zone;elements=@elements"),
    over("sum", picked("elements"), stated("quantity") * coalesce(lookup("factors", "factor", **{"class": stated("class")}), 1.0)),
)
PLOT = m("zone_area;zone=@zone")
#: How many windows of a space look the way asked for.
LOOKING = over("sum", along("@way"), when(between_ways(m("azimuth"), P("direction")) <= P("spread"), 1.0, 0.0), where=chosen("windows")).called("windows looking there")
PITCHES = "face_pieces;face=top"
SETBACK = "terrain=@ground;factor=@factor;minimum=@minimum;roof=@roof;roof_share=@roof_share"
COUNTS = (stated("height") >= P("least")) & coalesce(
    over("sum", along("@way"), m("floor_area_by_height;from=@clear"), where=chosen("rooms")) >= over("sum", along("@way"), m("plan_area"), where=chosen("rooms")) * P("share"), True
)

COMPOSITES = [
    Composite(
        "height-to-terrain-at-every-place",
        ("Height above the ground at every place", "Höhe über Gelände an jeder Stelle"),
        (
            "The underside or the top of an object lies between two heights above the ground at every place, negative below it: the cover of a pipe, the depth of a foundation, the plinth of a wall.",
            "Die Unterseite oder Oberkante eines Objekts liegt an jeder Stelle zwischen zwei Höhen über dem Gelände, negativ darunter: die Überdeckung eines Rohrs, die Tiefe einer Gründung, der Sockel einer Wand.",
        ),
        {
            "ground": GROUND,
            "edge": words("Side", "Seite", "`bottom` for the underside, `top` for the top.", "`bottom` für die Unterseite, `top` für die Oberkante."),
            "along": words("Places", "Stellen", "`footprint` for all of its plan, `outline` for the ground all round it.", "`footprint` für den ganzen Grundriss, `outline` für das Gelände ringsum."),
            **least_and_most("height", length, de="über dem Gelände"),
        },
        over(
            "all",
            "terrain_distances;terrain=@ground;edge=@edge;along=@along",
            f("whole") & implies(defined(P("least")), f("least") >= P("least")) & implies(defined(P("most")), f("greatest") <= P("most")),
        ),
    ),
    Composite(
        "projection-limit",
        ("Projection beyond a part or line", "Überstand über Bauteil oder Linie"),
        (
            "An object reaches beyond the outline of others, or of a zone, by at least or at most a depth, and over at most a length of each side.",
            "Ein Objekt ragt über den Umriss anderer oder einer Zone mindestens oder höchstens um eine Tiefe hinaus, und je Seite höchstens über eine Länge.",
        ),
        {
            "others": objects("Beyond", "Über", "What it reaches beyond, taken as one.", "Worüber es hinausragt, zusammen genommen.", optional=True),
            "zone": ZONE,
            "kind": KIND,
            **least_and_most("depth", length, de="hinausragend"),
            "length": length("Greatest length", "Größte Länge", "Over how much of a side it may reach beyond.", "Über wie viel einer Seite es hinausragen darf.", optional=True),
        },
        over(
            "all",
            "overhangs;over=@others;" + IN,
            implies(defined(P("least")), f("least") >= P("least")) & implies(defined(P("most")), f("greatest") <= P("most")) & implies(defined(P("length")), f("beyond") <= P("length")),
        ),
    ),
    Composite(
        "zone-distance-limit",
        ("Distance from a boundary or line", "Abstand von Grenze oder Linie"),
        (
            "An object keeps a distance from the boundary of a zone or from a line, stands no farther from it than allowed, and lies inside where asked.",
            "Ein Objekt hält Abstand von der Grenze einer Zone oder von einer Linie, steht nicht weiter davon entfernt als zulässig und liegt, wo verlangt, innerhalb.",
        ),
        {
            "zone": ZONE,
            "kind": KIND,
            **least_and_most("distance", length, de="Abstand"),
            "inside": flag("Inside", "Innerhalb", "Whether all of it has to lie in the zone.", "Ob es ganz in der Zone liegen muss.", optional=True),
        },
        bounded(m("zone_distance;" + IN)) & implies(coalesce(P("inside"), False), m("zone_outside_area;" + IN) <= unit(0, "m2")).called("inside the zone"),
    ),
    Composite(
        "distance-by-height",
        ("Distance by height or size", "Abstand nach Höhe oder Größe"),
        (
            "The distance an object keeps from others is a multiple of its height or another size, or follows a table of it, and is never less than a minimum.",
            "Der Abstand eines Objekts von anderen ist ein Vielfaches seiner Höhe oder einer anderen Größe oder folgt einer Tabelle dazu und unterschreitet nie einen Mindestwert.",
        ),
        {
            "others": objects("Others", "Andere", "What it keeps a distance from.", "Wovon es Abstand hält."),
            "size": prop("Size", "Größe", "The height or size that counts, measured or stated.", "Die Höhe oder Größe, die zählt, gemessen oder angegeben."),
            "factor": factor("Factor", "Faktor", "How many times the size.", "Das Wievielfache der Größe.", optional=True),
            "minimum": length("Minimum", "Mindestwert", "The least distance whatever the size.", "Der kleinste Abstand, wie groß es auch ist.", optional=True),
            "distances": table(
                "Distances", "Abstände", "The distance up to each size; a row without a size holds beyond the last.", "Der Abstand bis zu jeder Größe; eine Zeile ohne Größe gilt darüber hinaus.",
                ("size", "quantity", False, "Size up to", "Größe bis"), ("distance", "quantity", True, "Distance", "Abstand"), optional=True,
            ),
        },
        coalesce(
            m("distance;to=@others;projection=horizontal").called("distance")
            >= call(
                "max",
                coalesce(stated("size") * P("factor"), unit(0, "m")),
                coalesce(P("minimum"), unit(0, "m")),
                coalesce(lookup("distances", "distance", {"size": "upTo"}, size=stated("size")), unit(0, "m")),
            ).called("needed"),
            True,
        ),
    ),
    Composite(
        "plot-ratio",
        ("Ratio to the plot", "Verhältnis zum Grundstück"),
        (
            "What objects cover, or what their stated areas add up to with a factor by class, stays below, or reaches, a share of the area of a plot: site coverage, floor area ratio, green area.",
            "Was Objekte bedecken oder was ihre angegebenen Flächen mit einem Faktor nach Klasse ergeben, bleibt unter einem Anteil der Grundstücksfläche oder erreicht ihn: GRZ, GFZ, Grünfläche.",
        ),
        {
            "zone": words("Plot", "Grundstück", "The id of the plot beside the model.", "Die Kennung des Grundstücks neben dem Modell."),
            "elements": objects("Objects", "Objekte", "What counts.", "Was zählt."),
            "together": flag("Ground covered", "Bedeckter Grund", "Whether the ground they cover together inside the plot counts, rather than the sum of a quantity.", "Ob der Grund zählt, den sie zusammen im Grundstück bedecken, statt der Summe einer Größe.", default={"type": "boolean", "value": False}),
            "quantity": prop("Quantity", "Größe", "The area or volume added up.", "Die Fläche oder das Volumen, das aufsummiert wird.", optional=True),
            "class": prop("Class", "Klasse", "The class the factors go by.", "Die Klasse, nach der sich die Faktoren richten.", optional=True),
            "factors": table("Factors", "Faktoren", "The factor of each class; 1 without a row.", "Der Faktor jeder Klasse; 1 ohne Zeile.", ("class", "textPattern", True, "Class", "Klasse"), ("factor", "number", True, "Factor", "Faktor"), optional=True),
            **least_and_most("ratio", factor, de="vom Grundstück"),
            "limit": words("Limit of the zone", "Festsetzung der Zone", "The value of the zone that is the greatest ratio, such as `floor_area_ratio_max`.", "Der Wert der Zone, der das größte Verhältnis angibt, etwa `floor_area_ratio_max`.", optional=True),
        },
        implies(defined(P("least")), AMOUNT / PLOT >= P("least"))
        & implies(defined(coalesce(P("most"), m("zone_value;zone=@zone;value=@limit"))), (AMOUNT / PLOT).called("ratio") <= coalesce(P("most"), m("zone_value;zone=@zone;value=@limit")).called("limit")),
    ),
    Composite(
        "building-height-limit",
        ("Height of a building", "Gebäudehöhe"),
        (
            "The eaves, the ridge or the top of a building stay between heights above the ground, stated by the rule or by the zone it stands in.",
            "Traufe, First oder Oberkante eines Gebäudes liegen zwischen Höhen über dem Gelände, die die Regel oder die Zone angibt, in der es steht.",
        ),
        {
            "ground": GROUND,
            "line": words("Roof line", "Dachlinie", "`eaves` or `ridge`; the top without it.", "`eaves` (Traufe) oder `ridge` (First); ohne Angabe die Oberkante.", optional=True),
            **least_and_most("height", length, de="über dem Gelände"),
            "zone": ZONE,
            "kind": KIND,
            "limit": words("Limit of the zone", "Festsetzung der Zone", "The value of the zone that is the greatest height, such as `ridge_height_max`.", "Der Wert der Zone, der die größte Höhe angibt, etwa `ridge_height_max`.", optional=True),
        },
        implies(defined(P("least")), HEIGHT >= P("least"))
        & implies(defined(coalesce(P("most"), m("zone_length;" + IN + ";value=@limit"))), HEIGHT <= coalesce(P("most"), m("zone_length;" + IN + ";value=@limit")).called("limit")),
    ),
    Composite(
        "roof-form",
        ("Form of a roof", "Dachform"),
        (
            "The pitch of each roof surface lies between bounds of the rule or of the zone, is steep enough for its covering, and the longer side runs in a direction.",
            "Die Neigung jeder Dachfläche liegt zwischen Grenzen der Regel oder der Zone, ist steil genug für ihre Deckung, und die längere Seite verläuft in einer Richtung.",
        ),
        {
            **least_and_most("pitch", angle, de="Neigung"),
            "zone": ZONE,
            "kind": KIND,
            "least_limit": words("Least pitch of the zone", "Kleinste Neigung der Zone", "The value of the zone, such as `roof_pitch_min`.", "Der Wert der Zone, etwa `roof_pitch_min`.", optional=True),
            "most_limit": words("Greatest pitch of the zone", "Größte Neigung der Zone", "The value of the zone, such as `roof_pitch_max`.", "Der Wert der Zone, etwa `roof_pitch_max`.", optional=True),
            "covering": prop("Covering", "Deckung", "The covering the roof states.", "Die Deckung, die das Dach angibt.", optional=True),
            "coverings": table("Coverings", "Deckungen", "The least pitch of each covering.", "Die kleinste Neigung jeder Deckung.", ("covering", "textPattern", True, "Covering", "Deckung"), ("pitch", "quantity", True, "Least pitch", "Kleinste Neigung"), optional=True),
            "direction": angle("Direction", "Richtung", "The direction of its longer side, clockwise from the y axis of the plan.", "Die Richtung der längeren Seite, im Uhrzeigersinn von der y-Achse des Plans.", optional=True),
            "tolerance": angle("Tolerance", "Toleranz", "How far it may turn from it.", "Wie weit sie davon abweichen darf.", default=unit(5, "deg")),
        },
        over(
            "all",
            PITCHES,
            coalesce(f("slope") >= coalesce(P("least"), m("zone_angle;" + IN + ";value=@least_limit")), True)
            & coalesce(f("slope") <= coalesce(P("most"), m("zone_angle;" + IN + ";value=@most_limit")), True)
            & coalesce(f("slope") >= lookup("coverings", "pitch", covering=stated("covering")), True),
        ).called("the pitch asked for")
        & implies(defined(P("direction")), between_axes(m("bearing;axis=long"), P("direction")) <= P("tolerance")).called("the direction asked for"),
    ),
    Composite(
        "setback-check",
        ("Setback areas", "Abstandsflächen"),
        (
            "The setback in front of a wall, a multiple of its height above the ground and at least a depth, lies on the plot and overlaps no other.",
            "Die Abstandsfläche vor einer Wand, ein Vielfaches ihrer Höhe über dem Gelände und mindestens eine Tiefe, liegt auf dem Grundstück und überdeckt keine andere.",
        ),
        {
            "ground": GROUND,
            "factor": factor("Factor", "Faktor", "The depth for each metre of height.", "Die Tiefe je Meter Höhe."),
            "minimum": length("Least depth", "Kleinste Tiefe", "Whatever the height.", "Wie hoch die Wand auch ist."),
            "roof": objects("Roofs", "Dächer", "The roofs and gables that add to the height of the wall.", "Die Dächer und Giebel, die zur Wandhöhe zählen.", optional=True),
            "roof_share": factor("Share of the roof", "Anteil des Dachs", "How much of its rise counts, such as a third.", "Wie viel seiner Höhe zählt, etwa ein Drittel.", optional=True),
            "zone": ZONE,
            "kind": KIND,
            "others": objects("Other walls", "Andere Wände", "The walls whose setbacks it may not overlap.", "Die Wände, deren Abstandsflächen sie nicht überdecken darf.", optional=True),
            "area": quantity("Area that counts", "Fläche, die zählt", "Less than this is rounding.", "Weniger als dies ist Rundung.", default=unit(0.01, "m2")),
        },
        coalesce(m("setback_outside_area;" + SETBACK + ";" + IN) <= P("area"), True).called("on the plot")
        & coalesce(m("setback_overlap_area;" + SETBACK + ";others=@others") <= P("area"), True).called("clear of the others"),
    ),
    Composite(
        "storey-above-ground",
        ("Storey that counts", "Anrechenbares Geschoss"),
        (
            "A storey counts as a full one, or does not, by its height above the ground and the share of its rooms with a clear height.",
            "Ein Geschoss gilt als Vollgeschoss oder nicht, je nach seiner Höhe über dem Gelände und dem Anteil seiner Räume mit einer lichten Höhe.",
        ),
        {
            "height": prop("Height above the ground", "Höhe über Gelände", "The height of the storey, such as `above_terrain;terrain=finished;of=level;…`.", "Die Höhe des Geschosses, etwa `above_terrain;terrain=finished;of=level;…`."),
            "least": length("Least height", "Kleinste Höhe", "The height from which it may count.", "Die Höhe, ab der es zählen kann."),
            "way": steps("Path to the rooms", "Weg zu den Räumen", "The relationship steps from the storey to its rooms.", "Die Beziehungsschritte vom Geschoss zu seinen Räumen."),
            "rooms": objects("Rooms", "Räume", "The rooms whose floor counts.", "Die Räume, deren Boden zählt."),
            "clear": length("Clear height", "Lichte Höhe", "The clear height that counts.", "Die lichte Höhe, die zählt.", optional=True),
            "share": factor("Share", "Anteil", "The share of the floor that has it.", "Der Anteil des Bodens, der sie hat.", optional=True),
            "counts": flag("Counts", "Zählt", "Whether the storeys checked are to count as full ones.", "Ob die geprüften Geschosse als Vollgeschosse zählen sollen."),
        },
        when(P("counts"), COUNTS, ~COUNTS),
    ),
    Composite(
        "volume-by-level",
        ("Volume above or below a level", "Volumen über oder unter einer Höhe"),
        (
            "What objects enclose above or below the ground, or between two heights of the model, together stays between bounds.",
            "Was Objekte über oder unter dem Gelände oder zwischen zwei Höhen des Modells umschließen, liegt zusammen zwischen Grenzen.",
        ),
        {
            "bodies": objects("Bodies", "Körper", "The objects whose volume counts.", "Die Objekte, deren Volumen zählt."),
            "above": words("Above the ground", "Über dem Gelände", "The ground above which it counts: `original` or `finished`.", "Das Gelände, über dem es zählt: `original` oder `finished`.", optional=True),
            "below": words("Below the ground", "Unter dem Gelände", "The ground below which it counts.", "Das Gelände, unter dem es zählt.", optional=True),
            "from": length("From", "Von", "The lower height, where no ground is stated.", "Die untere Höhe, wo kein Gelände angegeben ist.", optional=True),
            "to": length("To", "Bis", "The upper height.", "Die obere Höhe.", optional=True),
            **least_and_most("volume", volume, de="Volumen"),
        },
        bounded(over("sum", picked("bodies"), coalesce(m("volume_above_ground;terrain=@above"), m("volume_below_ground;terrain=@below"), m("volume_between;from=@from;to=@to"))).called("volume")),
    ),
    Composite(
        "zone-level-limit",
        ("Height above a stated level", "Höhe über einem angegebenen Niveau"),
        (
            "An object lies above, or below, a level the rule states or the zone it stands in, such as a flood level, by a freeboard.",
            "Ein Objekt liegt über oder unter einem Niveau, das die Regel oder die Zone angibt, in der es steht, etwa einem Hochwasserstand, um ein Freibord.",
        ),
        {
            "height": prop("Height", "Höhe", "The height of the object, such as `elevation_above_datum;of=bottom`.", "Die Höhe des Objekts, etwa `elevation_above_datum;of=bottom`."),
            "level": length("Level", "Niveau", "The level, where no zone states it.", "Das Niveau, wo es keine Zone angibt.", optional=True),
            "zone": ZONE,
            "kind": KIND,
            "value": words("Value of the zone", "Wert der Zone", "The key under which the zone states the level.", "Der Schlüssel, unter dem die Zone das Niveau angibt.", optional=True),
            "freeboard": length("Freeboard", "Freibord", "How far above the level.", "Wie weit über dem Niveau."),
            "below": flag("Below", "Darunter", "Whether it has to lie below the level instead.", "Ob es stattdessen unter dem Niveau liegen muss.", optional=True),
        },
        when(
            coalesce(P("below"), False),
            stated("height") <= coalesce(P("level"), zone("@zone", "@kind", "@value")) - P("freeboard"),
            stated("height") >= coalesce(P("level"), zone("@zone", "@kind", "@value")).called("level") + P("freeboard"),
        ),
    ),
    Composite(
        "cut-and-fill",
        ("Cut and fill", "Abtrag und Auftrag"),
        (
            "Over the plan of an object no more ground is dug or filled than allowed, the two balance, and the new surface stays near the old one.",
            "Über dem Grundriss eines Objekts wird höchstens so viel Boden abgetragen und aufgetragen wie zulässig, beides gleicht sich aus, und die neue Oberfläche bleibt nah an der alten.",
        ),
        {
            "cut": volume("Greatest cut", "Größter Abtrag", "What may be dug.", "Was abgetragen werden darf.", optional=True),
            "fill": volume("Greatest fill", "Größter Auftrag", "What may be filled.", "Was aufgetragen werden darf.", optional=True),
            "balance": volume("Balance", "Ausgleich", "By how much cut and fill may differ.", "Um wie viel sich Abtrag und Auftrag unterscheiden dürfen.", optional=True),
            "old": objects("Old surface", "Alte Oberfläche", "The old ground as an object.", "Das alte Gelände als Objekt.", optional=True),
            "height": length("Greatest height", "Größte Höhe", "How far the new surface may lie above the old one.", "Wie weit die neue Oberfläche über der alten liegen darf.", optional=True),
        },
        implies(defined(P("cut")), m("earthwork_volume;side=cut").called("cut") <= P("cut"))
        & implies(defined(P("fill")), m("earthwork_volume;side=fill").called("fill") <= P("fill"))
        & implies(defined(P("balance")), call("abs", m("earthwork_volume;side=cut") - m("earthwork_volume;side=fill")) <= P("balance"))
        & implies(defined(P("height")), coalesce(over("max", "surface_distances;surface=@old", f("greatest")) <= P("height"), True)),
    ),
    Composite(
        "distance-to-roof-line",
        ("Distance from a roof line", "Abstand von einer Dachlinie"),
        (
            "An object on a roof keeps a distance from the ridge, the eaves, the verge or a valley.",
            "Ein Objekt auf einem Dach hält Abstand von First, Traufe, Ortgang oder einer Kehle.",
        ),
        {
            "line": LINE,
            "roofs": objects("Roofs", "Dächer", "The roofs it stands on.", "Die Dächer, auf denen es steht."),
            "distance": length("Distance", "Abstand", "The least distance, along the roof.", "Der kleinste Abstand, entlang des Dachs."),
        },
        coalesce(m("distance_to_feature;feature=@line;roofs=@roofs") >= P("distance"), True),
    ),
    Composite(
        "facade-articulation",
        ("Articulation of a long building", "Gliederung eines langen Gebäudes"),
        (
            "A building longer than a length is broken by a recess, deep and wide enough, for each such length.",
            "Ein Gebäude, das länger als eine Länge ist, hat für jede solche Länge einen Rücksprung, der tief und breit genug ist.",
        ),
        {
            "length": length("Length", "Länge", "The length after which a recess is due.", "Die Länge, nach der ein Rücksprung fällig ist."),
            "depth": length("Depth", "Tiefe", "The least depth of a recess.", "Die kleinste Tiefe eines Rücksprungs."),
            "width": length("Width", "Breite", "The least width of a recess.", "Die kleinste Breite eines Rücksprungs."),
        },
        (coalesce(over("sum", "recesses", when((f("depth") >= P("depth")) & (f("width") >= P("width")), 1.0, 0.0)), 0.0).called("recesses") + 1.0) * P("length")
        >= m("rectangle_side;side=length").called("length"),
    ),
    Composite(
        "height-under-sloping-surface",
        ("Height below a rising surface", "Höhe unter einer ansteigenden Fläche"),
        (
            "The top of an object stays below a surface that begins at a height over a line or runway and rises with the distance from it.",
            "Die Oberkante eines Objekts bleibt unter einer Fläche, die in einer Höhe über einer Linie oder Bahn beginnt und mit dem Abstand davon ansteigt.",
        ),
        {
            "origin": objects("Origin", "Ausgang", "The line, runway or building it rises from.", "Die Linie, Bahn oder das Gebäude, wovon sie ansteigt."),
            "start": length("Height at the start", "Höhe am Anfang", "Above the top of the origin.", "Über der Oberkante des Ausgangs."),
            "slope": factor("Slope", "Steigung", "Rise over run.", "Höhe je Länge."),
        },
        m("top").called("top") <= (over("min", picked("origin"), m("top")) + P("start") + m("distance;to=@origin;projection=horizontal") * P("slope")).called("surface"),
    ),
    Composite(
        "orientation-of-openings",
        ("Orientation of windows", "Ausrichtung von Fenstern"),
        (
            "Enough, or no more than so many, of the windows of a space look towards a direction.",
            "Genug oder höchstens so viele Fenster eines Raums blicken in eine Richtung.",
        ),
        {
            "way": steps("Path to the windows", "Weg zu den Fenstern", "The relationship steps from the space to its windows.", "Die Beziehungsschritte vom Raum zu seinen Fenstern."),
            "windows": objects("Windows", "Fenster", "The windows that count.", "Die Fenster, die zählen."),
            "direction": angle("Direction", "Richtung", "Clockwise from north.", "Im Uhrzeigersinn von Nord."),
            "spread": angle("Spread", "Spanne", "How far to either side still counts.", "Wie weit zu jeder Seite noch zählt."),
            **least_and_most("number", whole, en="number of such windows", de="solche Fenster"),
        },
        implies(defined(P("least")), LOOKING >= P("least")) & implies(defined(P("most")), LOOKING <= P("most")),
    ),
    Composite(
        "share-of-roof-length",
        ("Dormers along a roof", "Gauben auf einem Dach"),
        (
            "The dormers of a roof together take at most a share of the length of its eaves or ridge.",
            "Die Gauben eines Dachs nehmen zusammen höchstens einen Anteil der Länge seiner Traufe oder seines Firsts ein.",
        ),
        {
            "way": steps("Path to the dormers", "Weg zu den Gauben", "The relationship steps from the roof to its dormers.", "Die Beziehungsschritte vom Dach zu seinen Gauben."),
            "dormers": objects("Dormers", "Gauben", "The dormers.", "Die Gauben."),
            "axis": words("Axis", "Achse", "The axis of a dormer along the roof: `own_x` or `own_y`.", "Die Achse einer Gaube entlang des Dachs: `own_x` oder `own_y`."),
            "line": LINE,
            "share": factor("Share", "Anteil", "The greatest share.", "Der größte Anteil."),
        },
        over("sum", along("@way"), m("extent;axis=@axis"), where=chosen("dormers")).called("dormers") <= over("max", "roof_features;feature=@line", f("length")).called("roof length") * P("share"),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("plot")
PROPERTIES = {"covering": ("string", None), "floor": ("quantity", "length"), "class": ("string", None)}
s = SCENE
T = lambda of: {"type": "string", "value": of}  # noqa: E731
N = lambda of: {"type": "number", "value": of}  # noqa: E731
I = lambda of: {"type": "integer", "value": of}  # noqa: E731, E741
YES, NO = ({"type": "boolean", "value": of} for of in (True, False))
MEASURED = lambda name: {"type": "propertyReference", "propertySet": "axioval:measured", "property": name}  # noqa: E731
FLAT = [(0, 1, 2), (0, 2, 3)]
CORNERS = [(-50.0, -50.0), (400.0, -50.0), (400.0, 500.0), (-50.0, 500.0)]
# The finished ground at 0, half a metre below the old one.
s.terrain("finished", [(x, y, 0.0) for x, y in CORNERS], FLAT)
s.terrain("original", [(x, y, 0.5) for x, y in CORNERS], FLAT)



def enclosed(name: str, x: float, y: float, wide: float, deep: float, high: float, south: float = 0.3) -> None:
    """The other three walls, the floor and the roof of a block whose south side is there."""
    s.put("IfcWall", f"back of {name}", s.box((x, x + wide), (y + deep - 0.3, y + deep), (0, high)))
    for side, at in (("left", x), ("right", x + wide - 0.3)):
        s.put("IfcWall", f"{side} of {name}", s.box((at, at + 0.3), (y + south, y + deep - 0.3), (0, high)))
    s.put("IfcSpace", f"room behind {name}", s.box((x + 0.3, x + wide - 0.3), (y + south, y + deep - 0.3), (0, high)))
    for level, z in (("floor", -0.2), ("roof", high)):
        s.put("IfcSlab", f"{level} of {name}", s.box((x, x + wide), (y, y + deep), (z, z + 0.2)))


# Pipes 1.1 m and 0.3 m below the ground.
for name, x, z in (("deep pipe", 0, -1.2), ("shallow pipe", 20, -0.4)):
    s.put("IfcPipeSegment", name, s.box((x, x + 10), (0, 0.2), (z - 0.1, z + 0.1)))

# Roofs over blocks, 1 m and 2 m beyond their walls.
for name, x, beyond in (("roof with a short overhang", 0, 1.0), ("roof with a long overhang", 30, 2.0)):
    s.put("IfcWall", f"block under {name}", s.box((x, x + 10), (20, 28), (0, 3)))
    s.put("IfcSlab", name, s.box((x - beyond, x + 10 + beyond), (20 - beyond, 28 + beyond), (3, 3.2)))
s.zone("line", "building-window", (60, 72), (20, 32))
for name, y in (("small bay", 19.0), ("deep bay", 17.0)):
    s.put("IfcSlab", name, s.box((62 if name == "small bay" else 67, 65 if name == "small bay" else 70), (y, 25), (3, 6)))

# Sheds on a plot of 20 m by 20 m.
s.zone("plot-a", "parcel", (0, 20), (50, 70))
for name, x, y in (("shed amid the plot", 6, 57), ("shed near the boundary", 1, 60)):
    s.put("IfcBuildingElementProxy", name, s.box((x, x + 3), (y, y + 3), (0, 2.5)))

# Houses 10 m and 5 m high, 4 m from their neighbours.
for name, x, high in (("tall house", 0, 10.0), ("low house", 60, 5.0)):
    s.put("IfcBuildingElementProxy", name, s.box((x, x + 10), (90, 100), (0, high)))
    s.put("IfcBuildingElementProxy", f"neighbour of {name}", s.box((x + 14, x + 24), (90, 100), (0, 3)))

# A plot of 1000 m2 with two floors of 300 m2 each.
s.zone("plot-b", "parcel", (0, 40), (120, 145), floor_area_ratio_max=0.8)
for index in range(2):
    s.put("IfcSlab", f"storey slab {index}", s.box((5, 25), (125, 140), (3.0 * index, 3.0 * index + 0.2)))
    s.states(f"storey slab {index}", **{"class": "Full" if index == 0 else "Attic"})
s.token("IfcBuildingElementProxy", "building on the plot")

# Gable roofs with ridges at 6 m and 9 m over eaves at 3 m.
s.zone("quarter", "zone", (-5, 60), (175, 200), ridge_height_max={"value": 7.0, "unit": "m"}, roof_pitch_max={"value": 45, "unit": "deg"})
for name, x, ridge in (("low gable", 0, 6.0), ("high gable", 30, 9.0)):
    profile = [(180.0, 3.0), (184.0, ridge), (188.0, 3.0), (188.0, 2.8), (184.0, ridge - 0.2), (180.0, 2.8)]
    s.put("IfcRoof", name, s.across(profile, (x, x + 12)))
    s.states(name, covering="Thatch")
# Dormers: one of 3 m, and two of them.
for roof, x, count in (("low gable", 0, 1), ("high gable", 30, 2)):
    dormers = [f"dormer {index} of {roof}" for index in range(count)]
    for index, dormer in enumerate(dormers):
        s.put("IfcRoof", dormer, s.box((x + 1 + 5 * index, x + 4 + 5 * index), (181, 183), (4.5, 6.5)))
    s.relate("IfcRelAggregates", roof, dormers)
for name, y in (("vent near the ridge", 183.0), ("vent down the slope", 181.0)):
    z = 3 + 0.75 * (y - 180)
    s.put("IfcBuildingElementProxy", name, s.box((10, 10.4), (y, y + 0.4), (z - 0.2, z + 1.0)))

# Walls 8 m high, far from and near the boundary of a plot.
s.zone("plot-c", "parcel", (0, 60), (220, 250))
for name, x, y in (("wall far from the boundary", 8, 230), ("wall near the boundary", 40, 221.5)):
    s.put("IfcWall", name, s.box((x, x + 10), (y, y + 0.3), (0, 8)))
    enclosed(name, x, y, 10, 8, 8)
# A roof so high that the first wall is near as well, once the roof counts.
s.put("IfcRoof", "steep roof", s.box((8, 18), (230, 238), (8, 28)))

# A full storey, and one most of which is low.
for name, x, high, floor in (("full storey", 0, 2.6, 2.0), ("attic", 20, 2.0, 5.0), ("cellar", 40, 2.6, -1.0)):
    s.root("IfcBuildingStorey", name, "$", "#13", "$", "$", ".ELEMENT.", "0.")
    s.states(name, floor=("IFCLENGTHMEASURE", floor))
    s.put("IfcSpace", f"room on {name}", s.box((x, x + 10), (270, 280), (floor, floor + high)))
    s.relate("IfcRelAggregates", name, [f"room on {name}"])

# A house of 200 m3 above the ground and 100 m3 below it.
s.put("IfcBuildingElementProxy", "house with a cellar", s.box((0, 10), (300, 310), (-1.0, 2.0)))

# Sockets at 2 m and 1 m in a flood zone at 1.2 m.
s.zone("flood", "flood-zone", (0, 20), (320, 330), level={"value": 1.2, "unit": "m"})
for name, x, z in (("high socket", 2, 2.0), ("low socket", 5, 1.0)):
    s.put("IfcOutlet", name, s.box((x, x + 0.1), (325, 325.1), (z, z + 0.1)))

# Yards of 100 m2 and of 400 m2, half a metre below the old ground.
for name, x, size in (("small yard", 0, 10), ("large yard", 30, 20)):
    s.put("IfcSlab", name, s.box((x, x + size), (340, 340 + size), (-0.2, 0)))

# Terraces of 60 m, with a recess and without.
s.put("IfcSlab", "terrace with a recess", s.prism([(0.0, 370.0), (60.0, 370.0), (60.0, 380.0), (33.0, 380.0), (33.0, 377.0), (27.0, 377.0), (27.0, 380.0), (0.0, 380.0)], 0, 9))
s.put("IfcSlab", "straight terrace", s.box((70, 130), (370, 380), (0, 9)))

# Masts 5 m and 20 m high, 100 m from a runway.
s.put("IfcPavement", "runway", s.box((0, 200), (395, 400), (-0.3, 0)))
for name, x, high in (("low mast", 50, 5.0), ("high mast", 60, 20.0)):
    s.put("IfcColumn", name, s.box((x, x + 0.5), (294.5, 295), (0, high)))

# Rooms glazed to the south, and to the north.
for name, x, south in (("room to the south", 0, True), ("room to the north", 20, False)):
    s.put("IfcSpace", name, s.box((x + 0.3, x + 5.7), (420.3, 425.7), (0, 2.6)))
    glass, back = ((420.0, 420.3), (425.7, 426.0)) if south else ((425.7, 426.0), (420.0, 420.3))
    s.put("IfcWindow", f"window of {name}", s.box((x, x + 6), glass, (0, 2.6)))
    s.put("IfcWall", f"back of {name}", s.box((x, x + 6), back, (0, 2.6)))
    for side, at in (("left", x), ("right", x + 5.7)):
        s.put("IfcWall", f"{side} of {name}", s.box((at, at + 0.3), (420.3, 425.7), (0, 2.6)))
    for level, z in (("floor", -0.2), ("roof", 2.6)):
        s.put("IfcSlab", f"{level} of {name}", s.box((x, x + 6), (420, 426), (z, z + 0.2)))
    s.bounds(name, f"window of {name}")

STOREY = {"height": reads("floor"), "least": q(1.4, "m"), "way": path("axioval:relationship.aggregation"), "rooms": names("room on *"), "clear": q(2.3, "m"), "share": N(0.66)}
PLOT_B = {"zone": T("plot-b"), "elements": names("storey slab *")}
CASES = [
    Case("height-to-terrain-at-every-place", ["deep pipe", "shallow pipe"], {"ground": T("finished"), "edge": T("top"), "along": T("footprint"), "most": q(-0.8, "m")}, fails=["shallow pipe"]),
    Case("projection-limit", ["roof with *"], {"others": names("block under *"), "most": q(1.5, "m")}, fails=["roof with a long overhang"]),
    Case("projection-limit", ["small bay", "deep bay"], {"zone": T("line"), "most": q(1.5, "m"), "length": q(4, "m")}, fails=["deep bay"]),
    Case("zone-distance-limit", ["shed *"], {"kind": T("parcel"), "least": q(3, "m"), "inside": YES}, fails=["shed near the boundary"]),
    Case("distance-by-height", ["tall house", "low house"], {"others": names("neighbour of *"), "size": MEASURED("extent_z"), "factor": N(0.5), "minimum": q(3, "m")}, fails=["tall house"]),
    Case("distance-by-height", ["tall house", "low house"], {"others": names("neighbour of *"), "size": MEASURED("extent_z"), "distances": rows({"size": q(7, "m"), "distance": q(3, "m")}, {"distance": q(6, "m")})}, fails=["tall house"]),
    Case("plot-ratio", ["building on the plot"], PLOT_B | {"together": YES, "most": N(0.4)}),
    Case("plot-ratio", ["building on the plot"], PLOT_B | {"together": YES, "most": N(0.2)}, fails=["building on the plot"]),
    Case("plot-ratio", ["building on the plot"], PLOT_B | {"quantity": MEASURED("plan_area"), "limit": T("floor_area_ratio_max")}),
    Case("plot-ratio", ["building on the plot"], PLOT_B | {"quantity": MEASURED("plan_area"), "class": reads("class"), "factors": rows({"class": "Attic", "factor": 0.5}), "most": N(0.4)}, fails=["building on the plot"]),
    Case("building-height-limit", ["low gable", "high gable"], {"ground": T("finished"), "line": T("ridge"), "kind": T("zone"), "limit": T("ridge_height_max")}, fails=["high gable"]),
    Case("building-height-limit", ["tall house", "low house"], {"ground": T("original"), "most": q(6, "m")}, fails=["tall house"]),
    Case("roof-form", ["low gable", "high gable"], {"least": q(30, "deg"), "kind": T("zone"), "most_limit": T("roof_pitch_max"), "direction": q(90, "deg")}, fails=["high gable"]),
    Case("roof-form", ["low gable", "high gable"], {"covering": reads("covering"), "coverings": rows({"covering": "Thatch", "pitch": q(45, "deg")})}, fails=["low gable"]),
    Case("setback-check", ["wall far from the boundary", "wall near the boundary"], {"ground": T("finished"), "factor": N(0.4), "minimum": q(3, "m"), "zone": T("plot-c")}, fails=["wall near the boundary"]),
    Case("setback-check", ["wall far from the boundary"], {"ground": T("finished"), "factor": N(0.4), "minimum": q(3, "m"), "zone": T("plot-c"), "roof": names("steep roof"), "roof_share": N(1.0)}, fails=["wall far from the boundary"]),
    Case("storey-above-ground", ["full storey", "attic", "cellar"], STOREY | {"counts": YES}, fails=["attic", "cellar"]),
    Case("storey-above-ground", ["full storey", "attic", "cellar"], STOREY | {"counts": NO}, fails=["full storey"]),
    Case("volume-by-level", ["house with a cellar"], {"bodies": names("house with a cellar"), "above": T("finished"), "most": q(210, "m3")}),
    Case("volume-by-level", ["house with a cellar"], {"bodies": names("house with a cellar"), "below": T("finished"), "least": q(110, "m3")}, fails=["house with a cellar"]),
    Case("volume-by-level", ["house with a cellar"], {"bodies": names("house with a cellar"), "from": q(1, "m"), "most": q(101, "m3")}),
    Case("zone-level-limit", ["high socket", "low socket"], {"height": MEASURED("bottom"), "kind": T("flood-zone"), "value": T("level"), "freeboard": q(0.5, "m")}, fails=["low socket"]),
    Case("cut-and-fill", ["small yard", "large yard"], {"cut": q(100, "m3"), "fill": q(1, "m3")}, fails=["large yard"]),
    Case("distance-to-roof-line", ["vent *"], {"line": T("ridge"), "roofs": names("low gable"), "distance": q(1.5, "m")}, fails=["vent near the ridge"]),
    Case("facade-articulation", ["terrace with a recess", "straight terrace"], {"length": q(40, "m"), "depth": q(2, "m"), "width": q(4, "m")}, fails=["straight terrace"]),
    Case("height-under-sloping-surface", ["low mast", "high mast"], {"origin": names("runway"), "start": q(0, "m"), "slope": N(0.1)}, fails=["high mast"]),
    Case("orientation-of-openings", ["room to *"], {"way": path("axioval:relationship.space-boundary"), "windows": names("window of *"), "direction": q(180, "deg"), "spread": q(45, "deg"), "least": I(1)}, fails=["room to the north"]),
    Case("share-of-roof-length", ["low gable", "high gable"], {"way": path("axioval:relationship.aggregation"), "dormers": names("dormer *"), "axis": T("own_x"), "line": T("eaves"), "share": N(0.34)}, fails=["high gable"]),
]
