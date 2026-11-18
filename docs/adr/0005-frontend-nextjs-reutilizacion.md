# ADR-0005: Frontend en Next.js con TypeScript (reutiliza el prototipo)

- Estado: Propuesta. **Reemplaza la propuesta anterior "React + Vite + TypeScript"** del documento fundacional original (`ADR-005`), que nunca llegó a *Aceptada*.
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0008`, `ADR-0009`, `RNF-01`, `RNF-02`, `RNF-12`, `RG-07`, criterio C7

## Contexto

- El documento fundacional proponía React + Vite, y `frontend_estructura.md` describe esa estructura.
- El repositorio contiene un **prototipo en Next.js 16 con React 19, Tailwind y Recharts**, con panel, listado y detalle de estaciones, alertas y gráficos.
- Quedan unas 153 horas netas del equipo hasta la entrega del 2027-01-08 (`cronograma_proyecto.md` §4); rehacer la interfaz las consumiría.
- Los requisitos no exigen posicionamiento en buscadores.
- El equipo decidió el 2026-11-18 reutilizar la interfaz Next.js.

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Reutilizar Next.js** | Pantallas y componentes ya hechos; ahorra horas | Un proceso Node en producción; hay carpetas duplicadas por consolidar; arrastra *fallbacks* `VITE_*` |
| **B. Rehacer con React + Vite** | Archivos estáticos, sin proceso Node; estructura ya documentada | Rehacer lo construido; consume horas que no hay |
| **C. Next.js con exportación estática** | Sin proceso Node | Las rutas dinámicas (`/stations/[id]`) y la carga de datos en el cliente exigen cuidado adicional |

## Decisión

**Opción A: Next.js** (App Router) con **TypeScript en modo estricto**, desplegado como contenedor `standalone` detrás de Caddy. Los datos se obtienen de `/api`; la web **no** accede a la base de datos. Estilos con Tailwind (ya en uso).

Condiciones:
1. Consolidar el código duplicado en una sola estructura por funcionalidad (`features/`) antes de agregar vistas.
2. Eliminar los *fallbacks* `VITE_*`.
3. Las librerías de gráficas y mapas se usan a través de componentes propios (`ADR-0008`).
4. Medir la memoria del contenedor en `pruebas`; si excede lo previsto, evaluar la opción C.

## Justificación y fuentes

1. **Restricción de tiempo:** `R-03` y la capacidad del equipo en `cronograma_proyecto.md` §4; reutilizar lo hecho es la forma más barata de avanzar.
2. **Principio de decidir con evidencia y con el menor cambio** que cumple los requisitos (`ADR-0018`; Boehm y Turner, 2003, sobre elegir según el contexto del proyecto).
3. **Criterio C7** de `contextualizacion.md` §7.3: el equipo ya trabajó en esta pila.
4. Los requisitos de usabilidad y accesibilidad (`RNF-01`, `RNF-02`, `RNF-12`) no dependen de Vite ni de Next.js.

## Consecuencias

**Positivas:** pantallas disponibles desde el Sprint 09; menos retrabajo.

**Negativas / pendientes**
- Un contenedor más en la VM (memoria estimada de 0,5 GB, por medir).
- Actualizar o reemplazar `frontend_estructura.md` y la sección 8.5 y el `ADR-005` del documento fundacional.
- Next.js cambia con rapidez de versión: fijar versiones en `package.json`.

## Aceptación

Pendiente de registrar en el acta del Release.
