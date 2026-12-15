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
| Activar la cuenta (V-36) | `/activate?token=…` | `GET /auth/activation/check`, `POST /auth/activation` |
| Reenviar la activación (V-33) | `/admin/administrators` | `POST /admin/administrators/{id}/resend-activation` |
| HU-3.5.2 Perfil (V-11, V-12) | `/admin/profile` | `GET /auth/me` (ahora con rol), `PATCH /admin/profile` |
| HU-3.5.3 Eliminar mi cuenta (V-19) | Perfil → *Eliminar cuenta* | `POST /admin/profile/delete` |

## Comportamiento

- **Recuperación:** la respuesta es **siempre la misma**, exista o no la cuenta. Solo las cuentas *Active* reciben el enlace; el enlace vale **30 min**, se usa **una vez**, y uno nuevo **invalida los anteriores**. Espera de 60 s entre reenvíos y máximo 5 por hora. Solo se guarda el hash del enlace.
- **Contraseñas:** la política de `RN-14` y "distinta de la anterior" se aplican en el servidor; la pantalla muestra los requisitos que se van cumpliendo. Cambiar o restablecer la contraseña **cierra todas las sesiones** de esa cuenta.
- **Eliminar cuenta:** pasa a *Deleted*, se conserva el ID, el nombre queda "Usuario no disponible", el correo es ficticio y la contraseña `NULL`; se cierra la sesión y no se puede reactivar. Se puede volver a registrar el mismo correo.
- **Registrar administrador (2026-11-25):** solo nombre y correo; la cuenta queda *New*, sin contraseña, y se envía un enlace de activación (**24 h**, un solo uso). La persona define su contraseña en V-36 y la cuenta pasa a *Active*. El enlace se puede reenviar (espera de 60 s, máximo 5 por hora); cambiar el correo de una cuenta *New* manda uno nuevo; eliminarla lo anula. No existe registro público. Migración `0009`.
- **Envío:** si el correo falla, la cuenta queda registrada y se avisa para reenviar. La recuperación se envía **después de responder**, para que el tiempo de respuesta no delate qué cuentas existen.

## Decisiones por defecto (a confirmar)

| Ref. | Decisión por defecto | Quién |
|------|----------------------|-------|
| `PA-29` | Enlace 30 min, reenvío cada 60 s, máximo 5 por hora | Director |
| `PA-40` | **No se puede eliminar al último administrador activo** | Director |
| `PA-48` | Enlace de activación de 24 h, reenviable; no hay contraseña temporal (sigue la especificación, `D-55`) | Director |

## Correo (`ADR-0017`)

`EMAIL_BACKEND=log` (por defecto) **no envía nada: escribe el mensaje, con el enlace, en el registro del servidor**. Sirve para desarrollo; **en producción dejaría los enlaces en los registros**. Con `EMAIL_BACKEND=smtp` se envía por SMTP: Gmail en desarrollo (paso a paso en [correo.md](correo.md)); el proveedor de producción depende del dominio (`D-12`).

## Pendiente

| Pendiente | Nota |
|-----------|------|
| Elegir el proveedor de producción y evitar que los correos lleguen a *spam* (el envío por Gmail se probó el 2026-11-25) | `PC-07`, `D-12` |
| Aviso al administrador cuando cambian su contraseña | Mejora posible |
