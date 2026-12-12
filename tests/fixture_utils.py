"""Synthetic legacy fixture, generated locally; no supplied database is uploaded."""
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
import app
import extensions as ex


def legacy_database(path):
    path=Path(path)
    with closing(sqlite3.connect(path)) as c, c:
        c.executescript((app.BASE/'schema.sql').read_text('utf-8'))
        ex.migrate(c)
        c.execute('CREATE TABLE admin_audit(id INTEGER PRIMARY KEY, actor INTEGER, action TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)')
        salt=secrets.token_hex(16)
        c.execute('INSERT INTO users VALUES(1,?,?,?,?)',('fixture-admin',salt,app.password('FixturePassword123!',salt),'admin'))
        c.execute("INSERT INTO items VALUES(1,'FIXTURE-001','Syntetický materiál','ks')")
        c.execute("INSERT INTO locations VALUES(1,'Sklad A','R','P')")
        c.execute("INSERT INTO locations VALUES(2,'Sklad B','R','P')")
        ex.line(c,ex.doc(c,'P','2025-01-01',1),1,1,10000,100000)
        ex.line(c,ex.doc(c,'V','2025-01-02',1),1,1,3000)
        out=ex.line(c,ex.doc(c,'V','2025-01-03',1),1,1,2000)
        inc=ex.line(c,ex.doc(c,'P','2025-01-03',1),1,2,2000)
        c.execute('INSERT INTO transfers VALUES(?,?)',(out,inc))
    return path
