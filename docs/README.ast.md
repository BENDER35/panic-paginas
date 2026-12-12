# Avisu SOS por corréu electrónicu (Outlook / Thunderbird) — Documentación (AST)

[Índiz](../README.md) · [Español](README.es.md) · [English](README.en.md) · **Bable / Asturianu**

Script llocal que unvia un avisu SOS a **contactos d'emerxencia que tu
preconfigures**, usando les tos propies cuentes SMTP autenticaes
d'Outlook/Thunderbird, con plugins opcionales de contestu
`paginas_amarillas_*`. Nuna emerxencia real llama tamién al **112/911**:
el corréu nun ye un serviciu d'emerxencies.

## 1. Por qué nun usar correos temporales

Los servicios de corréu temporal/desechable son casi siempres solo de
receición: nun ufren SMTP pa unviar. Un SOS anónimu o suplantando otra
direición sería refugáu por SPF/DKIM/DMARC o tratáu como falsa alarma/
spam. Por eso s'usen cuentes reales tuyes, con aniciu de sesión SMTP, y
solo destinaos de la to llista d'emerxencia.

## 2. Instalación y puesta en marcha

Requisitos: Python ≥ 3.9 (solo biblioteca estándar) y Git.

```bash
git clone https://github.com/BENDER35/panic-paginas.git
# o l'espeyu en GitLab:
# git clone https://gitlab.com/BENDER_5000/panic-paginas.git
cd panic-paginas
cp config.example.json sos_config.json
```

Edita `sos_config.json`:

- `emergency_contacts`: llista esplícita de correos d'emerxencia.
- `accounts`: les tos cuentes SMTP. Outlook personal:
  `smtp-mail.outlook.com`, puertu 587, STARTTLS. Si la to cuenta esixe
  OAuth2 y nun aceuta contrasenya SMTP, usa una contrasenya d'aplicación
  si ta disponible o una cuenta yá autorizada en Thunderbird.
- `cooldown_seconds`: espera mínima ente unvios (60 s por defeutu).

La contrasenya **nunca** va nel JSON; va na variable d'entornu que
indique `password_env`:

```bash
export OUTLOOK_PASSWORD='la to contrasenya d'aplicación'
```

### Afayar cuentes de Thunderbird

```bash
python3 sos_email.py --list-accounts --thunderbird
```

Llei l'anfitrión, el puertu y l'usuariu de `~/.thunderbird/*/prefs.js`
(tamién rutes snap). **Nun** descifra contrasenyes (tán cifraes en
`logins.json`/`key4.db`): pon cada contrasenya na so variable
`SMTP_PASS_<USUARIU>`. Sofita 587 (STARTTLS) y 465 (SSL implícitu).

### Probar y unviar

```bash
python3 sos_email.py --config sos_config.json --dry-run   # nun unvia, solo amuesa
python3 sos_email.py --config sos_config.json --send --confirm SOS \
    --location "40.4168,-3.7038" --note "Necesito ayuda"
```

- L'unviu real esixe `--send --confirm SOS`.
- `--force` salta l'espera (solo emerxencia real).
- Si una cuenta falla, prueba la siguiente de la llista.
- Rexistru en `sos_log.txt` (escluíu del repositoriu por `.gitignore`).

### Opciones

| Opción | Efeutu |
|---|---|
| `--dry-run` | (Por defeutu) Amuesa el mensaxe, nun unvia. |
| `--send --confirm SOS` | Unvia de verdá. |
| `--thunderbird` | Añade cuentes SMTP afayaes de Thunderbird. |
| `--list-accounts` | Llista cuentes y si la so contrasenya ta definida. |
| `--list-plugins` | Llista los `paginas_amarillas_*.py` detecataos. |
| `--location X` / `--note T` | Allugamientu declaráu y nota del avisu. |
| `--config RUTA` | Configuración alternativa (por defeutu `sos_config.json`). |

## 3. Plugins `paginas_amarillas_*`

```bash
python3 sos_email.py --list-plugins
```

Cárguense automáticamente tolos `paginas_amarillas_*.py` d'esta carpeta
(o de `./scripts/`). Si ufren `get_sos_context()` (o
`obtener_contexto_sos()`), el diccionariu devueltu xúnese como contestu
al SOS. Un plugin que falle queda rexistráu pero nun torga l'unviu. Por
diseñu los plugins **nun** puen escoyer destinaos (cualquier clave
`recipients` ignórase): asina un script de Páxines Marielles nun puede
convertir el SOS nun unviu masivu. Mira
[`paginas_amarillas_ejemplo_contexto.py`](../paginas_amarillas_ejemplo_contexto.py).

## 4. Espeyu automáticu bidireccional GitHub ↔ GitLab

Dambos repositorios caltiénense sincronizaos automáticamente:

- GitHub: <https://github.com/BENDER35/panic-paginas>
- GitLab: <https://gitlab.com/BENDER_5000/panic-paginas>

Sentíu GitHub → GitLab: el workflow de GitHub
(`.github/workflows/mirror-to-gitlab.yml`) executa
[`scripts/mirror-push.sh`](../scripts/mirror-push.sh):

1. Compara les referencies (`ls-remote`) d'orixe y destín. Si son
   iguales, termina ensin facer nada — esto evita bucles ente espeyos.
2. Si'l destín tien commits que nun tán nel orixe (diverxencia) o una
   caña/etiqueta que l'orixe nun tien, **falla con error** en cuenta de
   sobrescribir: la diverxencia resuélvese a mano.
3. Si'l destín ye un ancestru del orixe, fai `push --mirror`.

Sentíu GitLab → GitHub: *push mirror* nativu de GitLab (Settings →
Repository → Mirroring, espeyu remotu d'emburrón), executáu nos
servidores de GitLab. Escuyóse esti mecanismu porque un job automáticu
de CI en GitLab.com falló con `ci_quota_exceeded` (cuota de CI
escosada; el job nin siquier arrancaba), mentanto que l'espeyu nativu
nun consume minutos de CI. El job de `.gitlab-ci.yml` queda solo como
respaldu manual.

Credenciales (nunca nel códigu): el secretu `GITLAB_MIRROR_TOKEN` en
GitHub, la URL del espeyu de GitLab con un token de GitHub embebíu y la
variable mazcarada `GITHUB_MIRROR_TOKEN` (respaldu) en GitLab. Si un
token caduca o se revoca, hai que renovalu y guardalu otra vegada; el
workflow de GitHub fallará visiblemente hasta facelo. Pa forzar una
sincronización manual: *Actions/workflow_dispatch* en GitHub o
`POST /projects/:id/remote_mirrors/:id/sync` na API de GitLab.

## 5. Versiones en ZIP

Cada versión etiquetada (`vX.Y.Z`) publica `panic-paginas-vX.Y.Z.zip`
como axuntu nes páxines *Releases* de GitHub y de GitLab. El ZIP fórmase
con `git archive` dende la etiqueta y contién códigu y documentación,
ensin secretos nin ficheros llocales. Pa xeneralu:
`scripts/build-release-zip.sh vX.Y.Z`.

## 6. Seguridá

- `--dry-run` por defeutu; unviu real solo con `--confirm SOS`.
- Contrasenyes solo por variables d'entornu; `sos_config.json`, rexistros
  y estáu tán en `.gitignore`.
- Destinaos únicamente de `emergency_contacts`.
- Espera anti-bucles y rexistru d'unvios.
