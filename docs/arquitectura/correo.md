# Correo: cómo configurarlo

La plataforma envía correo para **activar cuentas** (V-36) y **recuperar la contraseña** (V-10).
Decisión del proveedor: [ADR-0017](../adr/0017-proveedor-de-correo.md).

## Modos

| `EMAIL_BACKEND` | Qué hace |
|-----------------|----------|
| `log` (por defecto) | No envía: escribe el mensaje, **con el enlace**, en el registro del servidor. Solo desarrollo |
| `smtp` | Envía por SMTP (STARTTLS en el puerto 587, o SSL en el 465) |

## Gmail paso a paso (desarrollo)

1. **Crear una cuenta de Gmail solo para el proyecto** en <https://accounts.google.com/signup>.
   No use su cuenta personal: la clave que se genera permite enviar correo en nombre de la cuenta.
2. **Activar la verificación en dos pasos:** <https://myaccount.google.com/security> → *Verificación en
   dos pasos*. Sin ella no existen las contraseñas de aplicación.
3. **Generar la contraseña de aplicación:** <https://myaccount.google.com/apppasswords> → escriba un
   nombre (por ejemplo `ORIENTA`) → *Crear*. Google muestra **16 letras** una sola vez; cópielas sin
   espacios.
4. **Configurar el backend** añadiendo al final de `backend/.env` (Git lo ignora):

   ```dotenv
   EMAIL_BACKEND=smtp
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USERNAME=cuenta.del.proyecto@gmail.com
   SMTP_PASSWORD=las16letrassinespacios
   SMTP_FROM=ORIENTA <cuenta.del.proyecto@gmail.com>
   PUBLIC_BASE_URL=http://localhost:3000
   ```

5. **Probar el envío** desde `backend/`, con un correo que usted pueda abrir:

   ```powershell
   ..\.venv\Scripts\python.exe -m app.auth.send_test_mail su.correo@ejemplo.org
   ```

6. **Aplicar las migraciones y reiniciar el backend** (la configuración se lee al arrancar):

   ```powershell
   ..\.venv\Scripts\python.exe -m alembic upgrade head
   ..\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
   ```

   Si usa una base distinta de la de `.env`, defina antes `$env:DATABASE_URL`.
7. **Probar la activación:** en *Administradores → Registrar administrador* use un correo real que no
   tenga cuenta; abra el enlace recibido, defina la contraseña e inicie sesión.
8. **Probar la recuperación:** en el inicio de sesión, *¿Olvidó su contraseña?*, con ese mismo correo.

Con `docker compose`, las mismas variables van en el `.env` de la raíz.

## Errores frecuentes

| Mensaje | Causa y arreglo |
|---------|-----------------|
| `SMTPAuthenticationError` (535) | Se usó la contraseña normal, la de aplicación está mal copiada o se revocó al cambiar la contraseña de la cuenta. Genere otra |
| No aparece *Contraseñas de aplicaciones* | Falta la verificación en dos pasos, o la cuenta es institucional y el administrador lo bloquea |
| `TimeoutError` o conexión rechazada | La red bloquea el puerto 587; pruebe `SMTP_PORT=465` u otra red |
| El correo no llega o cae en *spam* | Observado el 2026-11-25 con la cuenta nueva del proyecto: marque *No es spam* y avise al destinatario que revise esa carpeta. Probablemente influyen la cuenta recién creada y el enlace a `localhost`. Para producción: dominio propio con SPF, DKIM y DMARC. Si el destinatario no existe, Gmail devuelve el rebote a la cuenta remitente |
| El enlace no abre desde el celular | Apunta a `localhost`: solo funciona en el equipo donde corre la web. Cambie `PUBLIC_BASE_URL` al publicar |

## Cambiar de proveedor

Solo cambian `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` y `SMTP_FROM`. Brevo usa
`smtp-relay.brevo.com:587` y exige autenticar el dominio.

## Seguridad

- `SMTP_PASSWORD` no se sube al repositorio ni se comparte por chat. Si se filtra, elimínela en
  <https://myaccount.google.com/apppasswords> y genere otra.
- Los enlaces son de un solo uso y solo se guarda su *hash*. Activación: 24 h; recuperación: 30 min.
- Si el envío falla, el registro anota el tipo de error, no el enlace.
