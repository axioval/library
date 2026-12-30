# City model mapping / Zuordnung für Stadtmodelle

How CityJSON and CityGML models state the roles and properties of the
[vocabulary](../vocabulary/). The engine reads both as the same objects.

```bash
axioval check --model district.city.json --mapping mapping-city-0.4.0.mcs …
```

| Role | Recognised by |
| --- | --- |
| space | `BuildingRoom` |
| wall, slab | a `BuildingConstructiveElement` of the class `wall` or `slab` |
| railing | a `BuildingInstallation` of the class `railing` |
| compartment boundary, accessible space | the attributes `Compartmentation` and `HandicapAccessible` |

The standards leave the values of `class` to each project; these are the English
words. An element without a class may be anything, so its role stays open. Neither
standard has an attribute for fire rating, compartments or access. The mapping reads
them under the names that converters from IFC keep.

Generic attributes of CityGML know no truth values. A mark stated there as a number
or a word cannot be read as one, and leaves the role open.

Not stated, and so not evaluated in a city model:

| Role or property | Why |
| --- | --- |
| door, window, accessible door, fire exit, smoke door | faces of the building, no objects of their own |
| opening, protected opening, opening area | no object; a wall's faces show the hole |
| handrail, stair flight | no class of either tells them from a railing or a stair |
| service | installations and equipment have no common class |
| self-closing, overall width | properties of doors |

## Deutsch

Wie CityJSON- und CityGML-Modelle die Rollen und Eigenschaften des Vokabulars
angeben. Die Werte von `class` legt jedes Projekt selbst fest; erwartet werden die
englischen Wörter. Ein Bauteil ohne Klasse kann alles sein, seine Rolle bleibt offen.
Türen, Fenster und Öffnungen sind in Stadtmodellen Flächen des Gebäudes und keine
eigenen Objekte. Regeln zu ihnen werden dort nicht ausgewertet.
