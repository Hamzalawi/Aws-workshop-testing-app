"""Admin page: password-protected view of the messages saved by the public site.

Run locally:  python admin_app.py
"""
import os
import secrets
from html import escape
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

# Configuration comes from environment variables (never write secrets in code).
ADMIN_PORT = int(os.environ.get("ADMIN_PORT", "8080"))
MESSAGES_FILE = Path(os.environ.get("MESSAGES_FILE", "./messages.txt"))
ADMIN_FILE = Path(__file__).parent / "admin.html"
ADMIN_USER = os.environ.get("ADMIN_USER")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

# Refuse to start without a login: an admin page with no password would be a security hole.
if not ADMIN_USER or not ADMIN_PASSWORD:
    raise SystemExit("ADMIN_USER and ADMIN_PASSWORD must be set (see .env.example).")

# Turn off the automatic API docs pages (/docs, /redoc, /openapi.json).
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
security = HTTPBasic()


def require_login(credentials: HTTPBasicCredentials = Depends(security)) -> None:
    """HTTP Basic Auth: the browser shows a login prompt and sends the credentials."""
    # compare_digest takes the same time whether or not the text matches,
    # so an attacker cannot guess the password from response times.
    user_ok = secrets.compare_digest(credentials.username.encode("utf-8"), ADMIN_USER.encode("utf-8"))
    password_ok = secrets.compare_digest(credentials.password.encode("utf-8"), ADMIN_PASSWORD.encode("utf-8"))
    if not (user_ok and password_ok):
        raise HTTPException(
            status_code=401,
            detail="Wrong username or password",
            headers={"WWW-Authenticate": "Basic"},
        )


def read_messages() -> list[list[str]]:
    """Return the messages, newest first, as [timestamp, name, email, message]."""
    if not MESSAGES_FILE.exists():
        return []
    lines = MESSAGES_FILE.read_text(encoding="utf-8").splitlines()
    messages = []
    for line in reversed(lines):
        if not line.strip():
            continue
        parts = line.split(" | ", 3)
        parts += [""] * (4 - len(parts))  # a damaged line still shows up instead of crashing
        messages.append(parts)
    return messages


@app.get("/health")
def health():
    # No login here, so you can test the app with: curl localhost:8080/health
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse, dependencies=[Depends(require_login)])
def home():
    messages = read_messages()

    # One table row per message. Every value is escaped, so visitors cannot inject HTML.
    rows = "".join(
        "<tr>" + "".join(f"<td>{escape(value)}</td>" for value in message) + "</tr>"
        for message in messages
    )
    if not rows:
        rows = '<tr><td colspan="4">No messages yet.</td></tr>'

    # The page layout lives in admin.html; fill in the {{PLACEHOLDERS}}.
    # {{ROWS}} is replaced last, so text inside a message can never be treated as a placeholder.
    page = ADMIN_FILE.read_text(encoding="utf-8")
    page = page.replace("{{PORT}}", str(ADMIN_PORT))
    page = page.replace("{{COUNT}}", str(len(messages)))
    page = page.replace("{{ROWS}}", rows)
    return page


if __name__ == "__main__":
    # 0.0.0.0 = listen on all network interfaces, not only on localhost.
    # The cloud firewall (not this program) decides who can reach this port.
    uvicorn.run(app, host="0.0.0.0", port=ADMIN_PORT)