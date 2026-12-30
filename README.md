# Axioval library

Rule packages for the Axioval engine, in the format of the
[Model Checking Specification](https://axioval.github.io/mcs/) (MCS).

| Package | Holds |
| --- | --- |
| [`templates`](packages/templates/) | one rule template for every check of the engine and [167 composites](packages/templates/COMPOSITES.md) made of its measurements, in English and German |
| [`accessibility-din-18040-1`](packages/accessibility-din-18040-1/) | movement areas, clear widths and doors after DIN 18040-1 |
| [`fall-protection`](packages/fall-protection/) | guards at floor edges and openings, railings, stairs and windows |
| [`fire-safety`](packages/fire-safety/) | fire ratings of compartment elements, and the doors and openings in them |
| [`openings-penetrations`](packages/openings-penetrations/) | building services and the openings made for them |

The four rulebooks are examples to start from. Each carries a small model with
the objects its rules must find, and pins the template library by version and
digest. None is a statement of what any law requires.

## Use

Take the archives from a [release](https://github.com/axioval/library/releases):

```bash
axioval check --model building.ifc \
  --ruleset fire-safety-0.3.0.mcs --definitions templates-0.3.0.mcs
axioval test fire-safety-0.3.0.mcs --definitions templates-0.3.0.mcs
```

They need an engine that reads the format 0.3.0, later than 0.12.0:
`cargo install axioval-cli`.

## Work on them

```bash
./scripts/build.sh
```

This writes the archives to `dist/`, after the engine has compiled every package
and run its tests. It needs [Pkl](https://pkl-lang.org/) and the engine's program
`axioval`, on the `PATH` or named by `AXIOVAL`.

`packages/templates/definitions.json` is written from the specification:
`scripts/templates.py .tools/checks.json VERSION`. After a change to it, its new
digest goes into `packages/Common.pkl`.

The composites are written in `scripts/composites`, a module for each subject: the
templates, a small model, and cases that say which objects a rule must find.
`scripts/composites/build.py` writes the models and tests to `tests/composites` and the
list of composites; `scripts/build.sh` runs them.

A tag `v<version>` publishes the archives, where the version is that of every
package.

## Licence

The template library in `packages/templates` is licensed under
[Apache-2.0](packages/templates/LICENSE), like the format, so that any rule set
can use, copy and change its templates. Everything else is licensed under
AGPL-3.0-or-later; see [LICENSE](LICENSE).
