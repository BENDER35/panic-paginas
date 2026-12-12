#!/usr/bin/env python3
"""
SOS por correo electrónico — desde cuentas propias (Outlook/Thunderbird).

Uso seguro:
  - Solo envía a contactos de emergencia definidos explícitamente en la config.
  - Requiere autenticación SMTP real (los correos temporales/desechables
    suelen ser solo de recepción, sin SMTP, y un envío anónimo/suplantado
    sería rechazado por SPF/DKIM o parecería una falsa alarma).
  - Envío real exige --send --confirm SOS y respeta un cooldown.
  - Por defecto es --dry-run: no envía nada.

Plugins `paginas_amarillas_*.py`:
  Se descubren en este directorio (y ./scripts/). Si exponen
  get_sos_context() u obtener_contexto_sos(), su resultado se añade como
  CONTEXTO al mensaje. Deliberadamente NO pueden fijar destinatarios:
  los destinatarios salen solo de emergency_contacts en la config.
"""
from __future__ import annotations

import argparse
import glob
import importlib.util
import json
import os
import re
import smtplib
import socket
import sys
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "sos_config.json"
STATE_FILE = BASE_DIR / ".sos_last_sent"
LOG_FILE = BASE_DIR / "sos_log.txt"


# ---------------------------------------------------------------- cuentas
def _sanitize_env(username: str) -> str:
    slug = re.sub(r"[^A-Z0-9]+", "_", username.upper()).strip("_")
    return f"SMTP_PASS_{slug}"


def discover_thunderbird() -> list[dict]:
    """Lee host/puerto/usuario de los perfiles locales de Thunderbird.

    Parsea prefs.js (mail.smtpserver.* / mail.identity.*). NO descifra
    contraseñas (están cifradas en logins.json/key4.db): la contraseña se
    toma de la variable de entorno indicada en password_env.
    """
    roots = [
        Path.home() / ".thunderbird",
        Path.home() / ".mozilla-thunderbird",
        Path.home() / "snap" / "thunderbird" / "common" / ".thunderbird",
    ]
    accounts: list[dict] = []
    pref_re = re.compile(r'user_pref\("([^"]+)",\s*("(?:[^"\\]|\\.)*"|[^)]+)\);')

    for root in roots:
        if not root.is_dir():
            continue
        for prefs in root.glob("*/prefs.js"):
            values: dict[str, object] = {}
            for key, raw in pref_re.findall(prefs.read_text(errors="ignore")):
                raw = raw.strip()
                if raw.startswith('"'):
                    values[key] = json.loads(raw)
                elif raw in ("true", "false"):
                    values[key] = raw == "true"
                else:
                    try:
                        values[key] = int(raw)
                    except ValueError:
                        values[key] = raw

            servers = sorted({k.split(".")[2] for k in values
                              if k.startswith("mail.smtpserver.") and k.count(".") >= 3})
            identities = {}
            for key, val in values.items():
                m = re.match(r"mail\.identity\.(id\d+)\.(smtpServer|useremail|fullName)$", key)
                if m:
                    identities.setdefault(m.group(1), {})[m.group(2)] = val

            for srv in servers:
                pre = f"mail.smtpserver.{srv}"
                user = values.get(f"{pre}.username")
                host = values.get(f"{pre}.hostname")
                if not host or not user:
                    continue
                ident = next((i for i in identities.values()
                              if i.get("smtpServer") == srv), {})
                accounts.append({
                    "name": f"thunderbird:{ident.get('useremail', user)}",
                    "host": host,
                    "port": int(values.get(f"{pre}.port", 587)),
                    "username": user,
                    "from": ident.get("useremail", user),
                    "password_env": _sanitize_env(str(user)),
                    "use_tls": True,
                })
    return accounts


def load_accounts(cfg: dict, use_thunderbird: bool) -> list[dict]:
    accounts = list(cfg.get("accounts", []))
    if use_thunderbird:
        seen = {(a.get("host"), a.get("username")) for a in accounts}
        for acc in discover_thunderbird():
            if (acc["host"], acc["username"]) not in seen:
                accounts.append(acc)
    return accounts


# ---------------------------------------------------------------- plugins
def discover_plugins() -> list[Path]:
    found = set(glob.glob(str(BASE_DIR / "paginas_amarillas_*.py")))
    found.update(glob.glob(str(BASE_DIR / "scripts" / "paginas_amarillas_*.py")))
    # No cargarse a sí mismo si alguna vez se renombra el módulo principal.
    return sorted(Path(p) for p in found if Path(p).name != "sos_email.py")


def plugin_context() -> dict:
    ctx: dict = {}
    for path in discover_plugins():
        try:
            spec = importlib.util.spec_from_file_location(path.stem, path)
            if not spec or not spec.loader:
                continue
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            fn = getattr(mod, "get_sos_context", None) or getattr(mod, "obtener_contexto_sos", None)
            if callable(fn):
                result = fn() or {}
                if isinstance(result, dict):
                    if "recipients" in result or "destinatarios" in result:
                        print(f"[plugin] {path.name}: se ignora 'recipients' "
                              "(solo valen emergency_contacts de la config)", file=sys.stderr)
                        result = {k: v for k, v in result.items()
                                  if k not in ("recipients", "destinatarios")}
                    ctx[path.stem] = {str(k): str(v)[:500] for k, v in result.items()}
        except Exception as exc:  # un plugin roto nunca debe bloquear el SOS
            print(f"[plugin] ERROR cargando {path.name}: {exc}", file=sys.stderr)
    return ctx


