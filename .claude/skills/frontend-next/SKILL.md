---
name: frontend-next
description: Patrones de Next.js App Router, React, TypeScript y Tailwind v4 del proyecto. Usar al crear o revisar páginas, componentes, formularios, gráficos o caché.
user-invocable: false
---

# Frontend

La documentación de la versión instalada prevalece sobre este archivo. Versiones verificadas: `docs/ai/stack.md`.

## Estructura

    frontend/src/
      app/             rutas, layouts, loading, error
      features/<dominio>/   componentes, hooks, acceso a datos y esquemas
      components/ui/   piezas sin lógica de negocio
      lib/             cliente de API, utilidades

## Next.js y React

- Componentes de servidor por defecto. Pon `"use client"` en la hoja interactiva, no en la página.
- `params`, `searchParams`, `cookies()` y `headers()` son asíncronos.
- En Next.js 16 el archivo es `proxy.ts`, antes `middleware.ts`. Úsalo para redirecciones; la autorización se comprueba junto al dato.
- Una Server Action es un endpoint público: valida la entrada y los permisos dentro de ella.
- Marca con `server-only` los módulos que usan secretos. Solo `NEXT_PUBLIC_*` llega al navegador.
- Decide el caché de forma explícita. Nunca compartas en caché respuestas que dependen del usuario.
- No uses `useEffect` para derivar estado ni para cargar datos iniciales. No agregues `useMemo` por costumbre si React Compiler está activo.
- Guarda en la URL los filtros y el rango de fechas, para que una vista se pueda compartir.

## Contrato con la API

- Los tipos de API hoy se escriben a mano en `frontend/src` (no hay generador). Si se adopta uno, que salga del OpenAPI de FastAPI.
- Valida en tiempo de ejecución solo las fronteras: formularios y respuestas no confiables.
- Centraliza errores, autenticación y tiempo límite en un cliente.

## Datos de estaciones

- Muestra siempre unidad, hora de la última medición y si está desactualizada.
- Pide series agregadas según el rango y el ancho del gráfico. Un mes a 30 segundos son unos 86.400 puntos por variable y estación.
- Un hueco en los datos se dibuja como hueco, no como línea continua.
- Para actualizar cada 30 segundos basta con consultas periódicas pausadas en segundo plano. Justifica un WebSocket antes de agregarlo.
- Carga mapas y gráficos de forma diferida.

## Tailwind y accesibilidad

- El proyecto usa Tailwind 3.4: se configura en `frontend/tailwind.config.ts`. Usa tokens del tema, no valores sueltos repetidos.
- Escribe las clases completas: `bg-${color}-500` no se genera.
- No comuniques una alerta solo con color. Mantén foco visible, etiquetas en campos y contraste AA.

## TypeScript

`strict` activo, sin `any`. Usa uniones discriminadas para los estados de carga.

## Antes de terminar

Lint, tipos y pruebas de lo afectado. Ejecuta el build si cambiaste rutas, caché o configuración.
