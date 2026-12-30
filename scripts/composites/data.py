"""Composites for model data and handover (axioval/library#18)."""

from kit import (
    Case,
    Composite,
    E,
    P,
    Scene,
    along,
    call,
    coalesce,
    date,
    defined,
    f,
    factor,
    flag,
    implies,
    length,
    lookup,
    m,
    over,
    own,
    path,
    prop,
    q,
    quantity,
    read,
    reads,
    rows,
    stated,
    steps,
    table,
    unit,
    whole,
    words,
)


def fact(name: str) -> E:
    """What the file an object comes from says about itself."""
    return read("axioval:source", name)


def as_agreed(parameter: str, name: str) -> E:
    return implies(defined(P(parameter)), coalesce(fact(name).eq(P(parameter)), False)).called(f"{name} as agreed")


def months_after(day: E, months: E) -> E:
    return E({"kind": "addMonths", "operand": day.node, "months": months.node})


def days_between(first: E, second: E) -> E:
    return E({"kind": "daysBetween", "from": first.node, "to": second.node})


def like(text: E, pattern: E) -> E:
    return E({"kind": "compare", "operator": "like", "left": text.node, "right": pattern.node})


NAMED = {"name": coalesce(f("name"), f("identification"), "")}
ON = P("on")
START = m("bottom_above_level;path=@way")

