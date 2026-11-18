# Frontend de Monitoreo Ambiental UCO

Aplicacion Next.js (App Router) con TypeScript estricto y organizacion por
dominio para facilitar la migracion evolutiva hacia la estructura definida en
`frontend_estructura.md`.

## Ejecutar en local

```powershell
npm install
Copy-Item .env.example .env.local
npm run dev
```

## Scripts disponibles

- `npm run dev`: servidor de desarrollo.
- `npm run build`: compilacion de produccion.
- `npm run start`: levantar build de produccion local.
- `npm run lint`: reglas de lint de Next.
- `npm run typecheck`: verificacion de tipos TypeScript.

## Estructura principal

```
src/
	app/                    # Rutas Next.js
	api/                    # Cliente HTTP y servicios por dominio
		errors.ts
		http.ts
		services/
	features/               # Logica de negocio por funcionalidad
		dashboard/
		stations/
		alerts/
	components/             # Componentes compartidos y de UI
		charts/
		status/
		ui/
	i18n/
	lib/
	styles/
	types/
```

## Capa API

- `src/api/http.ts` centraliza llamadas HTTP (`credentials: include`).
- `src/api/errors.ts` traduce errores de backend a `ApiError` y soporta
  Problem Details y errores de validacion de FastAPI.
- `src/api/services/*.ts` organiza endpoints por dominio.

## Compatibilidad temporal

Se conservaron rutas heredadas en `src/services` y algunos componentes en
`src/components/*` como re-exportaciones para evitar ruptura mientras termina
la migracion completa a `features/`.
