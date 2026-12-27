# Verification integration

This repository is the **source of truth for the architecture model**. The
external GitHub Action
[`Aros-Team/architecture-verifier-action`](https://github.com/Aros-Team/architecture-verifier-action)
consumes this repository and checks a **consumer repository** (application code,
Terraform and test reports) against the model.

```text
architecture repository (this repo)        consumer repository
  architecture.yaml                          application source code
  model/*.yaml         +  verifier action  + Terraform files
  specification/schemas/  ---------------->  test reports (JUnit/JSON)
  decisions/*.md                             git checkout
```

The action downloads the architecture repository data files through the GitHub
API (or HTTPS for public repositories) and inspects the consumer checkout. It
never executes code from the architecture repository and does not run your
tests; your CI runs tests and passes the reports (see
[`docs/annotations.md`](../docs/annotations.md)).

## Minimal consumer workflow

```yaml
name: Verify architecture

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - name: Check out application repository
        uses: actions/checkout@v4

      - name: Run tests and write a JUnit report
        run: pytest --junitxml=reports/pytest.xml

      - name: Verify architecture rules
        uses: Aros-Team/architecture-verifier-action@v0.1.0 # pin a released tag or commit SHA
        with:
          architecture-repository: your-org/architecture-template
          architecture-ref: v0.1.0
          scope: all
          test-reports: reports/pytest.xml
          test-framework: auto
          fail-on: error
          report-dir: architecture-report
```

Replace the action ref with the latest published tag (or pin a commit SHA for
maximum reproducibility). If the architecture repository is private, create a
token that can read it and pass `token: ${{ secrets.ARCHITECTURE_TOKEN }}`.
The workflow itself only needs `contents: read`.

When tests run in a different job from verification, upload the report files
with `actions/upload-artifact` after the tests and download them with
`actions/download-artifact` before the verifier step. A full multi-job example
is in [`docs/annotations.md`](../docs/annotations.md#jobs-and-artifact-transfer).

## Inputs and outputs

Inputs (see the action's `action.yml` for the authoritative list):

| Input | Description |
| --- | --- |
| `architecture-repository` | Required. `owner/repo` of this architecture repository. |
| `architecture-ref` | Tag, branch or commit to read; default `main`. Pin a release tag for reproducibility. |
| `token` | Optional token to read a private architecture repository. |
| `scope` | Optional label for the verification scope; default `all`. |
| `config-file` | Optional consumer config YAML. |
| `test-reports` | Newline/comma-separated report paths or globs (pytest JUnit XML, Jest/Vitest JSON, generic JUnit XML). |
| `test-report` | Single-report alias of `test-reports`. |
| `test-framework` | `auto`, `pytest`, `jest`, `vitest` or `junit`; default `auto`. |
| `fail-on` | `error` (default), `warning` or `none`. |
| `report-format` | `both` (default), `json` or `markdown`. |
| `report-dir` | Output directory; default `architecture-report`. |

Outputs: `result` (`pass`, `fail` or `error`), `errors`, `warnings`,
`report-path`, `report-json` and `report-markdown`. The action reports results
as step outputs and annotations in the GitHub UI.

Typical statuses in the report are `PASS`, `FAIL`, `WARNING`, `NOT_VERIFIABLE`
and `SKIPPED`. Diagnostics (for example `UNKNOWN_RULE`,
`IDENTIFICATION_CONFLICT`, `AMBIGUOUS_TEST`, `UNSUPPORTED_SPEC_VERSION`) are
reported separately from rule failures. A missing or unusable piece of
evidence is never treated as `PASS`.

## What is verified now

The v1 verifier implements these inspectors:

| Strategy | Inspector | What it checks |
| --- | --- | --- |
| `static-analysis` | `module-dependencies` | Forbidden imports between modules declared in `verification.params.forbidden` (`from`, `to`). |
| `static-analysis` | `layers` | Forbidden dependencies between layers (`from_layer`, `to_layer`). |
| `static-analysis` | `terraform` | Forbidden Terraform resource types in the paths referenced by `model/deployment.yaml` `terraform[].path`. |
| `adr` | `adr` | ADR file exists, has the required status and sections (`params.decision`, `params.required_status`, `params.required_sections`). |
| `test-annotation` | `test-annotation` | A test annotated with `@architecture-rule <RULE-ID>` (see `docs/annotations.md`) exists in the reports and passed. |

Imports and file ownership come from `model/identification.yaml` conventions
and/or explicit `@architecture-module` / `@architecture-layer` annotations in
source comments. If ownership or test correlation is ambiguous, affected rules
are `NOT_VERIFIABLE`; the verifier does not guess.

The verifier first checks `architecture.yaml` `spec_version` and rejects
unsupported versions with `UNSUPPORTED_SPEC_VERSION` before validating model
files. The current supported range is `>=1.0.0 <2.0.0`.

## Planned (not in v1)

- `api-contracts` inspector for `interfaces.yaml` contract verification.
- Generic deployment/cloud adapters beyond Terraform.

A rule requesting an inspector that is not implemented is reported as
`SKIPPED` or `NOT_VERIFIABLE` with a clear message. It never produces a fake
`PASS` or `FAIL`.

## Validating this architecture repository

Consumers rely on this repository being valid and versioned. CI runs
`python scripts/validate_model.py` and `pytest` on every push and pull request
(`.github/workflows/validate.yml`). Keep the model valid before tagging a
release; consumers can then pin `architecture-ref` to that tag.
