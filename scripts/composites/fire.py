"""Composites for fire separation and joints (axioval/library#12)."""

from kit import (
    Case,
    Composite,
    P,
    Scene,
    along,
    angle,
    area,
    between_ways,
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
    minutes,
    names,
    objects,
    over,
    own,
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

QUALITY = prop("Property", "Merkmal", "The text or class that states the quality.", "Der Text oder die Klasse, die die Eigenschaft angibt.")
VALUE = words("Value", "Wert", "What it has to state.", "Was es angeben muss.")
RATING = prop("Rating", "Widerstand", "A text with the minutes in it, such as `REI 90` or `EI2 30-C5`.", "Ein Text mit den Minuten darin, etwa `REI 90` oder `EI2 30-C5`.")


def has(property_, value_: str = "value"):
    """Whether an object states the quality; one that states nothing has it not."""
    return coalesce(property_.eq(P(value_)), False)


def rated(property_, least: str = "minutes"):
    return coalesce(minutes(property_), 0.0) >= P(least)


#: Where the class, the height and the value asked for meet in the table.
ROW = {"class": coalesce(stated("class"), ""), "up_to": coalesce(stated("height"), unit(0, "m"))}
STEP = {"up_to": "upTo"}
FAR = unit(1_000_000, "m")
LAYER = coalesce(f("layer_category"), f("layer_name"), f("material"), "")

#: The ways the other and the checked opening look, and where the other lies from it.
LOOKS = m("azimuth;reference=project_north")
SUBJECT_LOOKS = m("azimuth;reference=project_north", of_subject=True)
EAST = m("centroid;axis=x") - m("centroid;axis=x", of_subject=True)
NORTH = m("centroid;axis=y") - m("centroid;axis=y", of_subject=True)
#: The surface of the box about an object.
LONG, WIDE, HIGH = m("rectangle_side;side=length"), m("rectangle_side;side=width"), m("extent_z")
SURFACE = (LONG * WIDE + LONG * HIGH + WIDE * HIGH) * 2.0

COMPOSITES = [
    Composite(
        "layer-material-rule",
        ("Layers of an element", "Schichten eines Bauteils"),
        (
            "An element has the layers a table names, each of an allowed material and thick enough.",
            "Ein Bauteil hat die Schichten, die eine Tabelle nennt, jede aus einem zulässigen Material und dick genug.",
        ),
        {
            "layers": table(
                "Layers",
                "Schichten",
                "Each layer by its category, name or material, and how thick it is at least; a layer no row names is free.",
                "Jede Schicht nach Kategorie, Name oder Material und ihre Mindestdicke; eine Schicht, die keine Zeile nennt, ist frei.",
                ("layer", "textPattern", True, "Layer", "Schicht"),
                ("thickness", "quantity", False, "Least thickness", "Kleinste Dicke"),
            ),
            "materials": table(
                "Materials",
                "Materialien",
                "The materials each of these layers may be of, a row for each.",
                "Die Materialien, aus denen jede dieser Schichten sein darf, je eine Zeile.",
                ("layer", "textPattern", True, "Layer", "Schicht"),
                ("material", "textPattern", True, "Material", "Material"),
            ),
        },
        over("any", "layers", defined(lookup("layers", "layer", layer=LAYER))).called("a layer the table names")
        & over(
            "all",
            "layers",
            implies(
                defined(lookup("layers", "layer", layer=LAYER)),
                defined(lookup("materials", "material", layer=LAYER, material=coalesce(f("material"), "")))
                & coalesce(f("thickness") >= lookup("layers", "thickness", layer=LAYER), True),
            ),
        ).called("each of an allowed material and thickness"),
    ),
    Composite(
        "run-length-in-and-beside-host",
        ("Run in and beside a part it passes", "Leitung in und neben dem durchdrungenen Bauteil"),
        (
            "A pipe or duct lies in each part it passes over a length, and where asked has a quality that goes on for a length on either side.",
            "Ein Rohr oder Kanal liegt in jedem Bauteil, das es durchquert, über eine Länge und hat, wo verlangt, eine Eigenschaft, die auf beiden Seiten über eine Länge weiterreicht.",
        ),
        {
            "hosts": objects("Parts", "Bauteile", "The walls and slabs it passes.", "Die Wände und Decken, die es durchquert."),
            "inside": length("Length inside", "Länge im Bauteil", "The least length within the part.", "Die kleinste Länge im Bauteil.", optional=True),
            "needed": flag("Has to lie in one", "Muss in einem liegen", "Whether it has to lie in one of the parts at all, as a pile in the ground that bears it.", "Ob es überhaupt in einem der Bauteile liegen muss, wie ein Pfahl im tragenden Boden.", default={"type": "boolean", "value": False}),
            "beside": length("Length on either side", "Länge auf beiden Seiten", "How far the run goes on beyond the part.", "Wie weit die Leitung über das Bauteil hinausreicht.", optional=True),
            "property": prop("Property", "Merkmal", "The quality the run states, such as its insulation.", "Die Eigenschaft, die die Leitung angibt, etwa ihre Dämmung.", optional=True),
            "value": words("Value", "Wert", "What it has to state.", "Was sie angeben muss.", optional=True),
        },
        implies(defined(P("inside")), over("none", "embedded_stretches;in=@hosts", f("inside") & (f("length") < P("inside")))).called("long enough inside")
        & (~P("needed") | over("any", "embedded_stretches;in=@hosts", f("inside"))).called("inside one of them")
        & implies(defined(P("beside")), over("none", "embedded_stretches;in=@hosts", f("inside") & ((f("before") < P("beside")) | (f("after") < P("beside"))))).called("long enough on either side")
        & implies(defined(P("value")), over("none", "embedded_stretches;in=@hosts", f("inside")) | has(stated("property"))).called("of the quality asked for"),
    ),
    Composite(
        "joint-width",
        ("Width of a joint", "Breite einer Fuge"),
        (
            "The gap between a part and those it faces lies between bounds at its narrowest and its widest place.",
            "Der Spalt zwischen einem Bauteil und denen, die ihm gegenüberliegen, liegt an der engsten und an der weitesten Stelle zwischen Grenzen.",
        ),
        {
            "others": objects("Other parts", "Andere Bauteile", "What it forms the joint with.", "Womit es die Fuge bildet."),
            "least": length("At least", "Mindestens", "The narrowest the joint may be.", "Wie eng die Fuge sein darf."),
            "most": length("At most", "Höchstens", "The widest it may be.", "Wie breit sie sein darf."),
            "reach": length("Search width", "Suchbreite", "A wider gap is no joint.", "Ein breiterer Spalt ist keine Fuge."),
        },
        over("none", "facing_gaps;to=@others;reach=@reach", (f("least") < P("least")) | (f("greatest") > P("most"))),
    ),
    Composite(
        "requirement-by-building-class",
        ("Requirement by building class", "Anforderung nach Gebäudeklasse"),
        (
            "The rating of a part, or another class it states, follows a table by the class of the building and the height of the storey.",
            "Der Feuerwiderstand eines Bauteils oder eine andere angegebene Klasse folgt einer Tabelle nach der Gebäudeklasse und der Höhe des Geschosses.",
        ),
        {
            "class": prop("Building class", "Gebäudeklasse", "The class, stated on the part or derived for it.", "Die Klasse, am Bauteil angegeben oder dafür abgeleitet.", optional=True),
            "height": prop("Height", "Höhe", "The height of the storey, measured or stated.", "Die Höhe des Geschosses, gemessen oder angegeben.", optional=True),
            "property": RATING,
            "requirements": table(
                "Requirements",
                "Anforderungen",
                "For each class and height one row with the least minutes, or the text allowed, `*` standing for any part of it; a row without a height holds beyond the last.",
                "Für jede Klasse und Höhe eine Zeile mit den Mindestminuten oder dem zulässigen Text, in dem `*` für jeden Teil steht; eine Zeile ohne Höhe gilt darüber hinaus.",
                ("class", "textPattern", True, "Building class", "Gebäudeklasse"),
                ("up_to", "quantity", False, "Height up to", "Höhe bis"),
                ("minutes", "number", False, "Least minutes", "Mindestminuten"),
                ("value", "textPattern", False, "Allowed text", "Zulässiger Text"),
            ),
        },
        implies(
            defined(lookup("requirements", "class", STEP, **ROW)),
            implies(defined(lookup("requirements", "minutes", STEP, **ROW)), coalesce(minutes(stated("property")), 0.0).called("minutes") >= lookup("requirements", "minutes", STEP, **ROW).called("needed"))
            & defined(lookup("requirements", "class", STEP, **ROW, value=coalesce(stated("property"), ""))).called("an allowed text")
            & coalesce(lookup("requirements", "up_to", STEP, **ROW, value=coalesce(stated("property"), "")), FAR).eq(coalesce(lookup("requirements", "up_to", STEP, **ROW), FAR)),
        ),
    ),
    Composite(
        "distance-or-rating",
        ("Distance or quality", "Abstand oder Merkmal"),
        (
            "Two objects keep a distance in plan, or one of them states a quality that makes up for it.",
            "Zwei Objekte halten im Grundriss einen Abstand, oder eines von ihnen gibt ein Merkmal an, das ihn ersetzt.",
        ),
        {
            "others": objects("Others", "Andere", "What it keeps a distance from.", "Wovon es Abstand hält."),
            "distance": length("Distance", "Abstand", "The least distance in plan.", "Der kleinste Abstand im Grundriss."),
            "property": QUALITY,
            "value": VALUE,
        },
        over("none", picked("others"), (m("distance;to=@anchor;projection=horizontal") < P("distance")) & ~has(stated("property")) & ~has(own("property"))),
    ),
    Composite(
        "extent-of-group",
        ("Size of several objects", "Ausdehnung mehrerer Objekte"),
        (
            "Several objects taken as one, a row of houses or a fire compartment, stay below a length, a width or an area.",
            "Mehrere Objekte zusammen, eine Häuserreihe oder ein Brandabschnitt, bleiben unter einer Länge, einer Breite oder einer Fläche.",
        ),
        {
            "of": objects("Objects", "Objekte", "What is taken together.", "Was zusammen genommen wird."),
            "way": steps("Path", "Weg", "The relationship steps from the checked object to them; all of them without it.", "Die Beziehungsschritte vom geprüften Objekt dorthin; ohne Angabe alle.", optional=True),
            "length": length("Greatest length", "Größte Länge", "The longer side.", "Die längere Seite.", optional=True),
            "width": length("Greatest width", "Größte Breite", "The shorter side.", "Die kürzere Seite.", optional=True),
            "height": length("Greatest height", "Größte Höhe", "From the lowest to the highest point.", "Vom tiefsten bis zum höchsten Punkt.", optional=True),
            "area": area("Greatest area", "Größte Fläche", "The area within the outline.", "Die Fläche innerhalb des Umrisses.", optional=True),
        },
        over(
            "all",
            "joined_outline;of=@of;path=@way",
            coalesce(f("length") <= P("length"), True) & coalesce(f("width") <= P("width"), True) & coalesce(f("height") <= P("height"), True) & coalesce(f("outer_area") <= P("area"), True),
        ),
    ),
    Composite(
        "stacked-separation",
        ("Walls above one another", "Wände übereinander"),
        (
            "A wall stands over others of its kind on the storey below, or on a slab with a rating.",
            "Eine Wand steht über anderen ihrer Art im Geschoss darunter oder auf einer Decke mit Feuerwiderstand.",
        ),
        {
            "walls": objects("Walls", "Wände", "The walls of its kind.", "Die Wände ihrer Art."),
            "slabs": objects("Slabs", "Decken", "The slabs between.", "Die Decken dazwischen."),
            "below": length("Search depth", "Suchtiefe", "How far below its foot a wall or slab counts: the thickness of the slab at least.", "Wie weit unter ihrem Fuß eine Wand oder Decke zählt: mindestens die Dicke der Decke."),
            "share": factor("Share without a wall below", "Anteil ohne Wand darunter", "The greatest share of its plan that may stand over nothing.", "Der größte Anteil ihres Grundrisses, der über keiner stehen darf."),
            "property": RATING,
            "minutes": factor("Minutes", "Minuten", "The rating a slab needs where the wall does not go on below it.", "Der Widerstand, den eine Decke braucht, wo die Wand darunter nicht weitergeht."),
        },
        (m("counterpart_uncovered_share;by=@walls;measure=plan_and_height;vertical=@below") <= P("share")).called("over a wall below")
        | over(
            "any",
            picked("slabs"),
            (call("abs", m("top") - m("bottom", of_subject=True)) <= P("below")) & (m("distance;to=@anchor;projection=horizontal") <= unit(0, "m")) & rated(stated("property")),
        ).called("on a rated slab"),
    ),
    Composite(
        "corner-distance",
        ("Openings at an inner corner", "Öffnungen an einer Innenecke"),
        (
            "Where two facades meet in an inner corner, openings on either side keep a distance, or one of them is rated.",
            "Wo zwei Fassaden in einer Innenecke zusammentreffen, halten Öffnungen auf beiden Seiten einen Abstand, oder eine von ihnen hat Feuerwiderstand.",
        ),
        {
            "openings": objects("Openings", "Öffnungen", "The windows, doors and openings of the facades.", "Die Fenster, Türen und Öffnungen der Fassaden."),
            "angle": angle("Turned by", "Verdreht um", "How far the two facades look apart at least to meet in a corner.", "Um wie viel die Fassaden mindestens auseinander blicken, um eine Ecke zu bilden."),
            "distance": length("Distance", "Abstand", "The least distance between two openings.", "Der kleinste Abstand zwischen zwei Öffnungen."),
            "property": RATING,
            "minutes": factor("Minutes", "Minuten", "The rating that makes up for the distance.", "Der Widerstand, der den Abstand ersetzt."),
        },
        over(
            "none",
            picked("openings"),
            (between_ways(LOOKS, SUBJECT_LOOKS) >= P("angle"))
            & (EAST * call("sin", SUBJECT_LOOKS) + NORTH * call("cos", SUBJECT_LOOKS) > unit(0, "m"))
            & (EAST * call("sin", LOOKS) + NORTH * call("cos", LOOKS) < unit(0, "m"))
            & (m("distance;to=@anchor") < P("distance"))
            & ~rated(stated("property"))
            & ~rated(own("property")),
        ),
    ),
    Composite(
        "enclosed-by-rated-parts",
        ("Enclosed by rated parts", "Umschlossen von geschützten Bauteilen"),
        (
            "Parts with a rating lie before a share of all the faces of an object, so that it is boxed in.",
            "Bauteile mit Feuerwiderstand liegen vor einem Anteil aller Seiten eines Objekts, sodass es umschlossen ist.",
        ),
        {
            "parts": objects("Enclosing parts", "Umschließende Bauteile", "The linings, walls and slabs around it.", "Die Bekleidungen, Wände und Decken darum."),
            "reach": length("Reach", "Reichweite", "How far from its faces they may lie.", "Wie weit vor seinen Seiten sie liegen dürfen."),
            "share": factor("Share", "Anteil", "The share of the surface of the box about it that has to be covered; 1 for all sides.", "Der Anteil der Oberfläche des Quaders um das Objekt, der bedeckt sein muss; 1 für alle Seiten."),
            "property": RATING,
            "minutes": factor("Minutes", "Minuten", "The least rating of the parts.", "Der kleinste Widerstand der Bauteile."),
        },
        over("sum", "facing_gaps;to=@parts;reach=@reach", over("sum", member("other"), when(rated(stated("property")), 1.0, 0.0)) * f("area")).called("covered area") >= SURFACE.called("surface") * P("share"),
    ),
    Composite(
        "facade-fire-barrier",
        ("Barriers in a facade", "Brandriegel in einer Fassade"),
        (
            "Barriers break the cavity or the insulation of a facade: the first above its foot, then one after another, and the last below its top, no farther apart than allowed.",
            "Riegel unterbrechen den Hohlraum oder die Dämmung einer Fassade: der erste über ihrem Fuß, dann einer nach dem anderen und der letzte unter ihrer Oberkante, nicht weiter auseinander als zulässig.",
        ),
        {
            "barriers": objects("Barriers", "Brandriegel", "The barriers.", "Die Riegel."),
            "way": steps("Path to the barriers", "Weg zu den Riegeln", "The relationship steps from the facade to them.", "Die Beziehungsschritte von der Fassade dorthin."),
            "interval": length("Interval", "Abstand", "The greatest clear distance up the facade.", "Der größte lichte Abstand in der Höhe."),
        },
        over(
            "all",
            "line_spacing;members=@barriers;member_path=@way;direction=0,0,1;gap=clear",
            coalesce(f("gap") <= P("interval"), True) & coalesce(f("start_gap") <= P("interval"), True) & coalesce(f("end_gap") <= P("interval"), True),
        ),
    ),
    Composite(
        "rating-compared",
        ("Rating against another", "Feuerwiderstand im Vergleich"),
        (
            "The minutes of a rating written as text are at least a share of those of the objects it belongs to, as a door in a wall.",
            "Die Minuten eines als Text angegebenen Feuerwiderstands sind mindestens ein Anteil derer der Objekte, zu denen es gehört, wie eine Tür in einer Wand.",
        ),
        {
            "property": RATING,
            "way": steps("Path to the others", "Weg zu den anderen", "The relationship steps to the objects compared with.", "Die Beziehungsschritte zu den Objekten, mit denen verglichen wird."),
            "others": objects("Others", "Andere", "Those of them that count.", "Die davon, die zählen."),
            "share": factor("Share", "Anteil", "Such as 0.5 for half as long; 1 for as long.", "Etwa 0,5 für halb so lang; 1 für gleich lang."),
        },
        over("none", along("@way"), coalesce(minutes(own("property")), 0.0) < coalesce(minutes(stated("property")), 0.0) * P("share"), where=chosen("others")),
    ),
    Composite(
        "area-and-length-limit",
        ("Area and length of a section", "Fläche und Länge eines Abschnitts"),
        (
            "A section stays below an area and below a length across.",
            "Ein Abschnitt bleibt unter einer Fläche und unter einer Länge quer hindurch.",
        ),
        {
            "area": area("Greatest area", "Größte Fläche", "The area of its plan.", "Die Fläche seines Grundrisses."),
            "length": length("Greatest length", "Größte Länge", "The longest distance between two of its points.", "Der längste Abstand zwischen zwei seiner Punkte."),
        },
        (m("plan_area") <= P("area")).called("small enough") & (m("plan_diameter") <= P("length")).called("short enough"),
    ),
    Composite(
        "device-at-penetration",
        ("A device where a run passes a part", "Ein Gerät an jeder Durchdringung"),
        (
            "Wherever a pipe or duct passes a part, a device sits at it, such as a fire damper or a collar.",
            "Überall, wo ein Rohr oder Kanal ein Bauteil durchquert, sitzt daran ein Gerät, etwa eine Brandschutzklappe oder eine Manschette.",
        ),
        {
            "hosts": objects("Parts", "Bauteile", "The rated walls and slabs.", "Die Wände und Decken mit Feuerwiderstand."),
            "devices": objects("Devices", "Geräte", "The dampers, collars and seals.", "Die Klappen, Manschetten und Abschottungen."),
            "reach": length("Reach", "Reichweite", "How near the device lies to the run and to the part.", "Wie nah das Gerät an der Leitung und am Bauteil liegt."),
        },
        over(
            "none",
            "embedded_stretches;in=@hosts",
            f("inside")
            & over(
                "none",
                member("other"),
                m("count_within;to=@devices;radius=@reach") >= 1,
            ),
        ).called("a device at each part")
        & (
            over("sum", picked("devices"), when((m("distance;to=@anchor") <= P("reach")) & (m("distance;to=@hosts") <= P("reach")), 1.0, 0.0)).called("devices")
            >= how_many("embedded_stretches;in=@hosts", f("inside")).called("parts passed")
        ),
    ),
    Composite(
        "host-thickness-at-penetration",
        ("Thickness of what a run passes", "Dicke des durchdrungenen Bauteils"),
        (
            "A wall or slab a pipe or duct passes has a least thickness, by a table of the size of the run.",
            "Eine Wand oder Decke, die ein Rohr oder Kanal durchquert, hat eine Mindestdicke, nach einer Tabelle zur Größe der Leitung.",
        ),
        {
            "hosts": objects("Parts", "Bauteile", "The walls and slabs it passes.", "Die Wände und Decken, die es durchquert."),
            "size": prop("Size", "Größe", "The size of the run, measured or stated.", "Die Größe der Leitung, gemessen oder angegeben."),
            "thicknesses": table(
                "Thicknesses",
                "Dicken",
                "The least thickness up to each size; a row without a size holds beyond the last.",
                "Die Mindestdicke bis zu jeder Größe; eine Zeile ohne Größe gilt darüber hinaus.",
                ("size", "quantity", False, "Size up to", "Größe bis"),
                ("thickness", "quantity", True, "Least thickness", "Kleinste Dicke"),
            ),
        },
        over(
            "none",
            "embedded_stretches;in=@hosts",
            f("inside") & over("any", member("other"), call("min", m("thickness;direction=across"), m("extent_z")) < lookup("thicknesses", "thickness", {"size": "upTo"}, size=own("size"))),
        ),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("fire")
PROPERTIES = {"rating": ("string", None), "class": ("string", None), "lining": ("string", None), "floor": ("quantity", "length"), "size": ("quantity", "length")}
s = SCENE
T = lambda of: {"type": "string", "value": of}  # noqa: E731
N = lambda of: {"type": "number", "value": of}  # noqa: E731
MEASURED = lambda name: {"type": "propertyReference", "propertySet": "axioval:measured", "property": name}  # noqa: E731
LENGTH = "IFCLENGTHMEASURE"


for name, x, wool, thick in (("wall of mineral wool", 0, "Mineral wool", 0.14), ("wall of foam", 4, "Polystyrene", 0.14), ("wall of thin wool", 8, "Mineral wool", 0.08)):
    s.put("IfcWall", name, s.box((x, x + 3), (0, 0.3), (0, 3)))
    s.layered(name, ("LoadBearing", "Concrete", 0.2), ("Insulation", wool, thick))

# Pipes through a wall 0.24 m and one 0.1 m thick, along y.
for name, x, thick, start, lining in (("pipe through a thick wall", 0, 0.24, 18.0, "wool"), ("pipe through a thin wall", 4, 0.1, 18.0, "wool"), ("pipe ending at the wall", 8, 0.24, 19.8, "none")):
    s.put("IfcWall", f"wall of {name}", s.box((x, x + 3), (20, 20 + thick), (0, 3)))
    s.put("IfcPipeSegment", name, s.swept([(x + 1.5, start, 1.5), (x + 1.5, 22, 1.5)], 0.05))
    s.states(name, lining=lining, size=(LENGTH, 0.1))
s.put("IfcDamper", "collar", s.box((1.4, 1.6), (19.95, 20.0), (1.4, 1.6)))

# Doors in frames with joints of 10 mm and of 30 mm.
for name, x, gap in (("leaf with a joint", 0, 0.01), ("leaf with a wide joint", 4, 0.03)):
    s.put("IfcDoor", name, s.box((x + gap, x + 1), (40, 40.05), (0, 2)))
    s.put("IfcMember", f"frame of {name}", s.box((x - 0.05, x), (40, 40.05), (0, 2)))

# Slabs of a building of class 5 on the second and the fifth storey.
for name, x, floor, rating in (("slab low", 0, 6.0, "REI 60"), ("slab high", 10, 15.0, "REI 90-M"), ("slab high and weak", 20, 15.0, "REI 60")):
    s.put("IfcSlab", name, s.box((x, x + 5), (60, 65), (0, 0.2)))
    s.states(name, rating=rating, floor=(LENGTH, floor), **{"class": "5"})

# Tanks near a wall: far, near, and near with a rated wall.
for name, x, gap, rating in (("tank far", 0, 6.0, ""), ("tank near", 40, 2.0, ""), ("tank near a rated wall", 80, 2.0, "REI 90")):
    s.put("IfcTank", name, s.box((x, x + 2), (80, 82), (0, 2)))
    s.put("IfcWall", f"wall by {name}", s.box((x + 2 + gap, x + 2.3 + gap), (80, 82), (0, 3)))
    if rating:
        s.states(f"wall by {name}", rating=rating)

# Rows of houses: three and six of them.
for name, x, count in (("short row", 0, 3), ("long row", 100, 6)):
    houses = [f"house {index} of {name}" for index in range(count)]
    for index, house in enumerate(houses):
        s.put("IfcBuildingElementProxy", house, s.box((x + 10 * index, x + 10 * index + 10), (100, 112), (0, 7)))
    s.root("IfcGroup", name, "$")
    s.relate("IfcRelAssignsToGroup", name, houses, parts_last=False)

# Walls on two storeys: above one another, and offset over a slab with and without a rating.
for name, x, offset, rating in (("wall above a wall", 0, 0.0, ""), ("wall over a rated slab", 20, 1.0, "REI 90"), ("wall over a plain slab", 40, 1.0, "")):
    s.put("IfcWall", f"below {name}", s.box((x + 3, x + 3.2), (120, 125), (0, 2.8)))
    s.put("IfcSlab", f"floor under {name}", s.box((x, x + 6), (120, 125), (2.8, 3.0)))
    s.put("IfcWall", name, s.box((x + 3 + offset, x + 3.2 + offset), (120, 125), (3.0, 5.8)))
    if rating:
        s.states(f"floor under {name}", rating=rating)

# L-shaped courts: windows 1 m and 6 m from the inner corner, and rated ones.
for name, x, off, rating in (("window near the corner", 0, 0.6, ""), ("window far from the corner", 40, 5.0, ""), ("rated window near the corner", 80, 0.6, "EI 90")):
    s.put("IfcWall", f"north facade by {name}", s.box((x, x + 12), (150, 150.3), (0, 3)))
    s.put("IfcWall", f"west facade by {name}", s.box((x - 0.3, x), (138, 150.3), (0, 3)))
    s.put("IfcWindow", name, s.box((x + off, x + off + 1), (150, 150.1), (1, 2)))
    s.put("IfcWindow", f"partner of {name}", s.box((x - 0.1, x), (149 - off, 150 - off), (1, 2)))
    if rating:
        s.states(name, rating=rating)

# Ducts boxed in on six sides, and on five.
for name, x, sides in (("boxed duct", 0, 6), ("half-boxed duct", 10, 5)):
    s.put("IfcDuctSegment", name, s.box((x, x + 1), (170, 170.4), (2, 2.4)))
    boards = [
        ((x, x + 1), (169.95, 169.98), (2, 2.4)), ((x, x + 1), (170.42, 170.45), (2, 2.4)),
        ((x - 0.05, x - 0.02), (170, 170.4), (2, 2.4)), ((x + 1.02, x + 1.05), (170, 170.4), (2, 2.4)),
        ((x, x + 1), (170, 170.4), (2.42, 2.45)), ((x, x + 1), (170, 170.4), (1.95, 1.98)),
    ]
    for index, board in enumerate(boards[:sides]):
        s.put("IfcCovering", f"board {index} of {name}", s.box(*board))
        s.states(f"board {index} of {name}", rating="EI 90")

# Facades 12 m high with barriers every 4 m, and with one alone.
for name, x, heights in (("facade with barriers", 0, (3.0, 6.0, 9.0)), ("facade with one barrier", 10, (3.0,))):
    s.put("IfcCurtainWall", name, s.box((x, x + 8), (190, 190.2), (0, 12)))
    barriers = [f"barrier {index} of {name}" for index in range(len(heights))]
    for barrier, z in zip(barriers, heights, strict=True):
        s.put("IfcBuildingElementPart", barrier, s.box((x, x + 8), (190, 190.2), (z, z + 0.2)))
    s.relate("IfcRelAggregates", name, barriers)

# Doors in rated walls.
for name, x, rating in (("door of the rating", 0, "EI2 90-C5"), ("door half as good", 4, "EI2 30-C5")):
    s.put("IfcWall", f"wall about {name}", s.box((x, x + 3), (210, 210.2), (0, 3)))
    s.put("IfcDoor", name, s.box((x + 1, x + 2), (210, 210.2), (0, 2.1)))
    s.states(name, rating=rating)
    s.states(f"wall about {name}", rating="REI 90")
    s.add(f"IFCRELCONNECTSELEMENTS('{s.guid('holds ' + name)}',$,$,$,$,#{s.ids[name]},#{s.ids['wall about ' + name]})")

# Sections: compact, and long.
for name, x, wide, deep in (("compact section", 0, 30, 30), ("long section", 40, 70, 10)):
    s.put("IfcSpace", name, s.box((x, x + wide), (230, 230 + deep), (0, 3)))

HOSTS = names("wall of pipe *")
TANK = {"others": names("wall by *"), "distance": q(5, "m"), "property": reads("rating"), "value": T("REI 90")}
CASES = [
    Case(
        "layer-material-rule",
        ["wall of mineral wool", "wall of foam", "wall of thin wool"],
        {"layers": rows({"layer": "Insulation", "thickness": q(0.12, "m")}), "materials": rows({"layer": "Insulation", "material": "Mineral*"}, {"layer": "Insulation", "material": "Glass*"})},
        fails=["wall of foam", "wall of thin wool"],
    ),
    Case("run-length-in-and-beside-host", ["pipe *"], {"hosts": HOSTS, "inside": q(0.2, "m")}, fails=["pipe through a thin wall"]),
    Case("run-length-in-and-beside-host", ["pipe *"], {"hosts": HOSTS, "beside": q(1.0, "m"), "property": reads("lining"), "value": T("wool")}, fails=["pipe ending at the wall"]),
    Case("run-length-in-and-beside-host", ["pipe *"], {"hosts": names("wall of pipe through *"), "needed": {"type": "boolean", "value": True}}, fails=["pipe ending at the wall"]),
    Case("extent-of-group", ["short row", "long row"], {"of": names("house *"), "way": path("axioval:relationship.group"), "height": q(6, "m")}, fails=["short row", "long row"]),
    Case("joint-width", ["leaf *"], {"others": names("frame *"), "least": q(0.005, "m"), "most": q(0.02, "m"), "reach": q(0.1, "m")}, fails=["leaf with a wide joint"]),
    Case(
        "requirement-by-building-class",
        ["slab low", "slab high*"],
        {"class": reads("class"), "height": reads("floor"), "property": reads("rating"), "requirements": rows({"class": "5", "up_to": q(7, "m"), "minutes": 30.0}, {"class": "5", "minutes": 90.0})},
        fails=["slab high and weak"],
    ),
    Case(
        "requirement-by-building-class",
        ["slab low", "slab high*"],
        {"class": reads("class"), "height": reads("floor"), "property": reads("rating"), "requirements": rows({"class": "5", "up_to": q(7, "m"), "value": "REI 60"}, {"class": "5", "value": "*-M"})},
        fails=["slab high and weak"],
    ),
    Case("distance-or-rating", ["tank *"], TANK, fails=["tank near"]),
    Case("extent-of-group", ["short row", "long row"], {"of": names("house *"), "way": path("axioval:relationship.group"), "length": q(50, "m")}, fails=["long row"]),
    Case(
        "stacked-separation",
        ["wall above a wall", "wall over *"],
        {"walls": names("below *"), "slabs": names("floor under *"), "below": q(0.25, "m"), "share": N(0.05), "property": reads("rating"), "minutes": N(90.0)},
        fails=["wall over a plain slab"],
    ),
    Case(
        "corner-distance",
        ["window *", "rated window *"],
        {"openings": names("partner *"), "angle": q(60, "deg"), "distance": q(5, "m"), "property": reads("rating"), "minutes": N(90.0)},
        fails=["window near the corner"],
    ),
    Case("enclosed-by-rated-parts", ["boxed duct", "half-boxed duct"], {"parts": names("board *"), "reach": q(0.05, "m"), "share": N(0.99), "property": reads("rating"), "minutes": N(90.0)}, fails=["half-boxed duct"]),
    Case("facade-fire-barrier", ["facade with *"], {"barriers": names("barrier *"), "way": path("axioval:relationship.aggregation"), "interval": q(4, "m")}, fails=["facade with one barrier"]),
    Case("rating-compared", ["door of the rating", "door half as good"], {"property": reads("rating"), "way": path("axioval:relationship.connection"), "others": names("wall about *"), "share": N(0.5)}, fails=["door half as good"]),
    Case("area-and-length-limit", ["compact section", "long section"], {"area": q(1600, "m2"), "length": q(60, "m")}, fails=["long section"]),
    Case("device-at-penetration", ["pipe through *"], {"hosts": HOSTS, "devices": names("collar"), "reach": q(0.06, "m")}, fails=["pipe through a thin wall"]),
    Case(
        "host-thickness-at-penetration",
        ["pipe *"],
        {"hosts": HOSTS, "size": reads("size"), "thicknesses": rows({"size": q(0.05, "m"), "thickness": q(0.1, "m")}, {"thickness": q(0.2, "m")})},
        fails=["pipe through a thin wall"],
    ),
]
