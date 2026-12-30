# Template library / Vorlagenbibliothek

One rule template for every check of the Axioval engine, and 164 composites: checks
made of the engine's measurements by an expression the template fixes, such as the
width of a stair by the persons it serves. What a check does and what each parameter
means is told in English and German. No figure of a standard is a default: a rule that
uses a template states its values.

Eine Regelvorlage für jede Prüfung der Axioval-Engine und 164 Komposite: Prüfungen,
die ein festgelegter Ausdruck aus den Messungen der Engine zusammensetzt, etwa die
Breite einer Treppe nach den Personen, denen sie dient. Was eine Prüfung tut und was
jeder Parameter bedeutet, steht auf Englisch und Deutsch da. Keine Zahl einer Norm ist
eine Vorgabe: Eine Regel, die eine Vorlage verwendet, gibt ihre Werte an.

What each check of the engine does is also told on the
[page of checks](https://axioval.github.io/mcs/reference/checks/); the composites are
listed in [COMPOSITES.md](COMPOSITES.md). A rule set pins
the library by id, version and digest:

```pkl
new RuleSets.PinnedDefinitions {
  id = "axioval:library.templates"
  version = "0.3.0"
  digest = "sha256:..."  // printed by `mcs.pyz check`
}
```

Licensed under Apache-2.0. A rule set that uses a template, or copies one, may
have any licence. / Lizenziert unter Apache-2.0. Ein Regelsatz, der eine Vorlage
verwendet oder kopiert, darf unter jeder Lizenz stehen.