# ---------------------------------------------------------------- envío
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def build_message(cfg, account, recipients, location, note, ctx) -> EmailMessage:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ctx_txt = "\n".join(f"- {plugin}: {k}={v}"
                        for plugin, vals in ctx.items() for k, v in vals.items()) or "(sin plugins)"
    body = f"""SOS — NECESITO AYUDA

Una persona ha activado este aviso de pánico.
Hora (UTC): {now}
Equipo: {socket.gethostname()}
Usuario: {os.environ.get('USER', '?')}
Ubicación declarada: {location or '(no proporcionada)'}
Nota: {note or '(sin nota)'}

Contexto aportado por plugins paginas_amarillas_*:
{ctx_txt}

Este correo lo envía un script local con una cuenta autenticada del
propio usuario. Los destinatarios son contactos de emergencia
preconfigurados. En una emergencia real, llama también al 112/911.
"""
    msg = EmailMessage()
    msg["Subject"] = f"{cfg.get('subject_prefix', '[SOS]')} Necesito ayuda — {socket.gethostname()}"
    msg["From"] = account.get("from") or account["username"]
    msg["To"] = ", ".join(recipients)
    msg.set_content(body)
    return msg


def send_one(account, msg, recipients) -> None:
    password = os.environ.get(account.get("password_env", ""))
    if account.get("password_env") and not password:
        raise RuntimeError(f"falta la variable de entorno {account['password_env']}")
    timeout = int(account.get("timeout", 20))
    port = int(account.get("port", 587))
    # 465 = SSL implícito (SMTP_SSL); 587 = STARTTLS. No mezclarlos.
    smtp_cls = smtplib.SMTP_SSL if port == 465 else smtplib.SMTP
    with smtp_cls(account["host"], port, timeout=timeout) as smtp:
        if port != 465 and account.get("use_tls", True):
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
        if password:
            smtp.login(account["username"], password)
        smtp.send_message(msg, to_addrs=recipients)


def check_cooldown(cfg: dict, force: bool) -> None:
    cooldown = int(cfg.get("cooldown_seconds", 60))
    if force or not STATE_FILE.exists() or cooldown <= 0:
        return
    elapsed = time.time() - STATE_FILE.stat().st_mtime
    if elapsed < cooldown:
        raise SystemExit(f"Cooldown: último SOS hace {elapsed:.0f}s "
                         f"(mín. {cooldown}s). Usa --force solo en emergencia real.")


def log(line: str) -> None:
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(f"{datetime.now(timezone.utc).isoformat()} {line}\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="SOS por correo desde cuentas propias Outlook/Thunderbird")
    ap.add_argument("--config", default=str(CONFIG_PATH))
    ap.add_argument("--dry-run", action="store_true", help="(defecto) no envía, solo muestra")
    ap.add_argument("--send", action="store_true", help="envía de verdad")
    ap.add_argument("--confirm", default="", help="debes pasar --confirm SOS para enviar")
    ap.add_argument("--force", action="store_true", help="ignora el cooldown")
    ap.add_argument("--thunderbird", action="store_true", help="descubre cuentas SMTP de Thunderbird")
    ap.add_argument("--list-plugins", action="store_true")
    ap.add_argument("--list-accounts", action="store_true")
    ap.add_argument("--location", default=os.environ.get("SOS_LOCATION", ""))
    ap.add_argument("--note", default="")
    args = ap.parse_args(argv)

    cfg = {}
    if Path(args.config).exists():
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    accounts = load_accounts(cfg, use_thunderbird=args.thunderbird or args.list_accounts)

    if args.list_accounts:
        for a in accounts:
            print(f"{a.get('name','?')}: {a['username']}@{a['host']}:{a.get('port',587)} "
                  f"password_env={a.get('password_env')} "
                  f"({'definida' if os.environ.get(a.get('password_env','')) else 'SIN DEFINIR'})")
        return 0

    if args.list_plugins:
        plugins = discover_plugins()
        print("\n".join(str(p) for p in plugins) or "(ningún paginas_amarillas_*.py encontrado)")
        return 0

    recipients = [r.strip() for r in cfg.get("emergency_contacts", []) if EMAIL_RE.match(r.strip())]
    if not recipients:
        print("ERROR: emergency_contacts vacío/ausente en sos_config.json. "
              "Copia config.example.json -> sos_config.json y define tus contactos.", file=sys.stderr)
        return 2
    if not accounts:
        print("ERROR: no hay cuentas SMTP. Define 'accounts' en la config o usa --thunderbird, "
              "con la contraseña en la variable password_env.", file=sys.stderr)
        return 2

    ctx = plugin_context()
    account = accounts[0]  # la primera; si falla, se prueba la siguiente
    msg = build_message(cfg, account, recipients, args.location, args.note, ctx)

    if not args.send or args.dry_run:
        print(f"[DRY-RUN] De: {msg['From']}  Para: {msg['To']}\nAsunto: {msg['Subject']}\n")
        print(msg.get_content())
        print("Nada enviado. Para enviar: --send --confirm SOS")
        return 0

    if args.confirm != "SOS":
        print("ERROR: envío real requiere --confirm SOS", file=sys.stderr)
        return 2

    check_cooldown(cfg, args.force)
    errors = []
    for acc in accounts:
        try:
            m = build_message(cfg, acc, recipients, args.location, args.note, ctx)
            send_one(acc, m, recipients)
            STATE_FILE.touch()
            log(f"OK cuenta={acc.get('name')} para={recipients}")
            print(f"SOS enviado desde {acc.get('name')} ({acc['username']}) a {recipients}")
            return 0
        except Exception as exc:
            errors.append(f"{acc.get('name')}: {exc}")
            log(f"ERROR cuenta={acc.get('name')}: {exc}")
    print("ERROR: todas las cuentas fallaron:\n" + "\n".join(errors), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