COMPOSITES = [
    Composite(
        "file-facts",
        ("Facts of the file", "Angaben der Datei"),
        (
            "The file a model comes from has the schema, the unit of length and the reference system agreed, and is no larger than allowed. One object is enough to check.",
            "Die Datei, aus der ein Modell kommt, hat das vereinbarte Schema, die vereinbarte Längeneinheit und das vereinbarte Bezugssystem und ist nicht größer als zulässig. Ein Objekt genügt zur Prüfung.",
        ),
        {
            "schema": words("Schema", "Schema", "Such as `IFC4X3`.", "Etwa `IFC4X3`.", optional=True),
            "view": words("View definition", "Modellansicht", "Such as `ReferenceView`.", "Etwa `ReferenceView`.", optional=True),
            "unit": words("Unit of length", "Längeneinheit", "As the file states it, such as `m`.", "Wie die Datei sie angibt, etwa `m`.", optional=True),
            "system": words("Reference system", "Bezugssystem", "Such as `EPSG:25832`.", "Etwa `EPSG:25832`.", optional=True),
            "size": whole("Greatest size", "Größte Dateigröße", "In bytes.", "In Bytes.", optional=True),
        },
        as_agreed("schema", "schema") & as_agreed("view", "viewDefinition") & as_agreed("unit", "lengthUnit") & as_agreed("system", "coordinateReferenceSystem") & implies(defined(P("size")), fact("fileSize") <= P("size")).called("small enough"),
    ),
    Composite(
        "date-interval",
        ("Interval between dates", "Zeitraum zwischen Daten"),
        (
            "From one date an object states to another pass at least, or at most, so many days or months, as between inspections or for a warranty.",
            "Von einem Datum, das ein Objekt angibt, bis zu einem anderen vergehen mindestens oder höchstens so viele Tage oder Monate, wie zwischen Prüfungen oder bei einer Gewährleistung.",
        ),
        {
            "first": prop("First date", "Erstes Datum", "Such as the last inspection.", "Etwa die letzte Prüfung."),
            "second": prop("Second date", "Zweites Datum", "Such as the next inspection.", "Etwa die nächste Prüfung."),
            "months": whole("Months at most", "Monate höchstens", "The second date comes no later.", "Das zweite Datum kommt nicht später.", optional=True),
            "least_months": whole("Months at least", "Monate mindestens", "The second date comes no earlier.", "Das zweite Datum kommt nicht früher.", optional=True),
            "earliest": date("Not before", "Nicht vor", "The first date comes no earlier, such as a milestone.", "Das erste Datum liegt nicht davor, etwa ein Meilenstein.", optional=True),
            "latest": date("Not after", "Nicht nach", "The second date comes no later.", "Das zweite Datum liegt nicht danach.", optional=True),
            "least": whole("Days at least", "Tage mindestens", "From the first to the second.", "Vom ersten bis zum zweiten.", optional=True),
            "most": whole("Days at most", "Tage höchstens", "From the first to the second.", "Vom ersten bis zum zweiten.", optional=True),
        },
        implies(defined(P("months")), stated("second") <= months_after(stated("first"), P("months"))).called("soon enough")
        & implies(defined(P("least_months")), stated("second") >= months_after(stated("first"), P("least_months"))).called("late enough")
        & implies(defined(P("earliest")), stated("first") >= P("earliest")).called("not before the earliest day")
        & implies(defined(P("latest")), stated("second") <= P("latest")).called("not after the latest day")
        & implies(defined(P("least")), days_between(stated("first"), stated("second")) >= P("least"))
        & implies(defined(P("most")), days_between(stated("first"), stated("second")) <= P("most")),
    ),
    Composite(
        "documents-and-approvals",
        ("Documents and approvals", "Dokumente und Zulassungen"),
        (
            "An object refers to a document of a kind that is valid on a date, and to an approval of a status.",
            "Ein Objekt verweist auf ein Dokument einer Art, das an einem Datum gültig ist, und auf eine Zulassung mit einem Status.",
        ),
        {
            "needed": flag("Document needed", "Dokument nötig", "Whether a document is asked for, or an approval alone.", "Ob ein Dokument verlangt ist oder nur eine Zulassung.", default={"type": "boolean", "value": True}),
            "documents": table("Documents", "Dokumente", "The names any of which will do, `*` standing for any part.", "Die Namen, von denen einer genügt, `*` steht für jeden Teil.", ("name", "textPattern", True, "Name", "Name"), optional=True),
            "on": date("Valid on", "Gültig am", "The date the document has to be valid on.", "Das Datum, an dem das Dokument gültig sein muss.", optional=True),
            "approval": words("Status of the approval", "Status der Zulassung", "Such as `approved`.", "Etwa `approved`.", optional=True),
        },
        (
            ~P("needed")
            | over(
                "any",
                "documents",
                defined(lookup("documents", "name", **NAMED)) & coalesce(f("valid_from") <= ON, True) & coalesce(f("valid_until") >= ON, True),
            )
        ).called("a valid document")
        & implies(defined(P("approval")), over("any", "approvals", coalesce(f("status").eq(P("approval")), False))).called("an approval"),
    ),
    Composite(
        "code-in-catalogue",
        ("Code from a list", "Schlüssel aus einer Liste"),
        (
            "A code or name an object states is one of an agreed list.",
            "Ein Schlüssel oder Name, den ein Objekt angibt, ist einer aus einer vereinbarten Liste.",
        ),
        {
            "property": prop("Property", "Merkmal", "The code the object states.", "Der Schlüssel, den das Objekt angibt."),
            "codes": table("Codes", "Schlüssel", "A row for each code, `*` standing for any part.", "Eine Zeile je Schlüssel, `*` steht für jeden Teil.", ("code", "textPattern", True, "Code", "Schlüssel")),
        },
        defined(lookup("codes", "code", code=coalesce(stated("property"), ""))),
    ),
    Composite(
        "element-in-storey",
        ("Element within its storey", "Bauteil in seinem Geschoss"),
        (
            "An element begins near the level of its storey and ends no higher than the next one.",
            "Ein Bauteil beginnt nahe der Höhe seines Geschosses und endet nicht über dem nächsten.",
        ),
        {
            "way": steps("Path to the storey", "Weg zum Geschoss", "The relationship steps to its storey.", "Die Beziehungsschritte zu seinem Geschoss."),
            "low": length("Lowest beginning", "Tiefster Anfang", "Above the level, negative below it.", "Über der Geschosshöhe, negativ darunter."),
            "high": length("Highest beginning", "Höchster Anfang", "Above the level.", "Über der Geschosshöhe."),
            "tolerance": length("Tolerance at the top", "Toleranz oben", "How far it may reach above the next level.", "Wie weit es über das nächste Geschoss reichen darf.", default=unit(0, "m")),
        },
        ((START >= P("low")) & (START <= P("high"))).called("beginning at its storey")
        & coalesce(START + m("extent_z") <= over("min", along("@way"), m("level_height")) + P("tolerance"), True).called("ending at the next"),
    ),
    Composite(
        "sound-bodies",
        ("Sound bodies", "Fehlerfreie Körper"),
        (
            "The body of an object is closed, of no more pieces than allowed, and no face crosses another or has no area.",
            "Der Körper eines Objekts ist geschlossen, aus höchstens so vielen Stücken wie zulässig, und keine Fläche schneidet eine andere oder ist ohne Inhalt.",
        ),
        {
            "pieces": whole("Greatest number of pieces", "Größte Anzahl Stücke", "Parts that do not touch.", "Teile, die sich nicht berühren.", default={"type": "integer", "value": 1}),
        },
        over("all", "body_quality", f("closed").called("closed") & (f("pieces") <= P("pieces")).called("in one piece") & (f("crossings") <= 0).called("without crossing faces") & (f("flat_faces") <= 0).called("without flat faces")),
    ),
    Composite(
        "text-pattern-from-properties",
        ("Name built from others", "Name aus anderen Angaben"),
        (
            "A number or name is built from that of an object it belongs to, such as its storey, a separator and a part of its own.",
            "Eine Nummer oder ein Name setzt sich zusammen aus der eines Objekts, zu dem es gehört, etwa seines Geschosses, einem Trennzeichen und einem eigenen Teil.",
        ),
        {
            "name": prop("Name", "Name", "The number or name that is checked.", "Die Nummer oder der Name, der geprüft wird."),
            "way": steps("Path to the other object", "Weg zum anderen Objekt", "The relationship steps to it, such as to the storey.", "Die Beziehungsschritte dorthin, etwa zum Geschoss."),
            "part": prop("Its part", "Dessen Teil", "What the other object states.", "Was das andere Objekt angibt."),
            "separator": words("Separator", "Trennzeichen", "What stands between.", "Was dazwischensteht.", optional=True),
            "rest": prop("Own part", "Eigener Teil", "What follows; anything without it.", "Was folgt; ohne Angabe Beliebiges.", optional=True),
        },
        over("any", along("@way"), like(own("name"), call("concat", stated("part"), coalesce(P("separator"), ""), coalesce(own("rest"), "*")))),
    ),
    Composite(
        "property-by-size",
        ("Property above a size", "Merkmal ab einer Größe"),
        (
            "An object above a size, measured or stated, states a property, and the value asked for.",
            "Ein Objekt über einer Größe, gemessen oder angegeben, gibt ein Merkmal an und den verlangten Wert.",
        ),
        {
            "size": prop("Size", "Größe", "What decides.", "Was entscheidet."),
            "above": quantity("Above", "Über", "The size above which it is needed.", "Die Größe, ab der es verlangt ist."),
            "property": prop("Property", "Merkmal", "What the object has to state.", "Was das Objekt angeben muss."),
            "value": words("Value", "Wert", "What it has to state; anything without it.", "Was es angeben muss; ohne Angabe Beliebiges.", optional=True),
        },
        implies(stated("size") > P("above"), defined(stated("property")) & coalesce(stated("property").eq(P("value")), True)),
    ),
    Composite(
        "stated-against-measured",
        ("Stated against measured", "Angegeben gegen gemessen"),
        (
            "A quantity an object states agrees with the one measured on its body, within a share of it or an amount.",
            "Eine Menge, die ein Objekt angibt, stimmt mit der an seinem Körper gemessenen überein, bis auf einen Anteil davon oder einen Betrag.",
        ),
        {
            "stated": prop("Stated", "Angegeben", "The quantity the object states.", "Die Menge, die das Objekt angibt."),
            "measured": prop("Measured", "Gemessen", "The measured value, such as `volume`.", "Der gemessene Wert, etwa `volume`."),
            "share": factor("Share", "Anteil", "Of the measured value, such as 0.02.", "Des gemessenen Werts, etwa 0,02.", default={"type": "number", "value": 0.0}),
            "amount": quantity("Amount", "Betrag", "In place of the share.", "Statt des Anteils.", optional=True),
        },
        call("abs", stated("stated").called("stated") - stated("measured").called("measured")) <= coalesce(P("amount"), stated("measured") * P("share")),
    ),
]

