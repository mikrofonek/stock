"""Additive, versioned schema migrations. Base ledger tables remain unchanged."""
import sqlite3
from pathlib import Path
import backups

VERSION = 5
DDL = '''
CREATE TABLE IF NOT EXISTS document_refs(doc INTEGER PRIMARY KEY REFERENCES docs(id),reference TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS profiles(item INTEGER PRIMARY KEY REFERENCES items(id),category TEXT NOT NULL DEFAULT '',subcategory TEXT NOT NULL DEFAULT '',maker TEXT NOT NULL DEFAULT '',machine TEXT NOT NULL DEFAULT '',alias TEXT NOT NULL DEFAULT '',barcode TEXT NOT NULL DEFAULT '',supplier INTEGER REFERENCES partners(id));
CREATE UNIQUE INDEX IF NOT EXISTS profile_barcode ON profiles(barcode) WHERE barcode<>'';
CREATE TABLE IF NOT EXISTS photos(item INTEGER PRIMARY KEY REFERENCES items(id),data BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS alternatives(item INTEGER REFERENCES items(id),other INTEGER REFERENCES items(id),PRIMARY KEY(item,other),CHECK(item<>other));
CREATE TABLE IF NOT EXISTS favourites(user INTEGER REFERENCES users(id),item INTEGER REFERENCES items(id),PRIMARY KEY(user,item));
CREATE TABLE IF NOT EXISTS card_log(id INTEGER PRIMARY KEY,item INTEGER NOT NULL REFERENCES items(id),actor INTEGER NOT NULL REFERENCES users(id),message TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS maximums(item INTEGER REFERENCES items(id), warehouse TEXT NOT NULL,quantity INTEGER NOT NULL CHECK(quantity>=0),PRIMARY KEY(item,warehouse));
CREATE TABLE IF NOT EXISTS purchase_orders(id INTEGER PRIMARY KEY,supplier INTEGER NOT NULL REFERENCES partners(id),actor INTEGER NOT NULL REFERENCES users(id),created TEXT DEFAULT CURRENT_TIMESTAMP,closed INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS purchase_lines(id INTEGER PRIMARY KEY,ordering INTEGER NOT NULL REFERENCES purchase_orders(id),item INTEGER NOT NULL REFERENCES items(id),warehouse TEXT NOT NULL,qty INTEGER NOT NULL CHECK(qty>0),UNIQUE(ordering,item,warehouse));
CREATE TABLE IF NOT EXISTS purchase_receipts(doc INTEGER PRIMARY KEY REFERENCES docs(id),part INTEGER NOT NULL REFERENCES purchase_lines(id));
CREATE TABLE IF NOT EXISTS draft_counts(warehouse TEXT NOT NULL,day TEXT NOT NULL,revision TEXT NOT NULL,actor INTEGER NOT NULL REFERENCES users(id),content TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(warehouse,day));

CREATE TABLE IF NOT EXISTS transfers(out_line INTEGER PRIMARY KEY REFERENCES lines(id), in_line INTEGER UNIQUE NOT NULL REFERENCES lines(id));
CREATE TABLE IF NOT EXISTS closures(year INTEGER PRIMARY KEY, created TEXT NOT NULL, user INTEGER NOT NULL REFERENCES users(id));
CREATE TABLE IF NOT EXISTS inventories(id INTEGER PRIMARY KEY, day TEXT, item INTEGER REFERENCES items(id), location INTEGER REFERENCES locations(id), counted INTEGER, previous INTEGER, doc INTEGER REFERENCES docs(id), user INTEGER REFERENCES users(id));
CREATE TABLE IF NOT EXISTS admin_audit(id INTEGER PRIMARY KEY, actor INTEGER, action TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS operations(id INTEGER PRIMARY KEY, num TEXT UNIQUE NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('T','I','S','U')), day TEXT NOT NULL, user INTEGER NOT NULL REFERENCES users(id), warehouse TEXT, year INTEGER, reason TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS operation_docs(operation INTEGER REFERENCES operations(id), doc INTEGER UNIQUE REFERENCES docs(id), PRIMARY KEY(operation,doc));
CREATE TABLE IF NOT EXISTS counts(operation INTEGER REFERENCES operations(id), item INTEGER REFERENCES items(id), location INTEGER REFERENCES locations(id), counted INTEGER NOT NULL CHECK(counted>=0), previous INTEGER NOT NULL CHECK(previous>=0), price INTEGER NOT NULL CHECK(price>=0), PRIMARY KEY(operation,item,location));
CREATE TABLE IF NOT EXISTS cancellations(operation INTEGER REFERENCES operations(id), source_doc INTEGER UNIQUE REFERENCES docs(id), PRIMARY KEY(operation,source_doc));
CREATE TABLE IF NOT EXISTS corrections(source_doc INTEGER UNIQUE NOT NULL REFERENCES docs(id), new_doc INTEGER UNIQUE NOT NULL REFERENCES docs(id), reason TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS returned_issues(in_line INTEGER PRIMARY KEY REFERENCES lines(id), source_line INTEGER UNIQUE NOT NULL REFERENCES lines(id));
CREATE TABLE IF NOT EXISTS returned_receipts(out_line INTEGER PRIMARY KEY REFERENCES lines(id), source_line INTEGER UNIQUE NOT NULL REFERENCES lines(id));
CREATE TABLE IF NOT EXISTS user_state(user INTEGER PRIMARY KEY REFERENCES users(id), active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)), must_change INTEGER NOT NULL DEFAULT 0 CHECK(must_change IN (0,1)));
CREATE TABLE IF NOT EXISTS item_state(item INTEGER PRIMARY KEY REFERENCES items(id), active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)));
CREATE TABLE IF NOT EXISTS minimums(item INTEGER REFERENCES items(id), warehouse TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity>=0), PRIMARY KEY(item,warehouse));
CREATE TABLE IF NOT EXISTS closing_stock(operation INTEGER REFERENCES operations(id), item INTEGER REFERENCES items(id), warehouse TEXT NOT NULL, quantity INTEGER NOT NULL, value INTEGER NOT NULL, PRIMARY KEY(operation,item,warehouse));
CREATE TABLE IF NOT EXISTS closing_layers(operation INTEGER REFERENCES operations(id), item INTEGER REFERENCES items(id), warehouse TEXT NOT NULL, origin_day TEXT NOT NULL, origin_doc INTEGER REFERENCES docs(id), origin_line INTEGER REFERENCES lines(id), quantity INTEGER NOT NULL, price INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS idx_lines_item ON lines(item,doc);
CREATE INDEX IF NOT EXISTS idx_lines_location ON lines(location,doc);
CREATE INDEX IF NOT EXISTS idx_inventories_doc ON inventories(doc);
CREATE INDEX IF NOT EXISTS idx_ops_day ON operations(day,id);
'''


