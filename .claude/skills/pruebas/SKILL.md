---
name: pruebas
description: Estrategia de pruebas del proyecto con pytest, Vitest y Playwright. Usar al escribir pruebas o elegir su nivel.
user-invocable: false
---

# Pruebas

## Nivel

- **Unidad**: reglas puras como validación, conversión de unidades, calibración y evaluación de alertas.
- **Integración del backend**: endpoints y consultas contra PostgreSQL con TimescaleDB real en contenedor. SQLite no reproduce hypertables, `ON CONFLICT` ni zonas horarias.
- **Componente**: interacción y estados con Vitest y Testing Library, buscando por rol o etiqueta.
- **Extremo a extremo**: pocos flujos críticos con Playwright, como iniciar sesión, ver una estación y recibir una alerta. Los componentes de servidor asíncronos se prueban mejor aquí.

## Backend

- Usa `httpx.AsyncClient` con `ASGITransport`, y sustituye dependencias con `app.dependency_overrides`, limpiándolas al final.
- Aísla cada prueba con una transacción que se revierte.
- Controla el reloj; no uses esperas reales.
- Simula el proveedor externo en su adaptador, no las funciones propias.

## Casos obligatorios en ingesta

- Mensaje duplicado, tardío, desordenado y con hora futura
- Lectura parcial: una variable inválida y el resto correctas
- Cero frente a nulo, y los límites exactos de cada rango
- Estación desconocida o que intenta publicar como otra
- Fallo de la base: el mensaje puede reintentarse sin duplicar

## Casos obligatorios en la API

Sin sesión, sin permiso, objeto de otro usuario, entrada inválida y límite de paginación.

## Calidad

- El nombre describe el comportamiento esperado.
- Una prueba intermitente se corrige o se retira con un bug registrado; no se reintenta hasta que pase.
- La cobertura señala zonas sin probar. No es un objetivo.

Comandos con poca salida: `python -m pytest -q --tb=short --maxfail=5 <ruta>` desde `backend/`. El frontend aún no tiene Vitest ni Playwright instalados: añadirlos requiere decir qué resuelven.
