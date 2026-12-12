# SOS por correo electrónico (Outlook / Thunderbird) — Documentación (ES)

[Índice](../README.md) · **Español** · [English](README.en.md) · [Bable](README.ast.md)

Script local que envía un aviso SOS a **contactos de emergencia que tú
preconfiguras**, usando tus propias cuentas SMTP autenticadas de
Outlook/Thunderbird, con plugins opcionales de contexto
`paginas_amarillas_*`. En una emergencia real llama también al **112/911**:
el correo no es un servicio de emergencias.

## 1. Por qué no correos temporales

Los servicios de correo temporal/desechable son casi siempre solo de
recepción: no ofrecen SMTP para enviar. Un SOS anónimo o suplantando otra
dirección sería rechazado por SPF/DKIM/DMARC o tratado como falsa
alarma/spam. Por eso se usan cuentas reales tuyas, con inicio de sesión
SMTP, y solo destinatarios de tu lista de emergencia.

## 2. Instalación y puesta en marcha

Requisitos: Python ≥ 3.9 (solo biblioteca estándar) y Git.

```bash
git clone https://github.com/BENDER35/panic-paginas.git
# o el espejo / mirror en GitLab:
# git clone https://gitlab.com/BENDER_5000/panic-paginas.git
cd panic-paginas
cp config.example.json sos_config.json
```

Edita `sos_config.json`:

- `emergency_contacts`: lista explícita de correos de emergencia.
- `accounts`: tus cuentas SMTP. Outlook personal:
  `smtp-mail.outlook.com`, puerto 587, STARTTLS. Si tu cuenta exige OAuth2
  y no acepta contraseña SMTP, usa una contraseña de aplicación si está
  disponible o una cuenta ya autorizada en Thunderbird.
- `cooldown_seconds`: espera mínima entre envíos (60 s por defecto).

La contraseña **nunca** va en el JSON; va en la variable de entorno que
indique `password_env`:

```bash
export OUTLOOK_PASSWORD='tu-contraseña-de-aplicación'
```

### Descubrir cuentas de Thunderbird

```bash
python3 sos_email.py --list-accounts --thunderbird
```

Lee host, puerto y usuario de `~/.thunderbird/*/prefs.js` (y rutas snap).
**No** descifra contraseñas (están cifradas en `logins.json`/`key4.db`):
cada contraseña se pone en su variable `SMTP_PASS_<USUARIO>`. Soporta
587 (STARTTLS) y 465 (SSL implícito).

### Probar y enviar

```bash
python3 sos_email.py --config sos_config.json --dry-run   # no envía, solo muestra
python3 sos_email.py --config sos_config.json --send --confirm SOS \
    --location "40.4168,-3.7038" --note "Necesito ayuda"
```

- El envío real exige `--send --confirm SOS`.
- `--force` ignora el cooldown (solo emergencia real).
- Si una cuenta falla, prueba la siguiente de la lista.
- Registro en `sos_log.txt` (excluido del repositorio por `.gitignore`).

### Opciones

| Opción | Efecto |
|---|---|
| `--dry-run` | (Defecto) Muestra el mensaje, no envía. |
| `--send --confirm SOS` | Envía de verdad. |
| `--thunderbird` | Añade cuentas SMTP descubiertas de Thunderbird. |
| `--list-accounts` | Lista cuentas y si su contraseña está definida. |
| `--list-plugins` | Lista los `paginas_amarillas_*.py` detectados. |
| `--location X` / `--note T` | Ubicación declarada y nota del aviso. |
| `--config RUTA` | Configuración alternativa (defecto `sos_config.json`). |

## 3. Plugins `paginas_amarillas_*`

```bash
python3 sos_email.py --list-plugins
```

Se cargan automáticamente todos los `paginas_amarillas_*.py` de esta
carpeta (o de `./scripts/`). Si exponen `get_sos_context()` (o
`obtener_contexto_sos()`), el diccionario devuelto se adjunta como
contexto al SOS. Un plugin que falle queda registrado pero no bloquea el
envío. Por diseño los plugins **no** pueden fijar destinatarios (cualquier
clave `recipients` se ignora): así un script de Páginas Amarillas no puede
convertir el SOS en un envío masivo. Ver
[`paginas_amarillas_ejemplo_contexto.py`](../paginas_amarillas_ejemplo_contexto.py).

## 4. Mirror automático bidireccional GitHub ↔ GitLab

Ambos repositorios se mantienen sincronizados automáticamente:

- GitHub: <https://github.com/BENDER35/panic-paginas>
- GitLab: <https://gitlab.com/BENDER_5000/panic-paginas>

Sentido GitHub → GitLab: el workflow de GitHub
(`.github/workflows/mirror-to-gitlab.yml`) ejecuta
[`scripts/mirror-push.sh`](../scripts/mirror-push.sh):

1. Compara los refs (`ls-remote`) de origen y destino. Si son iguales,
   termina sin hacer nada — esto evita bucles entre mirrors.
2. Si el destino tiene commits que no están en el origen (divergencia)
   o una rama/tag que el origen no tiene, **aborta con error** en vez de
   sobrescribir: la divergencia se resuelve a mano.
3. Si el destino es ancestro del origen, hace `push --mirror`.

Sentido GitLab → GitHub: *push mirror* nativo de GitLab (Settings →
Repository → Mirroring, espejo remoto de empuje), ejecutado en los
servidores de GitLab. Se eligió este mecanismo porque un job de CI
automático en GitLab.com falló con `ci_quota_exceeded` (cuota de CI
agotada; el job ni siquiera arrancaba), mientras que el espejo nativo
no consume minutos de CI. El job de `.gitlab-ci.yml` queda solo como
respaldo manual.

Credenciales (nunca en el código): secreto `GITLAB_MIRROR_TOKEN` en
GitHub, URL del espejo de GitLab con un token de GitHub embebido y
variable enmascarada `GITHUB_MIRROR_TOKEN` (respaldo) en GitLab. Si un
token caduca o se revoca, hay que renovarlo y volver a guardarlo; el
workflow de GitHub fallará visiblemente hasta hacerlo. Para forzar una
sincronización manual: *Actions/workflow_dispatch* en GitHub o
`POST /projects/:id/remote_mirrors/:id/sync` en la API de GitLab.

## 5. Releases en ZIP

Cada versión etiquetada (`vX.Y.Z`) publica
`panic-paginas-vX.Y.Z.zip` como adjunto en las *Releases* de GitHub y de
GitLab. El ZIP se genera con `git archive` desde la etiqueta y contiene
código y documentación, sin secretos ni archivos locales. Para
generarlo: `scripts/build-release-zip.sh vX.Y.Z`.

## 6. Seguridad

- `--dry-run` por defecto; envío real solo con `--confirm SOS`.
- Contraseñas solo por variables de entorno; `sos_config.json`, logs y
  estado están en `.gitignore`.
- Destinatarios únicamente de `emergency_contacts`.
- Cooldown anti-bucles y registro de envíos.
