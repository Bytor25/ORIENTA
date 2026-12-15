# ADR-0017: Proveedor de correo

- Estado: Propuesta (decidido para desarrollo; producción pendiente)
- Fecha: 2026-11-25
- Relacionado con: `PC-07`, `D-12`, `RF-91`, `RF-121`, `RF-353`, HU-3.4.3, HU-3.5.1, V-10, V-13, V-36

## Contexto

La plataforma envía dos correos: el enlace de recuperación de contraseña y el de activación de las cuentas
de administrador. El volumen es muy bajo. Todavía no hay dominio propio (`D-12`).

## Opciones

| Opción | A favor | En contra |
|--------|---------|-----------|
| Gmail (SMTP con contraseña de aplicación) | Funciona sin dominio y envía a cualquier destinatario; gratis | Límite aproximado de 500 al día; el remitente es una cuenta `@gmail.com`; la contraseña de aplicación se revoca si cambia la de la cuenta |
| Brevo | 300 al día gratis; remitente institucional | En la práctica exige un dominio propio autenticado |
| Amazon SES | Muy barato a gran volumen | Cuenta AWS con tarjeta; sin salir del *sandbox* solo envía a direcciones verificadas |
| SMTP institucional de la UCO | Remitente oficial | Depende de la oficina de TI; no se ha consultado |

## Decisión

- **Desarrollo y pruebas:** una cuenta de Gmail exclusiva del proyecto.
- **Producción:** por decidir cuando haya dominio (candidatos: SMTP de la UCO o Brevo).

El backend envía por **SMTP estándar** (`app/auth/mail.py`), así que cambiar de proveedor es cambiar
variables de entorno, sin tocar código.

## Consecuencias

- Probado el 2026-11-25: activación y recuperación funcionan con Gmail, pero los mensajes llegaron a *spam*.
- `SMTP_PASSWORD` vive solo en el entorno o en `backend/.env`; nunca en el repositorio.
- Los límites y condiciones de los proveedores se consultaron el 2026-11-25 y pueden cambiar.
- Antes de producción: definir quién es titular de la cuenta (`RG-04`) y configurar el dominio (SPF, DKIM).