def upgrade(path, snapshot=True):
    path = Path(path)
    c = sqlite3.connect(path)
    try:
        version = c.execute('PRAGMA user_version').fetchone()[0]
        if version > VERSION:
            raise ValueError('Databáze pochází z novější verze aplikace.')
        if version == VERSION:
            return
        if snapshot:
            backups.snapshot(path, path.parent / 'backups')
        try:
            c.executescript('BEGIN IMMEDIATE;\n'+DDL)
            # Preserve legacy P/V numbers while exposing each legacy transfer as T.
            groups=list(c.execute('SELECT DISTINCT d.id,d.day,d.user FROM transfers t JOIN lines l ON l.id=t.out_line JOIN docs d ON d.id=l.doc WHERE d.id NOT IN (SELECT doc FROM operation_docs) ORDER BY d.day,d.id'))
            for did,day,user in groups:
                prefix='T-'+day[:4]+'-'
                count=c.execute('SELECT COUNT(*) FROM operations WHERE num LIKE ?',(prefix+'%',)).fetchone()[0]+1
                op=c.execute("INSERT INTO operations(num,kind,day,user) VALUES(?,'T',?,?)",(prefix+f'{count:05}',day,user)).lastrowid
                ids={did}|{r[0] for r in c.execute('SELECT l2.doc FROM transfers t JOIN lines l ON l.id=t.out_line JOIN lines l2 ON l2.id=t.in_line WHERE l.doc=?',(did,))}
                c.executemany('INSERT INTO operation_docs VALUES(?,?)',[(op,d) for d in ids])
            c.execute(f'PRAGMA user_version={VERSION}')
            c.commit()
        except BaseException:
            c.rollback()
            raise
    finally:
        c.close()
