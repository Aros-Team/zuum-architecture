# Architecture specification (schemas)

This directory contains the JSON Schemas for architecture model format
**v1.0.0** (shared contract with
`Aros-Team/architecture-verifier-action`). The schemas are the machine-readable
definition of the YAML files described in
[`docs/architecture-model.md`](../docs/architecture-model.md).

## Contents

| Schema | Validates |
| --- | --- |
| `schemas/architecture.schema.json` | Root manifest `architecture.yaml` |
| `schemas/system.schema.json` | `model/system.yaml` |
| `schemas/modules.schema.json` | `model/modules.yaml` |
| `schemas/layers.schema.json` | `model/layers.yaml` |
| `schemas/interfaces.schema.json` | `model/interfaces.yaml` |
| `schemas/deployment.schema.json` | `model/deployment.yaml` |
| `schemas/policies.schema.json` | `model/policies.yaml` |
| `schemas/identification.schema.json` | Optional `model/identification.yaml` |

## Conventions

- All schemas use JSON Schema **draft 2020-12**
  (`"$schema": "https://json-schema.org/draft/2020-12/schema"`).
- Each schema is self-contained: shared definitions live in a local `$defs`,
  so validation does not require network access.
- The `$id` values are stable logical identifiers. They are not required to be
  fetched over HTTP.
- Every model file declares `schema_version: "1.0"`, enforced with `const`.
  The manifest declares `spec_version: "1.0.0"` as SemVer
  (`MAJOR.MINOR.PATCH`).
- Unknown properties are rejected (`additionalProperties: false`). Adding an
  optional property is a backward-compatible change and requires a minor spec
  bump; removing, renaming, tightening or reinterpreting anything requires a
  new major spec version.

## Validation

`python scripts/validate_model.py` validates `architecture.yaml` and each
referenced model file with these schemas, then applies semantic checks that
JSON Schema cannot express (cross-file references, duplicate IDs, safe
relative paths, ADR existence). See
[`docs/architecture-model.md`](../docs/architecture-model.md#semantic-rules).

Schema validation alone is not enough for a valid architecture repository:
the verifier and the CI workflow also run the semantic checks.

## Changing the schemas

Schemas are a shared contract. Do not change their meaning silently:

1. Agree on the change and decide the spec version bump using
   [`docs/versioning.md`](../docs/versioning.md).
2. Update schemas, `spec_version` in `architecture.yaml`, examples, the
   validator/tests, and the verifier action together.
3. Record breaking changes in the release notes and provide migration notes.

The current verifier supports `spec_version` in the range `>=1.0.0 <2.0.0`.
