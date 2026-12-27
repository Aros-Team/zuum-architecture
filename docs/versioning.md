# Versioning

This repository has two independent version numbers. Do not confuse them:

| Version | Where | What it versions |
| --- | --- | --- |
| **Format spec version** | `spec_version` in `architecture.yaml` (SemVer), `schema_version: "1.0"` in each model file | The YAML model format, its JSON Schemas and semantics. |
| **Repository release version** | `version.txt`, `.release-please-manifest.json`, git tags `vX.Y.Z` | Releases of this template repository (docs, examples, schemas, validation scripts, CI). |

The format can stay at `1.0.0` across several repository releases (`0.1.0`,
`0.2.0`, `1.0.0`, ...). A repository release only changes the format version
when the model format itself changes.

## Semantic versioning for the architecture format

`spec_version` follows SemVer `MAJOR.MINOR.PATCH`.

- **MAJOR** (breaking): any change that makes an existing valid model invalid or
  changes the meaning of existing data or verification results. Examples:
  removing or renaming a field, making an optional field required, deleting or
  changing the meaning of an enum value, changing ID patterns to reject
  previously valid IDs, changing required ADR headings or the meaning of
  statuses, or changing how annotations map to rules.
- **MINOR** (backward-compatible): additive changes that keep every existing
  valid model valid and every existing rule meaning unchanged. Examples: new
  optional fields, new optional inspectors or strategies, new optional
  annotation capabilities, new schema files, new diagnostics. Tools must treat
  unknown optional additions safely.
- **PATCH** (clarification): wording fixes, documentation fixes, typo
  corrections in descriptions or messages, no change to accepted documents or
  result semantics.

Model files carry `schema_version: "1.0"` (the `MAJOR.MINOR` schema line).
Backward-compatible schema additions bump the minor schema/spec version;
breaking changes start a new major.

Schemas are versioned together with the format. When a new spec version is
released, update `architecture.yaml` `spec_version`, the relevant
`schema_version` values, the schemas under `specification/schemas/`, the
validator/tests and this documentation. Do not change schema meaning silently
within a released version.

## Supported spec range

A verifier release supports a range of spec versions. The current MVP supports:

```text
>=1.0.0 <2.0.0
```

That means all `1.x.y` architecture models. The verifier reads `spec_version`
first and rejects anything outside the range with diagnostic
`UNSUPPORTED_SPEC_VERSION` before validating model files. The validator in this
repository enforces the same range.

Rules for tool authors and model authors:

- A `1.x` model must remain valid under every `1.x` verifier; breaking changes
  always require `2.0.0`.
- Consumers can pin an architecture repository release tag and know which spec
  version that model declares.
- A verifier that does not yet support a new major version fails clearly with
  `UNSUPPORTED_SPEC_VERSION`; it never guesses or partially evaluates an
  unsupported format.

## Breaking-change handling

When a breaking format change is needed:

1. Document the motivation and alternatives (use an ADR for significant format
   decisions).
2. Bump the major: `spec_version: "2.0.0"`, `schema_version: "2.0"` (or the
   agreed new schema line), with new JSON Schemas. Keep old schemas available
   in git history / released tags.
3. Update the validator, tests, examples and documentation in the same change.
4. Coordinate with `Aros-Team/architecture-verifier-action`. Verifiers must add
   support for the new major before consumers migrate; until then they should
   report `UNSUPPORTED_SPEC_VERSION` for the new major.
5. Provide migration notes in the release notes and changelog. Do not
   retroactively edit released tags or existing model files to a new major.

Within `1.x`, prefer additive optional fields with clear defaults over changing
existing fields. Never repurpose an existing field, enum value or diagnostic
code with different semantics.

## Repository releases with Release Please

This repository uses [Release Please](https://github.com/googleapis/release-please)
with the `simple` release type:

- `.release-please-manifest.json` records the current version (`0.1.0`).
- `version.txt` holds the version updated by Release Please.
- `release-please-config.json` configures the package
  (`package-name: architecture-template`, `bump-minor-pre-major: true`,
  `include-component-in-tag: false`).
- `.github/workflows/release-please.yml` runs on pushes to `main`.

Flow:

1. Merge changes to `main` using Conventional Commits (`fix:`, `feat:`,
   `feat!:`, `docs:`, `chore:`, `ci:`, ...).
2. Release Please opens or updates a release pull request containing the
   changelog and version bump.
3. Merging the release PR creates the git tag `vX.Y.Z` and a GitHub Release.

While the repository is pre-1.0 (`0.x`), `bump-minor-pre-major: true` keeps
breaking changes from jumping straight to `1.0.0`: a breaking change bumps the
minor version (`0.1.0` -> `0.2.0`), features bump minor, fixes bump patch. After
`1.0.0`, normal SemVer applies.

See `docs/release-please.md` for workflow permissions, PDF release assets and
the GitHub token caveat.

## Publishing and using tags

- Release tags are `vMAJOR.MINOR.PATCH` (for example `v0.1.0`) and point to
  immutable release commits. Do not move or delete published tags.
- Each GitHub Release carries the generated `architecture.pdf` and
  `architecture-<tag>.pdf` assets (see `docs/release-please.md`).
- Consumers reference an architecture repository and ref in the verifier
  action:

  ```yaml
  with:
    architecture-repository: your-org/architecture-template
    architecture-ref: v0.1.0
  ```

  Prefer a release tag (or commit SHA) over a moving branch such as `main` so
  verification results are reproducible. Update the pinned ref deliberately.
- The action repository has its own Release Please versioning; pin its action
  reference (tag or SHA) in consumer workflows as well.
- To check what a ref declares, read `architecture.yaml` `spec_version` and the
  release notes. The template's current format is `1.0.0`.
