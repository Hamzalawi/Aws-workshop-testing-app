"""Public site: serves index.html and saves contact form messages to a text file.

Run locally:  python public_app.py
"""
import os
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Form
from fastapi.responses import FileResponse, HTMLResponse

# Configuration comes from environment variables, so the same code runs
# on a laptop (port 8000) and on the VM (port 80) without changes.
PUBLIC_PORT = int(os.environ.get("PUBLIC_PORT", "8000"))
MESSAGES_FILE = Path(os.environ.get("MESSAGES_FILE", "./messages.txt"))
INDEX_FILE = Path(__file__).parent / "index.html"

# Turn off the automatic API docs pages (/docs, /redoc, /openapi.json).
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def result_page(title: str, text: str, status_code: int = 200) -> HTMLResponse:
    """Small HTML page shown after the form is submitted."""
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <style>
    body {{ font-family: sans-serif; max-width: 600px; margin: 3rem auto; padding: 0 1rem; }}
  </style>
</head>
<body>
  <h1>{escape(title)}</h1>
  <p>{escape(text)}</p>
  <p><a href="/">Back to the home page</a></p>
</body>
</html>"""
    return HTMLResponse(html, status_code=status_code)


def one_line(value: str) -> str:
    """Trim the text and replace line breaks with spaces, so each message stays on one line."""
    return " ".join(value.split())


@app.get("/")
def home():
    return FileResponse(INDEX_FILE)


@app.post("/contact")
def contact(name: str = Form(""), email: str = Form(""), message: str = Form("")):
    name, email, message = one_line(name), one_line(email), one_line(message)

    # Validation: all fields required, length limits, email must contain "@".
    if not name or not email or not message:
        return result_page("Something is missing", "Please fill in your name, email and message.", 400)
    if len(name) > 100 or len(email) > 100:
        return result_page("Too long", "Name and email must be 100 characters or fewer.", 400)
    if len(message) > 1000:
        return result_page("Too long", "The message must be 1000 characters or fewer.", 400)
    if "@" not in email:
        return result_page("Invalid email", "Please enter an email address that contains an @.", 400)

    # Storage: one line per message -> timestamp | name | email | message
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    MESSAGES_FILE.parent.mkdir(parents=True, exist_ok=True)
    with MESSAGES_FILE.open("a", encoding="utf-8") as f:
        f.write(f"{timestamp} | {name} | {email} | {message}\n")

    return result_page("Thanks, we'll reply soon!", "Your message has been received.")


if __name__ == "__main__":
    # 0.0.0.0 = listen on all network interfaces, not only on localhost.
    # Without this, the site would not be reachable from outside the VM.
    uvicorn.run(app, host="0.0.0.0", port=PUBLIC_PORT)