# What tests them -------------------------------------------------------------

SCENE = Scene("data")
PROPERTIES = {
    "last": ("date", None), "next": ("date", None), "code": ("string", None), "number": ("string", None), "tag": ("string", None),
    "seal": ("string", None), "volume": ("quantity", "volume"),
}
s = SCENE
T = lambda of: {"type": "string", "value": of}  # noqa: E731
I = lambda of: {"type": "integer", "value": of}  # noqa: E731, E741
MEASURED = lambda name: {"type": "propertyReference", "propertySet": "axioval:measured", "property": name}  # noqa: E731

s.token("IfcBuildingElementProxy", "any object")

# Extinguishers inspected after two years, and after three.
for name, last, following in (("extinguisher inspected in time", "2024-03-31", "2026-03-31"), ("extinguisher inspected late", "2024-03-31", "2027-03-31")):
    s.token("IfcFireSuppressionTerminal", name)
    s.states(name, last=("IFCDATE", last), next=("IFCDATE", following))

# Doors with a valid certificate and an approval, with an expired one, and with none.
for name in ("door with a certificate", "door with an expired certificate", "door without papers"):
    s.put("IfcDoor", name, s.box((40 + len(s.ids), 41 + len(s.ids)), (0, 0.1), (0, 2)))
for name, until, status in (("door with a certificate", "2030-06-30", "approved"), ("door with an expired certificate", "2024-12-31", "refused")):
    sheet = s.add(f"IFCDOCUMENTINFORMATION('Z-{until[:4]}','Certificate',$,$,$,$,$,$,$,$,$,$,$,$,'{until}',$,$)")
    s.add(f"IFCRELASSOCIATESDOCUMENT('{s.guid('papers of ' + name)}',$,$,$,(#{s.ids[name]}),#{sheet})")
    approval = s.add(f"IFCAPPROVAL('A-{until[:4]}','Type approval',$,'2023-03-01T10:00:00','{status}',$,$,$,$)")
    s.add(f"IFCRELASSOCIATESAPPROVAL('{s.guid('approval of ' + name)}',$,$,$,(#{s.ids[name]}),#{approval})")

