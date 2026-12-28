# Template library / Vorlagenbibliothek

One rule template for every check of the Axioval engine. What the check does and
what each parameter means is told in English and German. The templates have no
defaults: a rule that uses one states the values.

Eine Regelvorlage für jede Prüfung der Axioval-Engine. Was die Prüfung tut und
was jeder Parameter bedeutet, steht auf Englisch und Deutsch da. Die Vorlagen haben keine Vorgaben: Eine
Regel, die eine verwendet, gibt die Werte an.

What each check does is also told on the
[page of checks](https://axioval.github.io/mcs/reference/checks/). A rule set pins
the library by id, version and digest:

```pkl
new RuleSets.PinnedDefinitions {
  id = "axioval:library.templates"
  version = "0.2.1"
  digest = "sha256:..."  // printed by `mcs.pyz check`
}
```

Licensed under Apache-2.0. A rule set that uses a template, or copies one, may
have any licence. / Lizenziert unter Apache-2.0. Ein Regelsatz, der eine Vorlage
verwendet oder kopiert, darf unter jeder Lizenz stehen.
