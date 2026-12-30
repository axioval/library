# Axioval library

Rule packages for the Axioval engine, in the format of the
[Model Checking Specification](https://axioval.github.io/mcs/) (MCS).

| Package | Holds |
| --- | --- |
| [`templates`](packages/templates/) | one rule template for every check of the engine and [169 composites](packages/templates/COMPOSITES.md) made of its measurements, in English and German |
| [`vocabulary`](packages/vocabulary/) | the roles and properties rules name, such as *wall* or *fire rating*, without a word of any format |
| [`mapping-ifc`](packages/mapping-ifc/) | how IFC2x3, IFC4 and IFC4.3 models state them |
| [`mapping-city`](packages/mapping-city/) | how CityJSON and CityGML models state them |
| [`accessibility-din-18040-1`](packages/accessibility-din-18040-1/) | movement areas, clear widths and doors after DIN 18040-1 |
| [`fall-protection`](packages/fall-protection/) | guards at floor edges and openings, railings, stairs and windows |
| [`fire-safety`](packages/fire-safety/) | fire ratings of compartment elements, and the doors and openings in them |
| [`openings-penetrations`](packages/openings-penetrations/) | building services and the openings made for them |

The four rulebooks are examples to start from. Each carries a small model with
the objects its rules must find, and pins the template library and
the vocabulary by version and digest. None is a statement of what any law requires.

## Use

Take the archives from a [release](https://github.com/axioval/library/releases):

```bash
axioval check --model building.ifc --ruleset fire-safety-0.4.0.mcs \
  --definitions templates-0.4.0.mcs --definitions vocabulary-0.4.0.mcs \
  --mapping mapping-ifc-0.4.0.mcs
axioval roles --model building.ifc --definitions vocabulary-0.4.0.mcs \
  --mapping mapping-ifc-0.4.0.mcs
```

The rulebooks name no format, so the mapping goes with the model. The second command
shows what it recognises: look there first, since a rule on a role that nothing has
finds nothing. For a model that names things its own way, supply a mapping of your own
after the published one, with `--mapping` again.

They need the engine 0.14.0 or later, which is not released yet; until then, build it
from the revision in `scripts/tools.env`.

## Work on them

```bash
./scripts/build.sh
```

This writes the archives to `dist/`, after the engine has compiled every package
and run its tests. It needs [Pkl](https://pkl-lang.org/) and the engine's program
`axioval`, on the `PATH` or named by `AXIOVAL`.

`packages/templates/definitions.json` is written from the specification:
`scripts/templates.py .tools/checks.json VERSION`. After a change to it, its new
digest goes into `packages/Common.pkl`. So does that of the vocabulary.

`scripts/models/roles.py` writes `tests/roles`: one small building as IFC2x3, IFC4,
IFC4.3, CityJSON and CityGML, with one table of what each object is, which every
mapping has to give.

The composites are written in `scripts/composites`, a module for each subject: the
templates, a small model, and cases that say which objects a rule must find.
`scripts/composites/build.py` writes the models and tests to `tests/composites` and the
list of composites; `scripts/build.sh` runs them.

A tag `v<version>` publishes the archives, where the version is that of every
package.

## Licence

The template library, the vocabulary and the mappings are licensed under
[Apache-2.0](packages/templates/LICENSE), like the format, so that any rule set
can use, copy and change them. Everything else is licensed under
AGPL-3.0-or-later; see [LICENSE](LICENSE).
