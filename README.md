# Zuum Architecture

Architecture-as-code repository for **Zuum**: a local-first POS for restaurants
and food businesses, with optional Zuum Cloud and electronic invoicing for
Colombia. The repository describes Zuum's architecture in YAML, validates it in
CI, generates a LaTeX/PDF architecture description from the same model and lets
implementation repositories verify their code against it with
[`Aros-Team/architecture-verifier-action`](https://github.com/Aros-Team/architecture-verifier-action).

The structure follows concepts from **ISO/IEC/IEEE 42010** (stakeholders,
concerns, architecture description, rationale) using a C4/arc42-style checklist.
It is *inspired by* that standard and does not claim formal certification or
audit conformance.

> **Initial draft.** The model reflects the first architecture decisions and
> architectural analysis carried out in `docs/arquitectura/` of the main Zuum
> workspace. Review `decisions/ADR-0001-stack-cliente.md` and the rest of the
> model before treating it as an approved architecture baseline. References
> from implementation repositories are added as those repositories exist.

## Quickstart

Requirements: Python 3.10+; for the PDF, LuaLaTeX, `latexmk` and `biber` (see
[`docs/latex.md`](docs/latex.md)).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# Validate architecture.yaml, model files and semantic rules
python scripts/validate_model.py

# Run validator and documentation tests
pytest

# Build the PDF (outputs documentation/latex/build/architecture.pdf)
python scripts/build_docs.py
```

`validate_model.py` exits `0` on success and `1` on errors, reporting schema
errors with file and location plus semantic errors (unknown references,
duplicate IDs, unsafe paths, missing files/ADRs). CI runs the same commands on
every push and pull request.

## Repository layout

```text
architecture.yaml              Manifest: spec_version and model file paths
model/
  system.yaml                  Zuum system identity, actors and external systems
  modules.yaml                 Logical modules, responsibilities and relations
  layers.yaml                  Layers: dominio, aplicacion, infraestructura, presentacion
  interfaces.yaml              References to API/sync contracts (sources of truth stay external)
  deployment.yaml              Environments and deployable components
  policies.yaml                Verifiable rules (ZUUM-ARCH-001..003)
  identification.yaml          Common exclusions; conventions can be added when implementation repos exist
specification/
  README.md                    Schema conventions and contract notes
  schemas/*.schema.json        JSON Schemas (draft 2020-12), format v1.0.0
decisions/
  ADR-template.md              Template for new decisions
  ADR-0001-stack-cliente.md    Initial decision (Propuesto): Angular + Tauri 2 + Rust + SQLite
verification/README.md         How this repo integrates with the verifier action
examples/annotations/          Illustrative annotated tests (Python/TS/Java/Rust)
docs/
  architecture-model.md        YAML model reference, semantics, how to maintain it
  annotations.md               Annotation convention, test reports, action usage
  versioning.md                Spec/repo SemVer, compatibility, tags
  release-please.md            Releases, permissions, PDF release assets
  latex.md                     LaTeX documentation pipeline
scripts/
  validate_model.py            Manifest/model/schema/semantic validator
  build_docs.py                Generates LaTeX from the model and compiles the PDF
documentation/                 LaTeX sources and build outputs (see docs/latex.md)
tests/                         pytest tests for validator and documentation
requirements-dev.txt           PyYAML, jsonschema, pytest
.github/workflows/             validate.yml, docs.yml, release-please.yml, release-assets.yml
```

## Sources of truth

The model **references** authoritative artifacts; it never copies them:

- OpenAPI/AsyncAPI/protobuf contracts stay authoritative; `interfaces.yaml`
  `source` points to their file once defined in the implementation repositories.
- Terraform files stay authoritative; `deployment.yaml` references their path
  once infrastructure exists.
- Application source and tests stay authoritative; `identification.yaml` and
  comment annotations map them to model IDs without imposing a folder layout.
- ADRs in `decisions/` are the rationale; `policies.yaml` can check required
  ADR existence, status and sections.

## Integration with the verifier action

Consumer repositories run the external verifier action in their CI. It reads
this architecture repository as data (never executing code from it), inspects
the consumer repository and correlates annotated tests with test reports:

```yaml
permissions:
  contents: read
steps:
  - uses: actions/checkout@v4
  - run: pytest --junitxml=reports/pytest.xml
  - uses: Aros-Team/architecture-verifier-action@v0.1.0 # pin a released tag or commit SHA
    with:
      architecture-repository: Aros-Team/zuum-architecture
      architecture-ref: v0.1.0
      scope: all
      test-reports: reports/pytest.xml
      fail-on: error
```

Annotate tests with comments only (no SDK):

```python
# @architecture-module ventas
# @architecture-layer dominio

# @architecture-rule ZUUM-ARCH-002
def test_venta_offline_se_confirma_en_sqlite():
    assert True  # replace with a real assertion
```

`verification/README.md` explains inputs, outputs, what is verified now and
what is planned. `docs/annotations.md` covers the full annotation convention
(including conflicts, duplicates, non-test placements and `NOT_VERIFIABLE`
rules), test report generation for pytest/Jest/Vitest/JUnit/Rust, and
multi-job artifact transfer.

## Versioning and releases

Two versions are tracked independently (see [`docs/versioning.md`](docs/versioning.md)):

- `spec_version` in `architecture.yaml` versions the **format** (`1.0.0`,
  supported range `>=1.0.0 <2.0.0`).
- The repository **release version** starts at `0.1.0` and is managed by
  Release Please using Conventional Commits, `version.txt` and
  `.release-please-manifest.json`, producing tags such as `v0.1.0`.

Publishing a release triggers the PDF asset workflow (when configured with a
token that can trigger workflows, or via manual dispatch), attaching
`architecture.pdf` and `architecture-<tag>.pdf` to the GitHub Release. See
[`docs/release-please.md`](docs/release-please.md) for permissions, required
repository settings and the `GITHUB_TOKEN` event caveat.

## Documentation

- [`docs/architecture-model.md`](docs/architecture-model.md): every YAML file,
  semantic rules, spec versioning, maintaining the Zuum model.
- [`docs/annotations.md`](docs/annotations.md): annotations, test reports,
  action integration, limitations and security.
- [`docs/versioning.md`](docs/versioning.md): format and repository SemVer,
  breaking changes, tags.
- [`docs/latex.md`](docs/latex.md): how the PDF is generated from the model.
- [`docs/release-please.md`](docs/release-please.md): release process.
