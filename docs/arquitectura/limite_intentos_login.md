# Límite de intentos de inicio de sesión (`RQ-05`)

**Fecha:** 2026-11-18. **Estado:** implementado y probado (16 pruebas; 643 en el backend) y verificado en la aplicación local. Migración `0006`.

## Reglas (valores propuestos, a validar)

| Regla | Valor | Ajuste (variable de entorno) |
|-------|-------|------------------------------|
| Fallos por **cuenta** antes de bloquear | 5 | `LOGIN_MAX_FAILURES_ACCOUNT` |
| Fallos por **IP** antes de bloquear | 20 | `LOGIN_MAX_FAILURES_IP` |
| Ventana en que se cuentan los fallos | 15 min | `LOGIN_WINDOW_MINUTES` |
| Bloqueo | 1 min al llegar al límite; se duplica con cada fallo extra | — |
| Bloqueo máximo | 30 min | `LOGIN_MAX_LOCK_MINUTES` |

## Comportamiento

- Bloqueado: responde **429** con `Retry-After` y "Demasiados intentos fallidos. Intente de nuevo en N minutos".
- **No se comprueba la contraseña mientras dure el bloqueo**: acertarla no lo salta.
- **Una cuenta inexistente se bloquea igual que una real**, con el mismo mensaje: no se pueden descubrir correos válidos (`RQ-09`).
- Los intentos bloqueados no se cuentan, así que el bloqueo no se alarga indefinidamente.
- Un inicio correcto borra los fallos de esa cuenta (no los de la IP).
- El correo se normaliza (mayúsculas y espacios no esquivan el límite).
- Los intentos viven en la base de datos (`intento_login`), por lo que el límite vale con varios procesos o tras reiniciar. La clave es un SHA-256: **no se guardan correos ni IP en claro**, ni se escriben en el registro.

## Limitaciones conocidas

| Limitación | Qué hacer |
|------------|-----------|
| La IP es la del socket. **Detrás de un proxy inverso todas las personas parecerían una sola IP** | Al desplegar, configurar el proxy y confiar en su encabezado `X-Forwarded-For` solo de ese proxy (no implementado) |
| Un atacante puede bloquear a un administrador legítimo fallando a propósito con su correo (máximo 30 min cada vez) | Es el costo habitual de este diseño; lo limita el tope de 30 min y el límite por IP |
| Sin CAPTCHA tras varios fallos (`RQ-10`) | Pendiente; decidir si hace falta |
| No hay aviso al administrador de intentos sobre su cuenta | Posible mejora |
