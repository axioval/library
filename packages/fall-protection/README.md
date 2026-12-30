# Fall protection / Absturzsicherung

An editable example policy. It is no building code and no substitute for one.

| Rule | Looks at | Requires |
| --- | --- | --- |
| `floor-edge-guarded` | slabs: the outer edge and that of every opening | a railing or wall as high as the fall asks for |
| `railing-openings` | railings but handrails | no opening a sphere of 0.12 m passes, and no wider gap below |
| `railing-footholds` | railings but handrails | nothing to stand on between 0.15 m and 0.60 m |
| `flight-side-guarded` | flights, straight or winding: both sides | a railing or wall as high above the pitch line as the fall asks for; a handrail alone is none |
| `stair-handrail` | flights that rise more than 0.50 m | a handrail from 0.80 m to 1.15 m above the pitch line |
| `window-sill` | windows of storeys more than 1 m above the ground | a sill of 0.80 m, or a railing before the window |

A fall of up to 1 m needs no guard, one of up to 12 m a guard of 0.90 m, a deeper one
1.10 m. These limits and all others are set once, with their names and units, in
[Limits.pkl](Limits.pkl): change them there and build the package again.

A slab may have any outline, with notches, holes and curves, and lie in any direction.
The tests hold one building as modelled, far from the origin and turned by 33.7
degrees, and expect the same answers of all three. Where the body of a railing cannot be
read, the rule stays open and says so. A railing the model draws no body for at all
counts as not there.

The rules do not see a cover laid over an opening, a net, or a guard the model
states neither as a railing nor as a wall. The fall below a window is taken as the height of its storey
above the ground, which lies at height 0 of the model unless `Limits.pkl` says
otherwise.

## Deutsch

Eine bearbeitbare Beispielvorgabe, keine Bauvorschrift und kein Ersatz dafür.

| Regel | Betrachtet | Verlangt |
| --- | --- | --- |
| `floor-edge-guarded` | Decken: die Außenkante und die jeder Öffnung | ein Geländer oder eine Wand, so hoch, wie es der Absturz verlangt |
| `railing-openings` | Geländer außer Handläufen | keine Öffnung, durch die eine Kugel von 0,12 m passt, und keinen breiteren Spalt darunter |
| `railing-footholds` | Geländer außer Handläufen | nichts zum Daraufstehen zwischen 0,15 m und 0,60 m |
| `flight-side-guarded` | Läufe, gerade oder gewendelt: beide Seiten | ein Geländer oder eine Wand, über der Lauflinie so hoch, wie es der Absturz verlangt; ein Handlauf allein ist keins |
| `stair-handrail` | Läufe mit mehr als 0,50 m Höhe | einen Handlauf von 0,80 m bis 1,15 m über der Lauflinie |
| `window-sill` | Fenster in Geschossen mehr als 1 m über dem Gelände | eine Brüstung von 0,80 m oder ein Geländer vor dem Fenster |

Ein Absturz bis 1 m braucht keine Umwehrung, einer bis 12 m eine von 0,90 m, ein
tieferer eine von 1,10 m. Diese und alle anderen Grenzen stehen einmal, mit Namen und
Einheit, in [Limits.pkl](Limits.pkl).

Eine Decke darf jeden Umriss haben, mit Kerben, Löchern und Rundungen, und in jeder
Richtung liegen. Die Tests enthalten ein Gebäude wie modelliert, weit vom Ursprung und
um 33,7 Grad gedreht und erwarten von allen dreien dieselben Antworten. Wo sich der
Körper eines Geländers nicht lesen lässt, bleibt die Regel offen und sagt es. Ein
Geländer, für das das Modell gar keinen Körper zeichnet, gilt als nicht vorhanden.

Eine über eine Öffnung gelegte Abdeckung, ein Netz oder eine Umwehrung, die das
Modell weder als Geländer noch als Wand angibt, sehen die Regeln nicht. Als Absturz unter einem Fenster
gilt die Höhe seines Geschosses über dem Gelände, das auf Höhe 0 des Modells liegt,
sofern `Limits.pkl` nichts anderes angibt.
