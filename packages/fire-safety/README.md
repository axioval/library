# Fire safety / Brandschutz

An editable example policy. It is no building code and does not replace a fire
safety concept.

| Rule | Looks at | Requires |
| --- | --- | --- |
| `boundary-has-fire-rating` | walls and slabs with `Compartmentation` | a `FireRating` |
| `boundary-door-has-fire-rating` | doors in them | a `FireRating` |
| `boundary-door-rating` | doors in them that state a rating | at least half the minutes of the wall |
| `boundary-door-self-closing` | doors in them | `SelfClosing` |
| `smoke-door-self-closing` | doors with `SmokeStop` | `SelfClosing` |
| `boundary-opening-protected` | openings in them without a door | `ProtectedOpening` |
| `example-exit-width-900` | doors with `FireExit` | a clear width of 0.90 m |

Ratings are compared by the minutes they state, such as 30 in `T 30` and 90 in
`REI 90`. The package reads what the model states of compartments. It does not
check that their walls and slabs close without a gap.

## Deutsch

Eine bearbeitbare Beispielvorgabe, keine Bauvorschrift und kein Ersatz für ein
Brandschutzkonzept. Feuerwiderstandsklassen werden nach ihren Minuten verglichen,
etwa 30 in `T 30` und 90 in `REI 90`. Das Paket liest, was das Modell über
Brandabschnitte angibt. Ob ihre Wände und Decken lückenlos schließen, prüft es
nicht.
