# Architecture model reference

The architecture description lives in YAML files referenced by a single
manifest, plus Markdown ADRs. The model is descriptive and machine-verifiable:
it names system elements and states policies as rules, while the real technical
artifacts (OpenAPI files, Terraform, source code, tests) stay authoritative.

The description is organized around concepts from ISO/IEC/IEEE 42010
(stakeholders, concerns, architecture description, rationale). It is not a
claim of formal certification or conformance audit.

All files are validated by `python scripts/validate_model.py` against the JSON
Schemas in `specification/schemas/` (draft 2020-12) plus semantic checks.

## Manifest: `architecture.yaml`

The manifest is the entry point. It names the system, declares the format
version and points to every model file.

```yaml
spec_version: "1.0.0"          # SemVer of the architecture format, required
name: "Zuum"
description: "Optional free text."
model:                         # all keys except identification are required
  system: model/system.yaml
  modules: model/modules.yaml
  layers: model/layers.yaml
  interfaces: model/interfaces.yaml
  deployment: model/deployment.yaml
  policies: model/policies.yaml
  identification: model/identification.yaml   # optional
decisions:
  directory: decisions         # optional, default: decisions
```

| Field | Required | Rules |
| --- | --- | --- |
| `spec_version` | yes | SemVer `MAJOR.MINOR.PATCH`. Current tooling supports `>=1.0.0 <2.0.0`. |
| `name` | yes | Non-empty string. |
| `description` | no | Free text. |
| `model.<key>` | yes, except `identification` | Path relative to the repository root. Must stay inside the repository; absolute paths and escaping `..` are rejected. |
| `decisions.directory` | no | Directory relative to the repository root containing ADR Markdown files; defaults to `decisions`. |

The validator rejects unknown manifest properties.

## Common conventions

- Every model file has `schema_version: "1.0"` (required, exact match for the
  current schemas).
- Element identifiers (`id`) use lowercase kebab-case:
  `^[a-z][a-z0-9-]*$` (for example `ventas`, `order-api`).
- Policy rule identifiers use uppercase segments separated by hyphens:
  `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+$` (for example `ZUUM-ARCH-001`).
- Model files reject unknown properties (`additionalProperties: false`), so
  typos fail fast instead of being ignored.
- Paths in the model are references. Do not paste contract contents into the
  model.

## `model/system.yaml`

Identity of the system and its context: actors and external systems. Always
present; both context lists are required, even if empty.

```yaml
schema_version: "1.0"
id: zuum
name: Zuum
description: Optional text.
context:
  actors:
    - id: personal-local
      name: Personal del local
      description: Cajero, mesero y cocina; opera ventas, mesas, caja y comandas.
  external_systems:
    - id: factus
      name: Factus
      description: Proveedor de facturación electrónica por defecto.
```

| Field | Required | Notes |
| --- | --- | --- |
| `schema_version` | yes | `"1.0"`. |
| `id` | yes | kebab-case. |
| `name` | yes | Non-empty. |
| `description` | no | Free text. |
| `context.actors[]` | yes (list) | Each item: `id`, `name`, optional `description`. |
| `context.external_systems[]` | yes (list) | Same item shape. |

IDs must be unique within each list.

## `model/layers.yaml`

Architectural layers of Zuum (dominio, aplicacion, infraestructura, presentacion). The
layer list defines allowed names for `module.layer`, and layer rules refer to
these IDs. Allowed or forbidden dependencies are **not** stored here; they are
policies in `model/policies.yaml`.

```yaml
schema_version: "1.0"
layers:
  - id: dominio
    name: Dominio
    order: 1
    description: Reglas de negocio y conceptos centrales del restaurante.
  - id: aplicacion
    name: Aplicación
    order: 2
  - id: infraestructura
    name: Infraestructura
    order: 3
  - id: presentacion
    name: Presentación
    order: 4
```

| Field | Required | Notes |
| --- | --- | --- |
| `id` | yes | kebab-case, unique within `layers`. |
| `name` | yes | Non-empty. |
| `order` | yes | Integer `>= 0` (display/ordering hint). |
| `description` | no | Free text. |

At least one layer is required.

## `model/modules.yaml`

Modules are the main structural units. Each module belongs to exactly one
layer. Optional `relations` documents intended dependencies between modules.

