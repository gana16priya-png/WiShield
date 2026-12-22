"""Interactive local launcher. Never print or persist the bootstrap password."""
from getpass import getpass
from pathlib import Path
import os
import uvicorn

from .runtime import ROOT
from .app import create

if __name__ == "__main__":
    path=Path(os.environ.setdefault("WISHIELD_DATA",str(Path(os.environ["LOCALAPPDATA"])/"WiShield"/"Dashboard")))
    if not (ROOT/"frontend/dist/index.html").is_file():
        raise SystemExit("Build the dashboard with npm.cmd --prefix frontend run build")
    first=True
    if (path/"demo.sqlite").is_file():
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect((path/"demo.sqlite").resolve().as_uri()+"?mode=ro",uri=True)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='users'").fetchone():
                first=not db.execute("SELECT 1 FROM users WHERE id='admin'").fetchone()
    if first and not os.getenv("WISHIELD_ADMIN_PASSWORD"):
        secret=getpass("Choose a local admin password (12-128 characters): ")
        if not 12<=len(secret)<=128 or secret!=getpass("Confirm password: "):
            raise SystemExit("Invalid password or mismatch")
        os.environ["WISHIELD_ADMIN_PASSWORD"]=secret
        del secret
    app=create()
    os.environ.pop("WISHIELD_ADMIN_PASSWORD",None)
    uvicorn.run(app,host="127.0.0.1",port=8000,access_log=False)
