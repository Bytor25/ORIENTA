# F3.4 y F3.5 Cuentas: contraseña, recuperación, perfil y administradores

**Fecha:** 2026-11-19. **Estado:** servidor y pantallas implementados; 39 pruebas nuevas (682 en el backend), y el ciclo completo se verificó contra la aplicación local. Las pantallas no se vieron en un navegador. Migración `0007`.

## Qué hay

| Historia | Pantalla | Servidor |
|----------|----------|----------|
| HU-3.4.3 Pedir el enlace (V-10, paso 1) | `/recover` | `POST /auth/forgot-password` |
| HU-3.4.4 Restablecer con el enlace (V-10, paso 2) | `/reset?token=…` | `GET /auth/reset-password/check`, `POST /auth/reset-password` |
| HU-3.4.5 Cambiar la contraseña (V-21) | Perfil → *Cambiar contraseña* | `POST /auth/change-password` |
| HU-3.4.1 Enlaces del inicio de sesión | `/login`: *¿Olvidó su contraseña?* y *Volver al mapa* | — |
| HU-3.5.1 Registrar administrador (V-13) | `/admin/administrators/new` | `POST /admin/administrators` |
| HU-3.5.2 Perfil (V-11, V-12) | `/admin/profile` | `GET /auth/me` (ahora con rol), `PATCH /admin/profile` |
| HU-3.5.3 Eliminar mi cuenta (V-19) | Perfil → *Eliminar cuenta* | `POST /admin/profile/delete` |

## Comportamiento

- **Recuperación:** la respuesta es **siempre la misma**, exista o no la cuenta. Solo las cuentas *Active* reciben el enlace; el enlace vale **30 min**, se usa **una vez**, y uno nuevo **invalida los anteriores**. Espera de 60 s entre reenvíos y máximo 5 por hora. Solo se guarda el hash del enlace.
- **Contraseñas:** la política de `RN-14` y "distinta de la anterior" se aplican en el servidor; la pantalla muestra los requisitos que se van cumpliendo. Cambiar o restablecer la contraseña **cierra todas las sesiones** de esa cuenta.
- **Eliminar cuenta:** pasa a *Deleted*, se conserva el ID, el nombre queda "Usuario no disponible", el correo es ficticio y la contraseña `NULL`; se cierra la sesión y no se puede reactivar. Se puede volver a registrar el mismo correo.
- **Registrar administrador:** la cuenta queda *Active* de inmediato con la contraseña que se define; no existe registro público.

## Decisiones por defecto (a confirmar)

| Ref. | Decisión por defecto | Quién |
|------|----------------------|-------|
| `PA-29` | Enlace 30 min, reenvío cada 60 s, máximo 5 por hora | Director |
| `PA-40` | **No se puede eliminar al último administrador activo** | Director |
| `PA-48` | La contraseña la define quien registra; **no se obliga a cambiarla al primer ingreso** y no se envía por correo | Director |

## Correo (`PC-07` abierto)

No hay proveedor elegido. `EMAIL_BACKEND=log` (por defecto) **no envía nada: escribe el mensaje, con el enlace, en el registro del servidor**. Sirve para desarrollo; **en producción dejaría los enlaces en los registros**. Con `EMAIL_BACKEND=smtp` y `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM` se envía por SMTP con STARTTLS (el SMTP no se ha probado contra un servidor real). `PUBLIC_BASE_URL` arma los enlaces.

## Pendiente

| Pendiente | Nota |
|-----------|------|
| Elegir proveedor de correo y probar el envío real | `PC-07` |
| Límite por IP en la solicitud de recuperación | Hoy el límite es por cuenta; un atacante puede pedir enlaces a muchas cuentas |
| Verificar la contraseña actual con límite de intentos en *cambiar contraseña* y *eliminar cuenta* | Hoy solo el inicio de sesión tiene límite |
| Listado, edición y eliminación de otros administradores (V-33 a V-35) | No están en estas historias |
| Aviso al administrador cuando cambian su contraseña | Mejora posible |