```yaml
schema_version: "1.0"
modules:
  - id: ventas
    name: Ventas, mesas y caja
    layer: dominio
    description: Pedidos, salón, cuentas, propinas, turnos de caja y medios de pago.
    responsibilities: [pedidos, mesas, caja, turnos]
  - id: catalogo
    name: Catálogo e inventario
    layer: dominio
    description: Productos, combos, recetas, insumos y compras.
relations:
  - from: ventas
    to: catalogo
    type: depends_on
```

| Field | Required | Notes |
| --- | --- | --- |
| `modules[].id` | yes | kebab-case, unique within modules. |
| `modules[].name` | yes | Non-empty. |
| `modules[].layer` | yes | Must exist in `model/layers.yaml`. |
| `modules[].description` | no | Free text. |
| `modules[].responsibilities` | no | List of non-empty strings. |
| `relations[].from`, `relations[].to` | yes | Must exist in `modules[].id`. |
| `relations[].type` | yes | `depends_on`, `uses`, `publishes` or `listens`. |
| `relations[].description` | no | Free text. |

Relations describe intent; import enforcement is done through policies.

## `model/interfaces.yaml`

References to interface contracts. `source` points to the authoritative
contract file (OpenAPI, AsyncAPI, gRPC/protobuf or other); the contract itself
is not duplicated in the model.

```yaml
schema_version: "1.0"
interfaces:
  - id: api-panel
    name: API del panel
    type: openapi
    description: Contrato HTTP del panel de Zuum Cloud (fuente de verdad pendiente de definir).
    provider: api-cloud
    consumers: [panel-web]
```

| Field | Required | Notes |
| --- | --- | --- |
| `id` | yes | kebab-case, unique within interfaces. |
| `name` | yes | Non-empty. |
| `type` | yes | `openapi`, `asyncapi`, `grpc` or `other`. |
| `source` | no | Relative path to the contract file; the file must exist inside the repository (checked by the validator). |
| `description` | no | Free text. |
| `provider` | no | Must exist in `model/modules.yaml`. |
| `consumers` | no | Each entry must exist in `model/modules.yaml`. |

## `model/deployment.yaml`

Environments, deployable components and references to infrastructure code.
Terraform remains the source of truth; the model only references paths.

```yaml
schema_version: "1.0"
environments:
  - id: local-restaurante
    name: Local del restaurante
    description: Terminales POS, nodo local, impresora y copia local; opera sin internet.
components:
  - id: pos-local
    name: Aplicación POS local
    kind: desktop-app
    module: ventas
    description: Aplicación Angular + Tauri en Windows y Android con su núcleo local y SQLite.
```

| Field | Required | Notes |
| --- | --- | --- |
| `environments[].id` | yes | kebab-case, unique within environments. |
| `environments[].name` | yes | Non-empty. |
| `components[].id` | yes | kebab-case, unique within components. |
| `components[].name`, `components[].kind` | yes | Non-empty strings. |
| `components[].module` | no | Must exist in `model/modules.yaml`. |
| `components[].description` | no | Free text. |
| `terraform[].path` | yes | Relative path inside the repository; must exist (directory or file). |
| `terraform[].description` | no | Free text. |

At least one environment is required.

## `model/policies.yaml`

Rules are the verifiable statements of the architecture. Each rule has a
stable ID, a title, a severity and a verification strategy.

```yaml
schema_version: "1.0"
rules:
  - id: ZUUM-ARCH-001
    title: Los módulos locales de dominio no deben depender de módulos cloud
    description: Ventas, catálogo y facturación deben poder operar sin Zuum Cloud.
    severity: error
    verification:
      strategy: static-analysis
      inspector: module-dependencies
      params:
        forbidden:
          - from: ventas
            to: api-cloud
  - id: ZUUM-ARCH-002
    title: El flujo de venta offline cuenta con una prueba arquitectónica anotada
    severity: error
    verification:
      strategy: test-annotation
      required: true
```

| Field | Required | Notes |
| --- | --- | --- |
| `id` | yes | Rule ID pattern, unique across rules. |
| `title` | yes | Non-empty. |
| `description` | no | Free text. |
| `severity` | yes | `error`, `warning` or `info`. |
| `verification.strategy` | yes | `static-analysis`, `test-annotation`, `adr` or `api-contracts`. |
| `verification.inspector` | no | Inspector name; see below. |
| `verification.required` | no | Boolean. Defaults to `true` for every strategy (mandatory for `test-annotation`; set `false` explicitly to opt out of gate failures for unverifiable rules). |
| `verification.params` | no | Object whose shape depends on the inspector. |

Strategies and inspectors currently implemented by the verifier (v1):

