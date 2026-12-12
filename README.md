# panic-paginas — SOS por correo / SOS by email / Avisu SOS por corréu

| | |
|---|---|
| 🇪🇸 Español | [Documentación en español](docs/README.es.md) |
| 🇬🇧 English | [Documentation in English](docs/README.en.md) |
| 🟦 Bable / Asturianu | [Documentación en bable](docs/README.ast.md) |

**ES:** Script local que envía un aviso SOS a contactos de emergencia
preconfigurados usando tus propias cuentas SMTP de Outlook/Thunderbird,
con plugins opcionales de contexto `paginas_amarillas_*`.

**EN:** Local script that sends an SOS alert to preconfigured emergency
contacts using your own Outlook/Thunderbird SMTP accounts, with optional
`paginas_amarillas_*` context plugins.

**AST:** Script llocal que unvia un avisu SOS a contactos d'emerxencia
preconfiguraos usando les tos propies cuentes SMTP d'Outlook/Thunderbird,
con plugins opcionales de contestu `paginas_amarillas_*`.

## Repos / mirrors / Repositories / Repositorios

- GitHub: <https://github.com/BENDER35/panic-paginas>
- GitLab: <https://gitlab.com/BENDER_5000/panic-paginas>
- Mirror automático bidireccional GitHub ↔ GitLab (push de un lado
  sincroniza el otro; ver la documentación de cada idioma).
- Automatic bidirectional GitHub ↔ GitLab mirror (a push on either side
  syncs the other; see each language's documentation).
- Espeyu automáticu bidireccional GitHub ↔ GitLab (un emburrón nun llau
  sincroniza l'otru; mira la documentación de cada llingua).

## Quick start / Inicio rápido / Entamu rápidu

```bash
cp config.example.json sos_config.json   # edita tus contactos / edit your contacts
export OUTLOOK_PASSWORD='...'            # contraseña de aplicación / app password
python3 sos_email.py --config sos_config.json --dry-run   # no envía nada
python3 sos_email.py --config sos_config.json --send --confirm SOS \
  --location "40.4168,-3.7038" --note "Necesito ayuda"
```

La descarga en ZIP de cada release está en las páginas de *Releases* de
ambos repositorios (`panic-paginas-vX.Y.Z.zip`).

The ZIP asset of each release is on the *Releases* pages of both
repositories (`panic-paginas-vX.Y.Z.zip`).

L'archivu ZIP de cada versión ta nes páxines *Releases* de dambos
repositorios (`panic-paginas-vX.Y.Z.zip`).

Licencia / License / Llicencia: MIT — ver [`LICENSE`](LICENSE).

<!-- PLATAFORMAS:INICIO -->
## Plataformas: Windows · Android (APK) · Termux y espejo GitHub <-> GitLab

| Plataforma | Versión en este repo | Uso |
|---|---|---|
| Linux | Programa principal del repo (`paginas_amarillas_ejemplo_contexto.py`) | Ejecuta el programa como indica el README principal |
| Windows | `windows/panic-paginas.cmd` / `windows/panic-paginas.ps1` | `powershell -ExecutionPolicy Bypass -File windows\panic-paginas.ps1 --list` · `windows\panic-paginas.cmd` |
| Android (APK) | `android/panic-paginas.apk` (WebView + puente a Termux) | Instala el APK y pulsa «Ejecutar en Termux» (requiere Termux de F-Droid) |
| Termux | `termux/panic-paginas.sh` | `bash termux/panic-paginas.sh --install` · `bash termux/panic-paginas.sh --list` · `bash termux/panic-paginas.sh --run 1` |

- **Espejo bidireccional automático:** GitHub: https://github.com/BENDER35/panic-paginas · GitLab: https://gitlab.com/BENDER_5000/panic-paginas
- GitLab → GitHub: *push mirror* nativo de GitLab (Settings → Repository → Mirroring) + respaldo `mirror-pull-gitlab.yml`.
- GitHub → GitLab: workflow `mirror-to-gitlab.yml` + `scripts/mirror.sh --to gitlab` (sin `--force`; si diverge, avisa).
- Verificar sin escribir: `bash scripts/mirror.sh --to gitlab --verify` y `bash scripts/mirror.sh --to github --verify`.
- Detalle completo y comandos de compilación: [`PLATAFORMAS.md`](PLATAFORMAS.md).
<!-- PLATAFORMAS:FIN -->
