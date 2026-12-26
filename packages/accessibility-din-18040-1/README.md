# Accessibility, DIN 18040-1 / Barrierefreiheit, DIN 18040-1

| Rule | Looks at | Requires |
| --- | --- | --- |
| `turning-maneuvering-1500` | spaces marked accessible, or assigned | a free area of 1.50 m by 1.50 m |
| `meeting-wheelchair-person-1500` | spaces assigned to this case | a free area of 1.50 m by 1.50 m |
| `meeting-two-wheelchairs-1800` | spaces assigned to this case | a free area of 1.80 m by 1.80 m |
| `straight-route-1200` | spaces assigned to this case | a width of 1.20 m |
| `accessible-door-clear-opening-900` | doors marked accessible, or assigned | a clear width of 0.90 m |
| `accessible-door-intent` | doors assigned to an accessible route | `HandicapAccessible` |

Marked accessible means `HandicapAccessible` in the model. Whether people meet or
turn somewhere is not in a model, so those cases are assigned by a classification
in the system `DIN 18040-1:2010-10 / Axioval applicability profile`:
`movement-area.turning-maneuvering`, `movement-area.meeting-wheelchair-person`,
`movement-area.meeting-two-wheelchairs`,
`route.straight-no-direction-change-or-encounter` and `accessible-door`.

The dimensions cite clauses 4.3.2 and 4.3.3.2 of DIN 18040-1:2010-10. The height
of 2.00 m in which a movement area must be free, and the 0.10 m taken off a door's
overall width where the model does not describe its leaves, are values of this
profile. The route rule measures the space and not what stands in it.

## Deutsch

Als barrierefrei gilt, was im Modell `HandicapAccessible` trägt. Ob sich Menschen
begegnen oder wenden, steht in keinem Modell; diese Fälle ordnet ein Projekt über
die oben genannten Klassifikationscodes zu. Die Maße verweisen auf die Abschnitte
4.3.2 und 4.3.3.2 der DIN 18040-1:2010-10. Die Höhe von 2,00 m und der Abzug von
0,10 m für die Türzarge sind Werte dieses Profils. Die Wegregel misst den Raum,
nicht was darin steht. Das Paket ersetzt keine Prüfung der Norm.
