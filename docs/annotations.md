# Source annotations

Annotations connect source files and automated tests to IDs in the architecture
model. They are **comments only**: no SDK, no runtime dependency and no change
to how tests execute. The verifier reads them from supported languages (Python,
JavaScript/TypeScript, Java and Rust) and correlates them with test reports
produced by the consumer repository.

There are three annotations:

| Annotation | Scope | Purpose |
| --- | --- | --- |
| `@architecture-rule <RULE-ID>` | Test declaration | Associates one policy rule with one test. |
| `@architecture-module <module-id>` | File | Explicitly identifies the file as belonging to a module. |
| `@architecture-layer <layer-id>` | File | Explicitly identifies the file as belonging to a layer. |

File-level identification is optional when `model/identification.yaml` already
maps paths and imports unambiguously. Rule annotations are required for rules
using `verification.strategy: test-annotation`.

## `@architecture-rule`

Syntax inside a comment:

```text
@architecture-rule <RULE-ID>
```

- The `<RULE-ID>` must match `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+$` and must exist
  in `model/policies.yaml` rules. IDs are case-sensitive.
- The annotation must **immediately precede a recognized test declaration** in
  the same file. Put it directly above the test (a stack of rule annotations is
  allowed directly above one test).
- Multiple **different** rule annotations may precede the same test.
- Repeating the same rule on the same test, or attaching the same rule to more
  than one test, is a duplicate in MVP scope (one rule maps to exactly one
  test).

Recognized test declarations depend on the framework adapter; typical forms:

| Language / framework | Recognized test declaration |
| --- | --- |
| Python / pytest | `def test_*` test functions and test methods discovered by pytest |
| TypeScript/JavaScript / Jest or Vitest | `test("...", ...)` and `it("...", ...)` calls |
| Java / JUnit | methods annotated with `@Test` |
| Rust | functions annotated with `#[test]` |

If the annotation is placed on a non-test function, class or other declaration,
it is reported as `NOT_A_TEST`.

### Diagnostics and status rules

Presence of an annotation is **never** evidence of compliance. It only declares
which test is supposed to provide evidence for the rule; the test must have
executed and passed in a test report.

| Situation | Diagnostic / result |
| --- | --- |
| Malformed annotation (missing ID, bad format) | `INVALID_ANNOTATION`; affected rule is not verifiable |
| Rule ID does not exist in `model/policies.yaml` | `UNKNOWN_RULE`; never a PASS |
| Annotation attached to a non-test declaration | `NOT_A_TEST`; rule is not verifiable |
| Same rule repeated on one test, or mapped to more than one test | `DUPLICATE_ANNOTATION`; rule is `NOT_VERIFIABLE` |
| Rule has strategy `test-annotation`, `required: true` (the default), and no annotated test exists | `NOT_VERIFIABLE` |
| Rule has strategy `test-annotation`, `required: false`, and no annotated test exists | `SKIPPED` |
| Annotated test is not found in the test reports (for example it was not run or filtered) | `NOT_VERIFIABLE` |
| Annotated test was skipped or errored | `NOT_VERIFIABLE` (never a PASS) |
| Annotated test was reported as failed | `FAIL` (severity of the rule) |
| Annotated test passed and none of the above applies | Rule can be `PASS` |
| Report cannot be matched to exactly one test (file + test identity) | `AMBIGUOUS_TEST`; `NOT_VERIFIABLE` |

Normalized test statuses used by the verifier are `passed`, `failed`, `skipped`
and `error`.

## File identification annotations

```text
@architecture-module <module-id>
@architecture-layer <layer-id>
```

- Place them in a comment in the source file (conventionally near the top).
  They apply to the whole file; any comment in the file is recognized, so keep
  documentation comments free of annotation-like lines.
- `<module-id>` must exist in `model/modules.yaml`; `<layer-id>` must exist in
  `model/layers.yaml`.
- Sources of identification, in order of explicitness:
  1. explicit annotations `@architecture-module` / `@architecture-layer`;
  2. conventions in `model/identification.yaml` (`paths`, `import_prefixes`).
