# Accessibility, DIN 18040-1 / Barrierefreiheit, DIN 18040-1

This package covers the edition DIN 18040-1:2010-10, which the German model list of
technical building rules (MVV TB 2025/1) names with its date. According to the
publisher's register, read on 2026-12-29, DIN 18040-1:2027-01 has replaced it. Its text
has not been compared, so these rules make no statement about it.

| Rule | Looks at | Requires |
| --- | --- | --- |
| `turning-maneuvering-1500` | spaces marked accessible, or assigned | a free area of 1.50 m by 1.50 m |
| `meeting-wheelchair-person-1500` | spaces assigned to this case | a free area of 1.50 m by 1.50 m |
| `meeting-two-wheelchairs-1800` | spaces assigned to this case | a free area of 1.80 m by 1.80 m |
| `straight-route-1200` | spaces assigned to this case | a width of 1.20 m |
| `accessible-door-clear-opening-900` | doors marked accessible, or assigned | a clear width of 0.90 m |
| `accessible-door-intent` | doors assigned to an accessible route | to be marked accessible |

What counts as marked is told by the mapping supplied with the model; in IFC it is
`HandicapAccessible`. Whether people meet or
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

Dieses Paket gilt für die Ausgabe DIN 18040-1:2010-10, die die Muster-Verwaltungsvorschrift
Technische Baubestimmungen (MVV TB 2025/1) mit Datum nennt. Nach dem Verzeichnis des
Verlags, gelesen am 2026-12-29, ist sie durch DIN 18040-1:2027-01 ersetzt. Deren Text
wurde nicht verglichen; zu ihr sagen diese Regeln nichts aus.

Was als barrierefrei gekennzeichnet gilt, sagt die Zuordnung, die mit dem Modell
angegeben wird; in IFC ist es `HandicapAccessible`. Ob sich Menschen
begegnen oder wenden, steht in keinem Modell; diese Fälle ordnet ein Projekt über
die oben genannten Klassifikationscodes zu. Die Maße verweisen auf die Abschnitte
4.3.2 und 4.3.3.2 der DIN 18040-1:2010-10. Die Höhe von 2,00 m und der Abzug von
0,10 m für die Türzarge sind Werte dieses Profils. Die Wegregel misst den Raum,
nicht was darin steht. Das Paket ersetzt keine Prüfung der Norm.
