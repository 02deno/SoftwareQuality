"""Open the hosted researcher panel using the private key on this computer."""
import sqlite3
import webbrowser
from pathlib import Path

URL = "https://blg625-patch-study-26.lastcastle2048.chatgpt.site"


def key():
    path = Path(__file__).resolve().parents[1]/"results/raw/site-access.sqlite"
    with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as db:
        return db.execute("SELECT secret FROM access WHERE id=1").fetchone()[0]


if __name__ == "__main__":
    if not webbrowser.open(URL+"/#"+key()):
        raise SystemExit("Tarayıcı açılamadı.")
