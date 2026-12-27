# ADR-0001: Local-first data ownership

- **Estado:** Aceptado
- **Fecha de creación:** 27-12-2026
- **Fecha de aprobación:** 27-12-2026
- **Última modificación:** 27-12-2026
- **Responsable de la decisión:** Architecture team
- **Preocupaciones:** Offline operation and data ownership
- **Elementos de arquitectura afectados:** orders, catalog, deployment

## Contexto

The example platform must keep operating when external connectivity is unavailable.

## Problema

Decide where the authoritative operational data lives and how the cloud participates.

## Decisión

Operational data is written locally first and replicated asynchronously; cloud services are optional for core operation.

## Alternativas consideradas

### Option A - Cloud-first
Rejected because connectivity interruption would block operations.

### Option B - Local-first with asynchronous replication
Accepted because it preserves availability and still enables cloud services when available.

## Consecuencias

Local storage and synchronization become architectural concerns; cloud services must be optional.

## Reglas o restricciones derivadas

`EXAMPLE-ARCH-001`, `EXAMPLE-ARCH-003`.

## Referencias relacionadas

`model/system.yaml`, `model/deployment.yaml`.
