# IFC mapping / IFC-Zuordnung

How IFC2x3, IFC4 and IFC4.3 models state the roles and properties of the
[vocabulary](../vocabulary/). Supply it with the models:

```bash
axioval check --model building.ifc --mapping mapping-ifc-0.4.0.mcs …
```

| Role | Recognised by |
| --- | --- |
| wall, slab, opening, door, window, railing, stair flight, service, space | the class and its subtypes; a service is any `IfcDistributionElement` |
| handrail | a railing of the type `HANDRAIL` |
| fire exit, smoke door | a door with `FireExit` or `SmokeStop` |
| compartment boundary | a wall or slab with `Compartmentation` |
| accessible space, accessible door | `HandicapAccessible` |

The marks are read from any property set, since models also state them in sets of
their own. Every role and property of the vocabulary is covered.

Classes that nearly are one are not: a curtain wall is no wall, a covering no slab,
the whole stair no flight. Where a model names things otherwise, such as a gate
exported as a proxy, a mapping of the office or the project adds it, supplied after
this one.

## Deutsch

Wie Modelle in IFC2x3, IFC4 und IFC4.3 die Rollen und Eigenschaften des Vokabulars
angeben. Die Kennzeichnungen werden aus jedem Eigenschaftssatz gelesen. Benennt ein
Modell etwas anders, ergänzt es eine Zuordnung des Büros oder des Projekts, die nach
dieser angegeben wird.
