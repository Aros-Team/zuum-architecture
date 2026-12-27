# Architecture Template

An architecture-as-code template: describe a software system in YAML and
Markdown, validate it in CI, generate a PDF architecture document from the same
model, and verify a real codebase against it with
[`Aros-Team/architecture-verifier-action`](https://github.com/Aros-Team/architecture-verifier-action).

The model covers the system and its context (actors, external systems), layers,
modules and relations, interface references, deployment, verifiable policy
rules, identification conventions and Architecture Decision Records (ADRs). The
structure follows concepts from **ISO/IEC/IEEE 42010** (stakeholders, concerns,
architecture description, rationale) using a C4/arc42-style checklist. It is
*inspired by* that standard and does not claim formal certification or audit
conformance.

> **The seeded example is fictional.** "Example Inventory Platform" (modules
> `orders`, `catalog`, `billing`, `notifications`, ADR-0001, sample policies
> `EXAMPLE-ARCH-*`, sample OpenAPI and Terraform files, annotation snippets) is
> a starting point to replace with your own architecture. See
> [`docs/architecture-model.md`](docs/architecture-model.md#adapting-or-replacing-the-example).

## Quickstart

Requirements: Python 3.10+; for the PDF, LuaLaTeX, `latexmk` and `biber` (see
[`docs/latex.md`](docs/latex.md)).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# Validate architecture.yaml, model files and semantic rules
python scripts/validate_model.py

# Run validator tests
pytest

# Build the PDF (optional locally; outputs documentation/latex/build/architecture.pdf)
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
  system.yaml                  System identity, actors, external systems
  modules.yaml                 Modules, responsibilities, relations
  layers.yaml                  Layers and ordering
  interfaces.yaml              References to OpenAPI/AsyncAPI/gRPC contracts
  deployment.yaml              Environments, components, Terraform path references
  policies.yaml                Verifiable rules (strategies/inspectors)
  identification.yaml          Optional path/import conventions for code ownership
specification/
  README.md                    Schema conventions and contract notes
  schemas/*.schema.json        JSON Schemas (draft 2020-12), format v1.0.0
decisions/
  ADR-template.md              Template for new decisions
  ADR-0001-example.md          Example ADR (fictional)
contracts/orders.openapi.yaml  Example interface source of truth (fictional)
infrastructure/terraform/      Example Terraform source of truth (fictional)
verification/README.md         How this repo integrates with the verifier action
examples/annotations/          Illustrative annotated tests (Python/TS/Java/Rust)
docs/
  architecture-model.md        YAML model reference, semantics, how to adapt it
  annotations.md               Annotation convention, test reports, action usage
  versioning.md                Spec/repo SemVer, compatibility, tags
  release-please.md            Releases, permissions, PDF release assets
  latex.md                     LaTeX documentation pipeline
scripts/
  validate_model.py            Manifest/model/schema/semantic validator
  build_docs.py                Generates LaTeX from the model and compiles the PDF
documentation/                 LaTeX sources and build outputs (see docs/latex.md)
tests/test_validate_model.py   pytest tests for the validator
requirements-dev.txt           PyYAML, jsonschema, pytest
.github/workflows/             validate.yml, docs.yml, release-please.yml, release-assets.yml
release-please-config.json     Release Please configuration (simple, root)
.release-please-manifest.json  Current release version (0.1.0)
version.txt                    Version file updated by Release Please (0.1.0)
```

## Sources of truth

The model **references** authoritative artifacts; it never copies them:

- OpenAPI/AsyncAPI/protobuf contracts stay authoritative; `interfaces.yaml`
  `source` points to their file.
- Terraform files stay authoritative; `deployment.yaml` references their path.
- Application source and tests stay authoritative; `identification.yaml` and
  comment annotations map them to model IDs.
- ADRs in `decisions/` are the rationale; `policies.yaml` can check required
  ADR existence, status and sections.

## Integration with the verifier action

Consumers run the external verifier action in their own CI. It reads this
architecture repository as data (never executing code from it), inspects the
consumer repository and correlates annotated tests with test reports:

```yaml
permissions:
  contents: read
steps:
  - uses: actions/checkout@v4
  - run: pytest --junitxml=reports/pytest.xml
  - uses: Aros-Team/architecture-verifier-action@v0.1.0 # pin a released tag or commit SHA
    with:
      architecture-repository: your-org/architecture-template
      architecture-ref: v0.1.0
      scope: all
      test-reports: reports/pytest.xml
      fail-on: error
```

Annotate tests with comments only (no SDK):

```python
# @architecture-module orders
# @architecture-layer application

# @architecture-rule EXAMPLE-ARCH-002
def test_orders_boundaries_are_covered():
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
  semantic rules, spec versioning, replacing the example.
- [`docs/annotations.md`](docs/annotations.md): annotations, test reports,
  action integration, limitations and security.
- [`docs/versioning.md`](docs/versioning.md): format and repository SemVer,
  breaking changes, tags.
- [`docs/release-please.md`](docs/release-please.md): Release Please and PDF
  release assets.
- [`docs/latex.md`](docs/latex.md): LaTeX documentation pipeline.
- [`verification/README.md`](verification/README.md): verifier integration.
- [`specification/README.md`](specification/README.md): JSON Schemas and
  contract rules.
- [`examples/annotations/README.md`](examples/annotations/README.md):
  illustrative annotated tests.
