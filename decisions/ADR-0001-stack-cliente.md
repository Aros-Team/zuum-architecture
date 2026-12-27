# ADR-0001: Stack del cliente local-first

- **Estado:** Propuesto
- **Fecha de creación:** 27-12-2026
- **Fecha de aprobación:** pendiente
- **Última modificación:** 27-12-2026
- **Responsable de la decisión:** Equipo Aros
- **Preocupaciones:** operación offline, instalación en equipos modestos, cobertura Windows y Android, mantenibilidad por un equipo pequeño
- **Elementos de arquitectura afectados:** POS local, núcleo local, panel web, despliegue en terminales

## Contexto

Zuum es un sistema local-first para negocios gastronómicos: la operación del turno debe funcionar sin internet y sin cuenta en la nube. El POS se instala en Windows y Android, en equipos modestos, y el equipo de Aros ya trabaja con Angular y Java en otros proyectos.

## Problema

Elegir la tecnología del cliente POS que permita reutilizar la experiencia del equipo, empaquetar una sola interfaz para escritorio y móvil, operar con SQLite local y acceder a impresión y certificados nativos sin depender de la nube.

## Decisión

Construir el POS con Angular 21 y Tauri 2 (TypeScript), con un núcleo de dominio en Rust y SQLite embebido, empaquetado inicialmente para Windows y Android.

## Alternativas consideradas

### Opción A - Flutter
Una sola base de widgets madura en móvil y escritorio, pero obliga a introducir Dart y reescribir componentes visuales que el equipo ya domina en Angular.

### Opción B - Electron + Angular
Máxima familiaridad web, pero instaladores y consumo de memoria mayores y sin camino móvil claro.

### Opción C - PWA
Despliegue trivial, pero acceso limitado a impresión nativa, almacenamiento local persistente y ciclo de vida en escritorio; no cumple el objetivo de impresión y operación local robusta.

### Opción D - Angular + Tauri 2 + Rust + SQLite
Reutiliza la experiencia Angular del equipo y concentra transacciones, outbox, LAN, impresión y firma en un núcleo Rust probado sin interfaz.

## Consecuencias

- La interfaz reutiliza conocimientos de Angular; el núcleo en Rust concentra las operaciones críticas y se puede probar sin interfaz.
- El equipo debe adquirir experiencia en Rust y validar plugins nativos de impresión y certificados en Android.
- Se recomienda un prototipo temprano de venta offline, impresión y sincronización en Windows y Android antes de construir todos los módulos.
- La decisión queda propuesta hasta validar el prototipo y la aprobación del equipo.

## Reglas o restricciones derivadas

`ZUUM-ARCH-001` (los módulos locales no dependen de módulos cloud) y `ZUUM-ARCH-002` (la venta offline debe tener una prueba arquitectónica anotada).

## Referencias relacionadas

- `docs/arquitectura/referencia-v0.2/` (documento de arquitectura v0.2, ADR-0001 original).
- Tauri 2: https://v2.tauri.app/
- C4 model: https://c4model.com/
