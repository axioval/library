# IFC mapping / IFC-Zuordnung

How IFC2x3, IFC4 and IFC4.3 models state the roles and properties of the
[vocabulary](../vocabulary/). Supply it with the models:

```bash
axioval check --model building.ifc --mapping mapping-ifc-0.4.0.mcs …
```

| Role | Recognised by |
| --- | --- |
| wall, slab, column, beam, footing, covering, opening, door, window, railing, stair, stair flight, ramp, ramp flight, space, storey, building | the class of that name and its subtypes |
| service; duct, pipe or cable run; fitting | `IfcDistributionElement`; `IfcFlowSegment`; `IfcFlowFitting` |
| earthworks fill | `IfcEarthworksFill`, since IFC4.3 |
| handrail | a railing of the type `HANDRAIL` |
| fire exit, smoke door | a door with `FireExit` or `SmokeStop` |
| compartment boundary | a wall or slab with `Compartmentation` |
| accessible space, accessible door | `HandicapAccessible` |

The marks are read from any property set, since models also state them in sets of
their own. The thickness is the `Width` of `Qto_WallBaseQuantities` and the `Depth` of
`Qto_SlabBaseQuantities`, the nominal cover is `ConcreteCover`.

Not stated, and so not evaluated in an IFC model:

| Role or property | Why |
| --- | --- |
| prestressed, soil class | IFC has no property for either. Models state them under names of their own, which a mapping of the office or the project tells |
| earthworks fill before IFC4.3 | no class |

Classes that nearly are one are not: a curtain wall is no wall, a covering no slab,
the whole stair no flight, a pile no footing. Where a model names things otherwise, such as a gate
exported as a proxy, a mapping of the office or the project adds it, supplied after
this one.

## Deutsch

Wie Modelle in IFC2x3, IFC4 und IFC4.3 die Rollen und Eigenschaften des Vokabulars
angeben. Die Kennzeichnungen werden aus jedem Eigenschaftssatz gelesen. Für
Vorspannung und Bodenklasse hat IFC keine Eigenschaft, für den Erdauftrag erst ab
IFC4.3 eine Klasse; Regeln dazu werden sonst nicht ausgewertet. Benennt ein
Modell etwas anders, ergänzt es eine Zuordnung des Büros oder des Projekts, die nach
dieser angegeben wird.
