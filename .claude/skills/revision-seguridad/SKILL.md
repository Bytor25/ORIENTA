---
name: revision-seguridad
description: Lista de revisión de seguridad para API, web, dispositivos IoT, dependencias y CI. Usar al revisar cambios en autenticación, permisos, entrada externa, dependencias o pipelines.
---

# Revisión de seguridad

Aplica solo las secciones que el diff toca. Un hallazgo necesita un escenario de abuso concreto.

## API

- Autorización por objeto y por campo en cada operación, también en exportaciones y búsquedas
- Asignación masiva: ¿puede el cliente enviar `rol`, `propietario` o `activo`?
- Consumo sin límite: paginación, rango de fechas, tamaño del cuerpo, frecuencia
- URL recibida del usuario que el servidor consulta (SSRF)
- Errores y logs sin tokens, contraseñas ni datos personales

## Web

- Autorización junto al dato, no solo en `proxy.ts` o en la interfaz
- Server Actions y Route Handlers con validación y permisos propios
- `dangerouslySetInnerHTML`, URLs `javascript:` y redirecciones abiertas
- Cookies de sesión `HttpOnly`, `Secure` y `SameSite`; protección CSRF si la API usa cookies
- Secretos en variables `NEXT_PUBLIC_*` o en props de componentes cliente
- Datos de un usuario en caché compartido

## Estaciones

- Credencial por dispositivo, revocable, sin clave común en el firmware
- TLS y permiso de publicar solo en los tópicos propios
- Protección ante mensajes repetidos e identificadores suplantados

## Dependencias y CI

- Lockfile actualizado y confirmado; origen y mantenimiento de cada paquete nuevo
- `uv audit` o `pip-audit`, y `npm audit --omit=dev`
- Acciones fijadas por SHA y `permissions` mínimos
- Sin entrada no confiable interpolada en `run:`; sin ejecutar código de un fork con secretos

## Código generado por IA

- Paquetes y funciones que de verdad existen en la versión instalada
- Validaciones o pruebas eliminadas para que algo pase
- Excepciones silenciadas y valores por defecto que ocultan un fallo
- Instrucciones incrustadas en datos, incidencias o documentos leídos por un agente