| Strategy | Inspector | `params` |
| --- | --- | --- |
| `static-analysis` | `module-dependencies` | `forbidden`: list of `{from, to}` module IDs. |
| `static-analysis` | `layers` | `forbidden`: list of `{from_layer, to_layer}` layer IDs. |
| `static-analysis` | `terraform` | `forbidden_resource_types`: list of Terraform resource type strings. |
| `adr` | `adr` | `decision`: ADR ID; optional `required_status` (default `Aceptado`) and `required_sections`. |
| `test-annotation` | `test-annotation` | None. Uses tests annotated with `@architecture-rule <RULE-ID>` (see `docs/annotations.md`). |

`strategy: api-contracts` and cloud adapters beyond Terraform are planned, not
implemented in v1. A rule that requests an unimplemented inspector reports
`SKIPPED` or `NOT_VERIFIABLE` with an explanation, never a fake PASS or FAIL.

Rule IDs are referenced from:
- test annotations (`@architecture-rule RULE-ID`),
- ADR "Reglas o restricciones derivadas" sections,
- verifier reports.

Renaming an ID is a breaking change for annotations and ADRs. Prefer adding a
new rule ID over reusing an old ID for a different meaning.

## `model/identification.yaml` (optional)

Conventions that map source files and imports to model IDs. This file is
optional: identification can also come from explicit file-level annotations in
source code. If neither a convention nor an annotation identifies an element
with confidence, the verifier reports `NOT_VERIFIABLE` instead of assuming.

```yaml
schema_version: "1.0"
exclude:
  - "**/node_modules/**"
  - "**/target/**"
modules:
  ventas:
    paths: ["src/ventas/**"]
    import_prefixes: ["ventas", "com.example.ventas", "@/modules/ventas", "crate::ventas"]
layers:
  aplicacion:
    paths: ["src/aplicacion/**"]
    import_prefixes: ["aplicacion", "com.example.aplicacion"]
```

| Field | Required | Notes |
| --- | --- | --- |
| `schema_version` | yes | `"1.0"`. |
| `exclude` | no | Glob patterns ignored during scanning. |
| `modules` | no | Map from module ID to `{paths: [...], import_prefixes: [...]}`. Keys must exist in `model/modules.yaml`. |
| `layers` | no | Same shape; keys must exist in `model/layers.yaml`. |

`paths` and `import_prefixes` are hints for file and import ownership. They
must agree with explicit annotations; a conflict produces
`IDENTIFICATION_CONFLICT` and affected rules are `NOT_VERIFIABLE`. See
`docs/annotations.md` for annotation rules.

## `decisions/` (ADRs)

Architecture decisions are Markdown files in the directory named by
`decisions.directory` (default `decisions`). Start from
`decisions/ADR-template.md`; the initial Zuum decision is
`decisions/ADR-0001-stack-cliente.md`.

Conventions used by the v1 ADR inspector:

- File name `ADR-0001-short-title.md`.
- A heading of the form `# ADR-0001: Short decision title`.
- Metadata line `- **Estado:** Aceptado` (or `Propuesto`, `Rechazado`, ...).
- Default sections: `Estado`, `Contexto`, `Problema`, `Decisión`,
  `Alternativas consideradas`, `Consecuencias`,
  `Reglas o restricciones derivadas`, `Referencias relacionadas`.
- A rule with `strategy: adr` names the decision in
  `verification.params.decision` (for example `ADR-0001`). The validator checks
  that a matching `# ADR-0001: <title>` heading exists in a Markdown file in the
  decisions directory. The verifier additionally checks the required status and
  sections.

Record significant decisions (constraints with long-term impact, expensive to
reverse, or affecting stakeholders) as ADRs. Do not record trivial changes.

## Sources of truth

The architecture model is an index and policy layer, not a copy of technical
artifacts:

| Artifact | Source of truth | Model reference |
| --- | --- | --- |
| HTTP/event/RPC contracts | OpenAPI, AsyncAPI, `.proto` files | `interfaces.yaml` `source` |
| Infrastructure | Terraform files | `deployment.yaml` `terraform[].path` |
| Implementation | Application source files | `identification.yaml` paths/import prefixes and source annotations |
| Test evidence | Test code and CI test reports | `@architecture-rule` annotations in tests |
| Decisions | ADR Markdown files | `policies.yaml` `strategy: adr` `params.decision` |

Never paste the content of a contract or Terraform module into the model. When
the source of truth changes, the model changes only if references, ownership or
policies change.