- If an annotation and a convention disagree (for example the path convention
  says `ventas` but the file has `@architecture-module facturacion`), or if a file
  has two module annotations (or two layer annotations), the result is
  `IDENTIFICATION_CONFLICT`. Affected rules are `NOT_VERIFIABLE`.
- Malformed annotations or IDs that do not exist in the model are reported as
  diagnostics (never silently ignored).
- If no annotation and no convention identifies a file/module/layer with
  confidence, rules that depend on that identification are `NOT_VERIFIABLE`.
  Uncertainty is never assumed to be `PASS`.

A file can be identified for both module and layer, as the examples below show.
`exclude` patterns in `model/identification.yaml` apply during scanning.

## Language examples

Full illustrative snippets live in `examples/annotations/`. They are not a
runnable project; copy the style into the real tests of each Zuum
implementation repository. All four examples use `ZUUM-ARCH-002` from the
Zuum model. Use only one annotated test per rule in a real repository and
replace the placeholder assertions.

### Python (pytest)

```python
# @architecture-module ventas
# @architecture-layer dominio

# @architecture-rule ZUUM-ARCH-002
def test_venta_offline_se_confirma_en_sqlite():
    assert True  # replace with a real assertion
```

### TypeScript (Jest or Vitest)

```ts
// @architecture-module ventas
// @architecture-layer dominio

// @architecture-rule ZUUM-ARCH-002
test("la venta offline se confirma en SQLite", () => {
  expect(true).toBe(true);
});
```

The same comments work with Jest or Vitest. In real projects, import `test` and
`expect` from the framework if globals are disabled.

### Java (JUnit 5)

```java
// @architecture-module ventas
// @architecture-layer dominio
package com.example.ventas;

import static org.junit.jupiter.api.Assertions.assertTrue;
import org.junit.jupiter.api.Test;

class VentasOfflineTest {
    // @architecture-rule ZUUM-ARCH-002
    @Test
    void ventaOfflineSeConfirmaEnSqlite() {
        assertTrue(true, "placeholder for a real assertion");
    }
}
```

### Rust

```rust
// @architecture-module ventas
// @architecture-layer dominio

// @architecture-rule ZUUM-ARCH-002
#[test]
fn venta_offline_se_confirma_en_sqlite() {
    assert_eq!(1 + 1, 2);
}
```

## Declaring a test-annotation rule

In `model/policies.yaml`:

```yaml
rules:
  - id: ZUUM-ARCH-002
    title: El flujo de venta offline cuenta con una prueba arquitectónica anotada
    description: Al menos una prueba automatizada debe estar anotada con @architecture-rule ZUUM-ARCH-002 y pasar en el reporte de pruebas.
    severity: error
    verification:
      strategy: test-annotation
      required: true
```

- `verification.strategy` must be `test-annotation`.
- `required` defaults to `true` for `test-annotation`. With `required: true`, a
  missing annotation makes the rule `NOT_VERIFIABLE`. Set `required: false` only
  when the rule is optional, in which case a missing annotation yields
  `SKIPPED`.
- `severity` (`error`, `warning`, `info`) is used when the annotated test fails
  or the rule is reported.
- After changing `policies.yaml`, run `python scripts/validate_model.py` and
  commit the updated model so consumers can reference the new rule ID.

## Producing test reports

The verifier does not run your tests. Your CI runs them and writes reports in
one of the supported formats:

- pytest JUnit XML (`test-framework: pytest` or `auto` inferred)
- Jest JSON
- Vitest JSON or JUnit XML
- Generic JUnit XML, including Java JUnit, Rust and other runners

Run tests from the consumer repository root so file paths in the reports match
the source paths scanned for annotations.

