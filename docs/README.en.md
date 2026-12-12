# SOS by email (Outlook / Thunderbird) — Documentation (EN)

[Index](../README.md) · [Español](README.es.md) · **English** · [Bable](README.ast.md)

Local script that sends an SOS alert to **emergency contacts you
preconfigure**, using your own authenticated Outlook/Thunderbird SMTP
accounts, with optional `paginas_amarillas_*` context plugins. In a real
emergency also call **112/911**: email is not an emergency service.

## 1. Why not throwaway/temp addresses?

Temporary/disposable email services are almost always receive-only: they
offer no SMTP for sending. An anonymous or spoofed SOS would be rejected
by SPF/DKIM/DMARC or treated as a false alarm/spam. Hence real accounts
of yours, with SMTP login, and only recipients from your emergency list.

## 2. Setup

Requirements: Python ≥ 3.9 (standard library only) and Git.

```bash
git clone https://github.com/BENDER35/panic-paginas.git
# or the GitLab mirror:
# git clone https://gitlab.com/BENDER_5000/panic-paginas.git
cd panic-paginas
cp config.example.json sos_config.json
```

Edit `sos_config.json`:

- `emergency_contacts`: explicit list of emergency addresses.
- `accounts`: your SMTP accounts. Personal Outlook:
  `smtp-mail.outlook.com`, port 587, STARTTLS. If your account requires
  OAuth2 and rejects SMTP passwords, use an app password if available or
  an account already authorised in Thunderbird.
- `cooldown_seconds`: minimum gap between sends (60 s by default).

The password **never** goes in the JSON; it goes in the environment
variable named by `password_env`:

```bash
export OUTLOOK_PASSWORD='your-app-password'
```

### Discovering Thunderbird accounts

```bash
python3 sos_email.py --list-accounts --thunderbird
```

Reads host, port and username from `~/.thunderbird/*/prefs.js` (and snap
paths). It does **not** decrypt passwords (encrypted in
`logins.json`/`key4.db`): put each password in its
`SMTP_PASS_<USER>` variable. Supports 587 (STARTTLS) and 465 (implicit
SSL).

### Test and send

```bash
python3 sos_email.py --config sos_config.json --dry-run   # sends nothing, shows preview
python3 sos_email.py --config sos_config.json --send --confirm SOS \
    --location "40.4168,-3.7038" --note "I need help"
```

- Real sending requires `--send --confirm SOS`.
- `--force` bypasses the cooldown (real emergencies only).
- If one account fails, the next one is tried.
- Log in `sos_log.txt` (excluded from the repository via `.gitignore`).

### Options

| Option | Effect |
|---|---|
| `--dry-run` | (Default) Print the message, send nothing. |
| `--send --confirm SOS` | Actually send. |
| `--thunderbird` | Add SMTP accounts discovered from Thunderbird. |
| `--list-accounts` | List accounts and whether their password is set. |
| `--list-plugins` | List detected `paginas_amarillas_*.py` files. |
| `--location X` / `--note T` | Declared location and alert note. |
| `--config PATH` | Alternate config (default `sos_config.json`). |

## 3. `paginas_amarillas_*` plugins

```bash
python3 sos_email.py --list-plugins
```

Every `paginas_amarillas_*.py` in this folder (or `./scripts/`) is loaded
automatically. If it exposes `get_sos_context()` (or
`obtener_contexto_sos()`), the returned dict is attached to the SOS as
context. A broken plugin is logged but never blocks sending. By design
plugins **cannot** choose recipients (any `recipients` key is ignored),
so a Yellow Pages script cannot turn the SOS into a mass mailing. See
[`paginas_amarillas_ejemplo_contexto.py`](../paginas_amarillas_ejemplo_contexto.py).

## 4. Automatic bidirectional GitHub ↔ GitLab mirror

Both repositories stay in sync automatically:

- GitHub: <https://github.com/BENDER35/panic-paginas>
- GitLab: <https://gitlab.com/BENDER_5000/panic-paginas>

GitHub → GitLab direction: the GitHub workflow
(`.github/workflows/mirror-to-gitlab.yml`) runs
[`scripts/mirror-push.sh`](../scripts/mirror-push.sh):

1. It compares source and destination refs (`ls-remote`). If equal, it
   exits doing nothing — this prevents mirror loops.
2. If the destination has commits not in the source (divergence) or a
   branch/tag the source lacks, it **fails loudly** instead of
   overwriting: resolve divergence by hand.
3. If the destination is an ancestor of the source, it runs
   `push --mirror`.

GitLab → GitHub direction: GitLab's native *push mirror* (Settings →
Repository → Mirroring, push remote mirror), run on GitLab's servers.
This mechanism was chosen because an automatic CI job on GitLab.com
failed with `ci_quota_exceeded` (CI quota exhausted; the job never even
started), while the native mirror consumes no CI minutes. The job in
`.gitlab-ci.yml` is kept as a manual fallback only.

Credentials (never in code): the `GITLAB_MIRROR_TOKEN` secret on GitHub,
the GitLab mirror URL with an embedded GitHub token, and the masked
`GITHUB_MIRROR_TOKEN` variable (fallback) on GitLab. If a token expires
or is revoked, renew it and store it again; the GitHub workflow will
fail visibly until then. To force a manual sync, use
*workflow_dispatch* on GitHub or
`POST /projects/:id/remote_mirrors/:id/sync` via the GitLab API.

## 5. ZIP releases

Every tagged version (`vX.Y.Z`) publishes `panic-paginas-vX.Y.Z.zip` as
an asset on the *Releases* pages of both GitHub and GitLab. The ZIP is
built with `git archive` from the tag and contains code and
documentation — no secrets or local files. Build it with
`scripts/build-release-zip.sh vX.Y.Z`.

## 6. Security

- `--dry-run` by default; real sending only with `--confirm SOS`.
- Passwords only via environment variables; `sos_config.json`, logs and
  state are in `.gitignore`.
- Recipients only from `emergency_contacts`.
- Anti-loop cooldown and send logging.