## Semantic rules

Beyond JSON Schema validation, `scripts/validate_model.py` enforces:

- `spec_version` is valid SemVer inside the supported range
  `>=1.0.0 <2.0.0`. An unsupported version is reported before model files are
  validated, matching the verifier behavior.
- All required model files exist and are readable; `identification.yaml` is
  optional.
- All declared paths (`model.*`, `decisions.directory`, interface `source`,
  Terraform `path`) are relative and resolve inside the repository root.
- Referenced interface `source` files and Terraform paths exist;
  `decisions.directory` exists when declared or when an ADR rule is present.
- IDs are unique within modules, layers, rules, interfaces, environments,
  components, system context actors and external systems.
- `modules[].layer` exists in `layers.yaml`.
- Relation `from`/`to` values exist in modules.
- Interface `provider` and `consumers` exist in modules.
- Deployment component `module` exists in modules.
- `identification.yaml` keys exist in the corresponding modules/layers model.
- Policy parameters are coherent with the model: `module-dependencies` and
  `layers` rules have non-empty `params.forbidden` pairs that reference existing
  modules/layers, `terraform` rules list non-empty string
  `forbidden_resource_types`, and `adr` rules declare valid `params.decision`,
  optional `required_status` and optional `required_sections`.
- Rules with `strategy: adr` declare `params.decision`, and a Markdown file in
  the decisions directory contains a matching `# <DECISION>: <title>` heading.

Exit codes: `0` when valid, `1` when any error is reported. Errors are printed
with a code, file label and location, for example:
`SCHEMA_VALIDATION_ERROR: model/layers.yaml: at layers.0.order: 'first' is not of type 'integer'`.

At verification time the consumer-facing verifier applies the same schema and
model validation and reports diagnostics such as `SCHEMA_VALIDATION_ERROR` or
`MODEL_VALIDATION_ERROR`. Missing or ambiguous evidence is `NOT_VERIFIABLE`,
never automatically `PASS`.

## Spec versioning and compatibility

- `spec_version` in `architecture.yaml` is the format version (SemVer). The
  current format is `1.0.0`.
- Each model file uses `schema_version: "1.0"`, corresponding to the schema
  line.
- The verifier reads `spec_version` first and supports `>=1.0.0 <2.0.0`. An
  unsupported value produces `UNSUPPORTED_SPEC_VERSION` before any model file
  is validated.
- Minor versions add optional capabilities without breaking existing valid
  models; patch versions clarify wording; breaking changes require a new major
  format version.

The repository's own release version (Release Please, `version.txt`) is
independent from `spec_version`. See `docs/versioning.md` for the full policy.

## Mantener y ampliar el modelo de Zuum

Este repositorio contiene el modelo arquitectónico inicial de Zuum. Los
elementos descritos son un punto de partida para revisar y evolucionar con el
equipo:

1. Revisar y aprobar `decisions/ADR-0001-stack-cliente.md` y registrar nuevas
   decisiones significativas con `decisions/ADR-template.md`.
2. Mantener `model/system.yaml`, `model/modules.yaml`, `model/layers.yaml` y las
   relaciones de `model/modules.yaml` alineados con la arquitectura acordada; los IDs deben ser
   estables y en kebab-case.
3. Definir los contratos reales (por ejemplo OpenAPI del panel o el contrato de
   eventos de sincronización) en sus repositorios de implementación y
   referenciarlos con `source` en `model/interfaces.yaml` en lugar de duplicar
   su contenido.
4. Cuando exista infraestructura declarativa, referenciar sus rutas en
   `model/deployment.yaml` (`terraform[].path`); Terraform sigue siendo la
   fuente de verdad.
5. Agregar convenciones de `model/identification.yaml` solo cuando aporten
   valor; los repositorios de implementación pueden identificar archivos con
   anotaciones `@architecture-module` y `@architecture-layer` sin imponer una
   estructura de carpetas.
6. Las reglas de `model/policies.yaml` deben corresponder a verificadores
   realmente implementados por `architecture-verifier-action`; no declarar
   reglas que no puedan verificarse.
7. Escribir pruebas anotadas reales en los repositorios de implementación
   (`@architecture-rule ZUUM-ARCH-002`) y no copiar los ejemplos ilustrativos
   como si fueran evidencia.
8. Ejecutar `python scripts/validate_model.py`, `pytest` y
   `python scripts/build_docs.py` antes de crear una etiqueta de release para
   que los consumidores puedan fijarla.