# Two storeys 3 m apart, columns on them, and rooms numbered by them.
s.root("IfcBuilding", "house", "$", "#13", "$", "$", ".ELEMENT.", "$", "$", "$")
for number, height in (("01", 0.0), ("02", 3.0)):
    place = s.placed(0, 0, height)
    s.root("IfcBuildingStorey", f"storey {number}", "$", place, "$", "$", ".ELEMENT.", repr(height))
    s.states(f"storey {number}", tag=number)
s.relate("IfcRelAggregates", "house", ["storey 01", "storey 02"])
for name, x, low, high in (("column of one storey", 0, 0.0, 2.9), ("column through two storeys", 2, 0.0, 5.0), ("column begun too high", 4, 1.0, 2.9)):
    s.put("IfcColumn", name, s.box((x, x + 0.3), (20, 20.3), (low, high)))
s.relate("IfcRelContainedInSpatialStructure", "storey 01", ["column of one storey", "column through two storeys", "column begun too high"], parts_last=False)
rooms = (("room numbered right", "01.12", "12"), ("room of another storey", "02.13", "13"), ("room numbered wrong", "01.15", "14"))
for index, (name, stated_, tag) in enumerate(rooms):
    s.put("IfcSpace", name, s.box((10 * index, 10 * index + 4), (40, 44), (0, 2.5)))
    s.states(name, number=stated_, tag=tag)
s.relate("IfcRelAggregates", "storey 01", [name for name, _, _ in rooms])

# A closed box, one without its lid, and two boxes in one body.
BOX = [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]


def corners(x: float) -> list[tuple[float, float, float]]:
    return [(x + a, 60.0 + b, c) for c in (0.0, 1.0) for a, b in ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))]


