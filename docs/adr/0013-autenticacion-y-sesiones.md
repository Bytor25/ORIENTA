# ADR-0013: Autenticación con sesiones en el servidor y contraseñas Argon2id

- Estado: Propuesta (implementada; falta el aval del director)
- Fecha: 2026-11-19
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `RNF-03`, `RNF-07`, `RN-06`, `RN-07`, `RN-14`, `RN-20`, `RQ-01`, `RQ-05`, `RQ-06`, `RQ-07`, `RQ-09`, `RQ-48`, `PA-29`, `PA-40`, `PA-48`, F3.4, F3.5

## Contexto

- Solo los administradores tienen cuenta; los visitantes no se registran. Son pocas personas (el equipo y los investigadores).
- La interfaz está en un origen (puerto 3000 o su dominio) y la API en otro, así que hay que aceptar solicitudes entre orígenes sin abrir la puerta a solicitudes falsificadas (CSRF).
- Hay que poder **cerrar una sesión de verdad** (`RQ-07`) y cerrar todas las de una cuenta al cambiar la contraseña o eliminarla (`RQ-48`).
- La pantalla de inicio de sesión es pública y recibe ataques de fuerza bruta (`RQ-05`).

## Opciones consideradas

| Opción | Resumen |
|--------|---------|
| **A. Sesión en el servidor** con cookie `HttpOnly` | El servidor guarda la sesión; se puede revocar al instante; cada petición consulta la base |
| B. JWT sin estado | Sin consulta a la base por petición; **no se puede revocar** antes de que venza sin una lista de revocación (que equivale a una sesión en el servidor) |
| C. Proveedor externo (Keycloak, Auth0, Microsoft Entra) | Menos código propio; otra pieza que operar o pagar, y dependencia externa para unas pocas cuentas |

## Decisión

**Opción A**, con estas reglas (todas implementadas y probadas):

- **Sesión:** token aleatorio de 256 bits en una cookie `HttpOnly`, `SameSite=Lax` y `Secure` (en producción). En la base solo se guarda el **SHA-256** del token. Vence a las **12 horas** y por **30 minutos de inactividad**.
- **Contraseñas:** **Argon2id** con sal (`argon2-cffi`), política `RN-14` (8 caracteres, minúscula, mayúscula, número y símbolo), distinta de la anterior (`RN-07`).
- **CSRF:** las acciones que cambian datos exigen el encabezado `X-Requested-With`, que un formulario de otro sitio no puede enviar y que obliga a una verificación previa de CORS; se suma `SameSite=Lax`.
- **Inicio de sesión:** un solo mensaje de error para cualquier fallo y una contraseña ficticia verificada cuando la cuenta no existe, para que ni el mensaje ni el tiempo revelen qué correos existen (`RQ-09`). **Límite de intentos** por cuenta (5) y por IP (20) en 15 minutos, con bloqueo progresivo de 1 a 30 minutos; los intentos se guardan con hash.
- **Revocación:** cambiar o restablecer la contraseña y eliminar la cuenta cierran **todas** las sesiones.
- **Recuperación de contraseña:** enlace de un solo uso, de 30 minutos, que se invalida si se pide otro; solo se guarda su hash; respuesta idéntica exista o no la cuenta.
- **Cuentas:** no hay registro público; un administrador registra a otro. Eliminar una cuenta la anonimiza y conserva el ID (`RN-20`).

## Justificación y fuentes

1. **Revocación inmediata** (`RQ-07`, `RQ-48`): con JWT habría que mantener igualmente una lista en el servidor.
2. **Escala:** unas pocas cuentas hacen irrelevante el costo de consultar la base en cada petición.
3. **Sin dependencias externas ni costo** (`R-01`).
4. **Argon2id** es la recomendación vigente de OWASP para almacenar contraseñas.

## Consecuencias

**Positivas:** cierre de sesión real, sin secretos en el navegador, y todo el comportamiento cubierto por pruebas (`test_auth.py`, `test_login_limits.py`, `test_accounts.py`).

**Negativas / pendientes**
- Cada petición de administrador **escribe** en la base (actualiza la última actividad).
- **Las sesiones vencidas nunca se borran:** falta una limpieza periódica.
- Los límites por IP dependen de que la IP sea la real: detrás de un proxy hay que configurar `FORWARDED_ALLOW_IPS`.
- Faltan límites en *cambiar contraseña*, *eliminar cuenta* y *olvidé mi contraseña* por IP, y avisar por correo a la persona (ver `pendientes.md`).
- Sin segundo factor de autenticación.
- Quedan abiertas `PA-29`, `PA-40` y `PA-48`.

## Aceptación

Pendiente de registrar en el acta del Release.
