# Fire safety / Brandschutz

An editable example policy. It is no building code and does not replace a fire
safety concept.

| Rule | Looks at | Requires |
| --- | --- | --- |
| `boundary-has-fire-rating` | walls and slabs marked as compartment boundaries | a fire rating |
| `boundary-door-has-fire-rating` | doors in them | a fire rating |
| `boundary-door-rating` | doors in them that state a rating | at least half the minutes of the wall |
| `boundary-door-self-closing` | doors in them | to close by themselves |
| `smoke-door-self-closing` | smoke doors | to close by themselves |
| `boundary-opening-protected` | openings in them without a door | to be protected |
| `example-exit-width-900` | fire exits | a clear width of 0.90 m |

Ratings are compared by the minutes they state, such as 30 in `T 30` and 90 in
`REI 90`. The package reads what the model states of compartments. It does not
check that their walls and slabs close without a gap.

How a model marks these is told by the mapping supplied with it. The first rule is
also tested on a city model. The others need doors and openings, which city models
do not state as objects, and are not evaluated there.

## Deutsch

Eine bearbeitbare Beispielvorgabe, keine Bauvorschrift und kein Ersatz für ein
Brandschutzkonzept. Feuerwiderstandsklassen werden nach ihren Minuten verglichen,
etwa 30 in `T 30` und 90 in `REI 90`. Das Paket liest, was das Modell über
Brandabschnitte angibt; woran sie zu erkennen sind, sagt die Zuordnung, die mit dem
Modell angegeben wird. Ob ihre Wände und Decken lückenlos schließen, prüft es
nicht.