s.put("IfcBuildingElementProxy", "sound body", s.mesh(corners(0), BOX))
s.put("IfcBuildingElementProxy", "open body", s.mesh(corners(5), BOX[:-1]))
s.put("IfcBuildingElementProxy", "body in two pieces", s.mesh(corners(10) + corners(15), BOX + [tuple(corner + 8 for corner in face) for face in BOX]))

# Windows: small, large with safety glass, and large without a word of it.
for name, x, wide, seal in (("small window", 0, 1.0, ""), ("large window with safety glass", 5, 3.0, "safety"), ("large window of unknown glass", 10, 3.0, "")):
    s.put("IfcWindow", name, s.box((x, x + wide), (80, 80.1), (1, 2)))
    if seal:
        s.states(name, seal=seal)

# Blocks of 6 m3 that state 6.05 m3 and 8 m3.
for name, x, volume in (("block stated right", 0, 6.05), ("block stated wrong", 5, 8.0)):
    s.put("IfcBuildingElementProxy", name, s.box((x, x + 2), (100, 103), (0, 1)))
    s.states(name, volume=("IFCVOLUMEMEASURE", volume))

PAPERS = {"documents": rows({"name": "Certificate*"}, {"name": "Declaration*"})}
CASES = [
    Case("file-facts", ["any object"], {"schema": T("IFC4X3"), "size": I(1_000_000)}),
    Case("file-facts", ["any object"], {"schema": T("IFC4")}, fails=["any object"]),
    Case("file-facts", ["any object"], {"view": T("ReferenceView")}),
    Case("file-facts", ["any object"], {"system": T("EPSG:25832")}, fails=["any object"]),
    Case("date-interval", ["extinguisher *"], {"first": reads("last"), "second": reads("next"), "months": I(24)}, fails=["extinguisher inspected late"]),
    Case("date-interval", ["extinguisher *"], {"first": reads("last"), "second": reads("next"), "least": I(800)}, fails=["extinguisher inspected in time"]),
    Case("date-interval", ["extinguisher *"], {"first": reads("last"), "second": reads("next"), "earliest": {"type": "date", "value": "2024-01-01"}, "latest": {"type": "date", "value": "2026-12-31"}}, fails=["extinguisher inspected late"]),
    Case("documents-and-approvals", ["door with*"], PAPERS | {"on": {"type": "date", "value": "2026-12-30"}}, fails=["door with an expired certificate", "door without papers"]),
    Case("documents-and-approvals", ["door with*"], {"needed": {"type": "boolean", "value": False}, "approval": T("approved")}, fails=["door with an expired certificate", "door without papers"]),
    Case("code-in-catalogue", ["storey *"], {"property": reads("tag"), "codes": rows({"code": "01"}, {"code": "UG*"})}, fails=["storey 02"]),
    Case("element-in-storey", ["column *"], {"way": path("axioval:relationship.containment:backward"), "low": q(-0.3, "m"), "high": q(0.3, "m")}, fails=["column through two storeys", "column begun too high"]),
    Case("sound-bodies", ["sound body", "open body", "body in two pieces"], {}, fails=["open body", "body in two pieces"]),
    Case("text-pattern-from-properties", ["room *"], {"name": reads("number"), "way": path("axioval:relationship.aggregation:backward"), "part": reads("tag"), "separator": T(".")}, fails=["room of another storey"]),
    Case("text-pattern-from-properties", ["room *"], {"name": reads("number"), "way": path("axioval:relationship.aggregation:backward"), "part": reads("tag"), "separator": T("."), "rest": reads("tag")}, fails=["room of another storey", "room numbered wrong"]),
    Case("property-by-size", ["small window", "large window *"], {"size": MEASURED("extent_x"), "above": q(2, "m"), "property": reads("seal"), "value": T("safety")}, fails=["large window of unknown glass"]),
    Case("stated-against-measured", ["block stated *"], {"stated": reads("volume"), "measured": MEASURED("volume"), "share": {"type": "number", "value": 0.02}}, fails=["block stated wrong"]),
]