| Framework | Command / output |
| --- | --- |
| pytest | `pytest --junitxml=reports/pytest.xml` |
| Jest | `npx jest --json --outputFile=reports/jest.json` (or a JUnit reporter such as `jest-junit`) |
| Vitest | `npx vitest run --reporter=json --outputFile=reports/vitest.json` or `npx vitest run --reporter=junit --outputFile=reports/vitest.xml` |
| Java / JUnit | JUnit XML produced by Maven Surefire (`target/surefire-reports/*.xml`) or Gradle (`build/test-results/test/*.xml`) |
| Rust | Stock `cargo test` does not emit JUnit XML; use a runner that does (for example `cargo-nextest` with JUnit output configured) or convert its output to JUnit XML |

Use fresh reports from the same commit: stale or missing reports produce
`NOT_VERIFIABLE`, not `PASS`. Check the report contains the annotated test with
its file path and test name.

## Passing reports to the action

```yaml
- name: Verify architecture
  uses: Aros-Team/architecture-verifier-action@v0.1.0 # pin a released tag or commit SHA
  with:
    architecture-repository: Aros-Team/zuum-architecture
    architecture-ref: v0.1.0
    test-reports: |
      reports/pytest.xml
      reports/jest.json
    test-framework: auto
    fail-on: error
```

- `test-reports` accepts newline- or comma-separated paths and globs.
- `test-report` is an alias for a single report path.
- `test-framework` accepts `auto`, `pytest`, `jest`, `vitest` or `junit`.
- If the architecture repository is private, pass `token` with permission to
  read it. The default `GITHUB_TOKEN` in the consumer repository only needs
  `contents: read` to check out the consumer code.

### Jobs and artifact transfer

When tests and verification run in different jobs, pass the report files with
GitHub Actions artifacts:

```yaml
name: Architecture verification

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Run tests
        run: |
          pip install -r requirements.txt pytest
          pytest --junitxml=reports/pytest.xml
      - name: Upload test reports
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: test-reports
          path: reports/
          if-no-files-found: error

  verify:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Download test reports
        uses: actions/download-artifact@v4
        with:
          name: test-reports
          path: reports/
      - name: Verify architecture
        uses: Aros-Team/architecture-verifier-action@v0.1.0
        with:
          architecture-repository: Aros-Team/zuum-architecture
          architecture-ref: v0.1.0
          test-reports: reports/**
          test-framework: auto
          fail-on: error
```

Use `if: always()` on the upload step so reports are still available when tests
fail; the verifier can then report the failing test as rule `FAIL` instead of
missing evidence. Adjust the commands for your language and test runner. The
verify job only needs `contents: read` and no write permissions.

## Limitations and security rules

- **No code from the architecture repository is executed.** The verifier reads
  the architecture repository's data files (manifest, model, schemas, ADRs)
  through the GitHub API/HTTPS and parses them as data. Do not put tests,
  scripts or consumer code in the architecture repository expecting them to
  run. In particular, test execution from the architecture repository is not
  supported.
- **The action does not run tests.** Tests execute in the consumer repository's
  CI. Reports are evidence supplied by the consumer; protect your CI so only
  trusted workflows can produce reports consumed by the verifier.
- **No annotations in strings or documentation.** Adapters use language-aware
  parsing, not naive substring matching. An annotation inside a string literal,
  generated file or unsupported language is ignored.
- **File-level identification only.** There is no per-function module/layer
  annotation in MVP, and no runtime/dynamic annotation mechanism.
- **One rule, one test.** Multiple tests for the same rule are not accepted
  silently; the rule becomes `NOT_VERIFIABLE` with `DUPLICATE_ANNOTATION`.
- **Ambiguity is never resolved by guessing.** Conflicting identification
  (`IDENTIFICATION_CONFLICT`), ambiguous report correlation (`AMBIGUOUS_TEST`),
  missing evidence, skipped/errored tests and non-test annotations all lead to
  `NOT_VERIFIABLE` (or a diagnostic), never `PASS`.
- **Traceability, not test quality.** The verifier checks that the annotated
  test exists, ran and passed. It cannot judge whether the test's assertions are
  meaningful; test review remains a human responsibility.
- **Scope of annotations.** Comments only; no runtime framework or SDK. If a
  build step strips or rewrites comments before scanning, annotations may be
  lost; scan original source files.
