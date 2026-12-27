# Annotation examples

Illustrative snippets that show the `@architecture-*` comment annotations in
four languages. They are **not** a runnable project and are not part of the
validator test suite. Copy only the style into real tests.

Each example contains:

- file-level identification: `@architecture-module orders` and
  `@architecture-layer application`
- a test-level rule annotation: `@architecture-rule EXAMPLE-ARCH-002`, which
  refers to the rule with that ID in `model/policies.yaml`

Important:

- These snippets are alternatives, one per language. Do **not** put all four
  annotated tests for `EXAMPLE-ARCH-002` in the same repository: a rule may be
  attached to only one test in the current verifier scope, otherwise the rule
  becomes `DUPLICATE_ANNOTATION` and is `NOT_VERIFIABLE`.
- An annotation is only a comment. It does not import any library or change
  test behavior. The verifier still needs an actual passing test report; the
  annotation alone is never a PASS.
- Replace `EXAMPLE-ARCH-002` and the module/layer IDs with IDs that exist in
  your own model.

| Language | File | Typical report |
| --- | --- | --- |
| Python (pytest) | `python/test_orders_boundaries.py` | JUnit XML from `pytest --junitxml=...` |
| TypeScript (Jest/Vitest) | `typescript/orders-boundaries.test.ts` | Jest/Vitest JSON or JUnit XML |
| Java (JUnit) | `java/OrdersBoundaryTest.java` | JUnit XML from Surefire/Gradle |
| Rust | `rust/orders_boundaries.rs` | JUnit XML from a JUnit-capable runner such as `cargo-nextest` |

See `docs/annotations.md` for the full convention and report setup.
