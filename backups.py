"""Bounded-memory, authenticated backups. Call restoration under the database lock.

SKLAD09: magic(8), scrypt salt(16), GCM nonce(12), plaintext length(8 BE),
ciphertext, GCM tag(16). The complete header is authenticated as AAD.
Only a fully authenticated and validated staged database can replace live data.
"""
import hashlib
import json
import os
import re
import secrets
import shutil
import sqlite3
import struct
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

CHUNK = 1024 * 1024
MAX_IMPORT = 5_000_000_000
MAGIC = b'SKLAD09\0'
HEADER = 44
OVERHEAD = HEADER + 16
DB_LOCK = threading.RLock()


def key(password, salt):
    if not 8 <= len(password) <= 1024:
        raise ValueError('Heslo zálohy musí mít 8 až 1024 znaků.')
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode('utf-8'))


def space(folder, needed):
    if shutil.disk_usage(folder).free < needed + 64 * 1024 * 1024:
        raise ValueError('Nedostatek volného místa pro bezpečnou zálohu a obnovu.')


def temporary(folder, prefix):
    fd, name = tempfile.mkstemp(dir=folder, prefix=prefix)
    os.chmod(name, 0o600)
    return os.fdopen(fd, 'w+b'), Path(name)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


def fsync_directory(folder):
    if os.name == 'posix':
        fd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def readonly(path):
    c = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA trusted_schema=OFF')
    c.execute('PRAGMA query_only=ON')
    return c


def validate_database(path, reference=None):
    from fifo import replay
    c = None
    try:
        c = readonly(path)
        if c.execute('PRAGMA integrity_check').fetchone()[0] != 'ok' or c.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('Porušená integrita databáze.')
        schema = {r['name']: r['sql'] for r in c.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        required = {'users', 'items', 'locations', 'partners', 'docs', 'lines'}
        if not required <= schema.keys():
            raise ValueError('Nekompatibilní databázová struktura.')
        # Reject executable schema objects from imported files.
        if c.execute("SELECT 1 FROM sqlite_master WHERE type IN ('trigger','view')").fetchone():
            raise ValueError('Záloha obsahuje nepovolené databázové objekty.')
        if reference:
            old = readonly(reference)
            try:
                expected = {r['name']: r['sql'] for r in old.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
                import schema_updates
                version=c.execute('PRAGMA user_version').fetchone()[0]
                expected_version=old.execute('PRAGMA user_version').fetchone()[0]
                if version>schema_updates.VERSION: raise ValueError('Záloha pochází z novější verze aplikace.')
                if version<expected_version and expected_version==schema_updates.VERSION and schema.keys()<=expected.keys() and all(expected[k]==v for k,v in schema.items()):
                    c.close(); c=None
                    schema_updates.upgrade(path,snapshot=False)
                    return validate_database(path,reference)
                if schema != expected:
                    raise ValueError('Nekompatibilní databázová struktura.')
            finally:
                old.close()
        admin_query="SELECT 1 FROM users u LEFT JOIN user_state s ON s.user=u.id WHERE u.role='admin' AND COALESCE(s.active,1)=1" if 'user_state' in schema else "SELECT 1 FROM users WHERE role='admin'"
        if not c.execute(admin_query).fetchone():
            raise ValueError('Záloha neobsahuje administrátora.')
        if c.execute("SELECT 1 FROM lines WHERE typeof(qty)<>'integer' OR typeof(price)<>'integer' LIMIT 1").fetchone():
            raise ValueError('Databáze obsahuje nepovolený číselný formát množství nebo ceny.')
        for user in c.execute('SELECT salt,hash FROM users'):
            if not isinstance(user['salt'],str) or not re.fullmatch('[0-9a-f]{32}',user['salt']) or not isinstance(user['hash'],str) or not re.fullmatch('[0-9a-f]{64}',user['hash']):
                raise ValueError('Databáze obsahuje neplatné přihlašovací údaje.')
        replay(c)
    except sqlite3.Error as e:
        raise ValueError('Neplatná nebo poškozená databáze.') from e
    finally:
        if c is not None:
            c.close()


def snapshot(db, folder):
    """SQLite online backup, validated and atomically published with SHA-256."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    space(folder, Path(db).stat().st_size)
    stream, tmp = temporary(folder, '.snapshot-')
    stream.close()
    source = dest = None
    try:
        source = readonly(db)
        dest = sqlite3.connect(tmp)
        source.backup(dest, pages=256)
        if dest.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Kontrola zálohy selhala.')
        dest.close()
        dest = None
        with tmp.open('r+b') as f:
            os.fsync(f.fileno())
        name = 'sklad-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.db'
        target = folder / name
        manifest = {'bytes': tmp.stat().st_size, 'sha256': digest(tmp), 'created': datetime.now().isoformat()}
        os.replace(tmp, target)
        meta_stream, meta = temporary(folder, '.manifest-')
        try:
            with meta_stream:
                meta_stream.write(json.dumps(manifest).encode('utf-8'))
                meta_stream.flush()
                os.fsync(meta_stream.fileno())
            os.replace(meta, target.with_suffix('.json'))
        finally:
            meta.unlink(missing_ok=True)
        fsync_directory(folder)
        return target
    finally:
        if source is not None:
            source.close()
        if dest is not None:
            dest.close()
        tmp.unlink(missing_ok=True)


def verify_snapshot(path):
    path = Path(path)
    try:
        m = json.loads(path.with_suffix('.json').read_text('utf-8'))
        if path.stat().st_size != m['bytes'] or digest(path) != m['sha256']:
            raise ValueError('Nesouhlasí kontrolní součet zálohy.')
    except (OSError, KeyError, json.JSONDecodeError) as e:
        raise ValueError('Chybí platný kontrolní součet zálohy.') from e
    c = readonly(path)
    try:
        if c.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Porušená záloha.')
    finally:
        c.close()
    return True


def retain(folder, days=30, now=None):
    cutoff = (time.time() if now is None else now) - days * 86400
    for path in Path(folder).glob('sklad-*.db'):
        if path.stat().st_mtime < cutoff:
            path.unlink()
            path.with_suffix('.json').unlink(missing_ok=True)


def encrypt_file(source, target, password, progress=None):
    source, target = Path(source), Path(target)
    size = source.stat().st_size
    if size + OVERHEAD > MAX_IMPORT:
        raise ValueError('Přenosná záloha přesahuje 5 GB.')
    space(target.parent, size + OVERHEAD)
    out, tmp = temporary(target.parent, '.encrypted-')
    try:
        with out:
            for chunk in encrypted_chunks(source,password,progress): out.write(chunk)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, target)
        fsync_directory(target.parent)
        return target
    finally:
        tmp.unlink(missing_ok=True)


def encrypted_chunks(source,password,progress=None,size=None):
    from contextlib import nullcontext
    stream=hasattr(source,'read')
    if not stream: source=Path(source); size=source.stat().st_size
    if size is None: raise ValueError('Chybí velikost zdrojového proudu.')
    if size+OVERHEAD>MAX_IMPORT: raise ValueError('Přenosná záloha přesahuje 5 GB.')
    salt,nonce=os.urandom(16),os.urandom(12)
    header=MAGIC+salt+nonce+struct.pack('>Q',size)
    ctx=Cipher(algorithms.AES(key(password,salt)),modes.GCM(nonce)).encryptor()
    ctx.authenticate_additional_data(header)
    yield header
    with nullcontext(source) if stream else source.open('rb') as src:
        n=0
        while chunk:=src.read(CHUNK):
            n+=len(chunk)
            yield ctx.update(chunk)
            if progress: progress(n,size)
    if n!=size: raise ValueError('Zdroj zálohy se změnil.')
    yield ctx.finalize()+ctx.tag


def exact(stream, size):
    parts = []
    while size:
        chunk = stream.read(min(size, CHUNK))
        if not chunk:
            raise ValueError('Záloha je neúplná.')
        parts.append(chunk)
        size -= len(chunk)
    return b''.join(parts)


def restore_stream(db, stream, length, password, progress=None):
    db = Path(db)
    if not OVERHEAD < length <= MAX_IMPORT:
        raise ValueError('Neplatná velikost zálohy; maximum je 5 GB.')
    header = exact(stream, HEADER)
    if header[:8] != MAGIC:
        raise ValueError('Neplatný formát přenosné zálohy.')
    size = struct.unpack('>Q', header[36:44])[0]
    if size + OVERHEAD != length:
        raise ValueError('Délka zálohy nesouhlasí s hlavičkou.')
    space(db.parent, size + (db.stat().st_size if db.exists() else 0))
    ctx = Cipher(algorithms.AES(key(password, header[8:24])), modes.GCM(header[24:36])).decryptor()
    ctx.authenticate_additional_data(header)
    out, tmp = temporary(db.parent, '.restore-')
    try:
        with out:
            n = 0
            while n < size:
                chunk = exact(stream, min(CHUNK, size - n))
                out.write(ctx.update(chunk))
                n += len(chunk)
                if progress:
                    progress(n, size)
            tag = exact(stream, 16)
            if stream.read(1):
                raise ValueError('Záloha obsahuje přebytečná data.')
            try:
                out.write(ctx.finalize_with_tag(tag))
            except InvalidTag as e:
                raise ValueError('Nesprávné heslo nebo poškozená záloha.') from e
            out.flush()
            os.fsync(out.fileno())
        install_staged(db, tmp)
    finally:
        tmp.unlink(missing_ok=True)


def install_staged(db, staged):
    """All database connections must be closed before entry (also on Windows)."""
    db, staged = Path(db), Path(staged)
    with DB_LOCK:
        validate_database(staged, reference=db if db.exists() else None)
        # A standalone imported database must never inherit live WAL sidecars.
        normalized=sqlite3.connect(staged)
        try:
            normalized.execute('PRAGMA trusted_schema=OFF')
            normalized.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            if normalized.execute('PRAGMA journal_mode=DELETE').fetchone()[0]!='delete':
                raise ValueError('Databázi nelze připravit pro bezpečné nahrazení.')
        finally: normalized.close()
        recovery = snapshot(db, db.parent / 'backups') if db.exists() else None
        # Keep the original file under an unguessable name for allocation-free rollback.
        rollback = db.parent / ('.rollback-' + secrets.token_hex(16))
        journal=db.parent/'.restore-journal.json'
        with journal.open('x',encoding='utf-8') as f:
            os.chmod(journal,0o600)
            json.dump({'rollback':rollback.name,'original':db.name,'had_original':db.exists()},f)
            f.flush(); os.fsync(f.fileno())
        fsync_directory(db.parent)
        if db.exists():
            os.replace(db, rollback)
        try:
            os.replace(staged, db)
            fsync_directory(db.parent)
            validate_database(db)
            journal.unlink()
            fsync_directory(db.parent)
        except BaseException:
            if rollback.exists():
                os.replace(rollback, db)
                fsync_directory(db.parent)
            else:
                db.unlink(missing_ok=True)
            journal.unlink(missing_ok=True)
            fsync_directory(db.parent)
            raise
        else:
            try: rollback.unlink(missing_ok=True)
            except OSError: pass  # Commit succeeded; retain the private original if cleanup fails.
        return recovery


def recover_interrupted(db):
    db=Path(db); journal=db.parent/'.restore-journal.json'
    if not journal.exists(): return False
    state=json.loads(journal.read_text('utf-8')); name=state['rollback']
    if Path(name).name!=name or not name.startswith('.rollback-') or state['original']!=db.name:
        raise ValueError('Neplatný záznam přerušené obnovy.')
    rollback=db.parent/name
    if rollback.exists(): os.replace(rollback,db)
    elif not state['had_original']: db.unlink(missing_ok=True)
    journal.unlink(); fsync_directory(db.parent)
    return True


def clean_interrupted_staging(db):
    """Startup only, after process ownership and journal recovery."""
    folder=Path(db).parent
    for location,patterns in [(folder,('.restore-*','.encrypted-*')),
                              (folder/'backups',('.snapshot-*','.manifest-*','.encrypted-*')),
                              (folder/'uploads',('.upload-*',))]:
        for pattern in patterns:
            for path in location.glob(pattern):
                if path.is_file() or path.is_symlink(): path.unlink()


class Uploads:
    """Opaque, owner-bound resumable uploads; one bounded chunk per request."""
    def __init__(self, folder):
        self.folder = Path(folder)
        self.entries = {}
        self.lock = threading.RLock()

    def reap(self):
        for uid, entry in list(self.entries.items()):
            if not entry.get('running') and time.monotonic() - entry['time'] > 3600:
                entry['path'].unlink(missing_ok=True)
                del self.entries[uid]

    def start(self, owner, size):
        if not isinstance(size, int) or not 0 < size <= MAX_IMPORT:
            raise ValueError('Maximum pro import zálohy je 5 GB.')
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.lock:
            self.reap()
            if self.entries:
                raise ValueError('Probíhá jiný import zálohy. Dokončete nebo zrušte jej.')
            space(self.folder, size * 2)
            stream, path = temporary(self.folder, '.upload-')
            stream.close()
            uid = secrets.token_urlsafe(32)
            self.entries[uid] = {'owner': owner, 'size': size, 'offset': 0, 'path': path, 'time': time.monotonic()}
            return uid

    def entry(self, uid, owner):
        e = self.entries.get(uid)
        if not e or not secrets.compare_digest(e['owner'], owner):
            raise ValueError('Import neexistuje nebo patří jiné relaci.')
        e['time'] = time.monotonic()
        return e

    def append(self, uid, owner, offset, stream, length):
        with self.lock:
            e = self.entry(uid, owner)
            if offset != e['offset'] or not 0 < length <= 4 * CHUNK or offset + length > e['size']:
                raise ValueError('Nesprávné pořadí nebo velikost části zálohy.')
            space(self.folder, length)
            try:
                with e['path'].open('ab') as out:
                    remaining = length
                    while remaining:
                        chunk = exact(stream, min(CHUNK, remaining))
                        out.write(chunk)
                        remaining -= len(chunk)
                    out.flush()
            except BaseException:
                with e['path'].open('r+b') as out:
                    out.truncate(offset)
                raise
            e['offset'] += length
            return e['offset']

    def finish(self, uid, owner):
        with self.lock:
            e = self.entry(uid, owner)
            if e.get('running'):
                raise ValueError('Obnova již probíhá.')
            if e['offset'] != e['size']:
                raise ValueError('Záloha nebyla nahrána celá.')
            e['running']=True
            return e['path'], e['size']

    def cancel(self, uid, owner, completed=False):
        with self.lock:
            e = self.entry(uid, owner)
            if e.get('running') and not completed: raise ValueError('Probíhající obnovu již nelze zrušit.')
            e['path'].unlink(missing_ok=True)
            del self.entries[uid]


class Scheduler:
    def __init__(self,db,interval=3600):
        self.db=Path(db); self.interval=interval; self.stop_event=threading.Event(); self.last_error=None
        self.thread=threading.Thread(target=self.run,daemon=True,name='SKLAD-hourly-backups')

    def tick(self):
        with DB_LOCK:
            try:
                target=snapshot(self.db,self.db.parent/'backups')
                verify_snapshot(target)
                retain(self.db.parent/'backups')
                self.last_error=None
            except Exception as e:
                self.last_error=str(e)
                (self.db.parent/'backup-error.txt').write_text(self.last_error,encoding='utf-8')
                return False
            (self.db.parent/'backup-error.txt').unlink(missing_ok=True)
            import usb_backup
            try:
                usb_backup.run(self.db.parent,target)
                (self.db.parent/'usb-error.txt').unlink(missing_ok=True)
            except Exception as e:
                self.last_error=str(e)
                (self.db.parent/'usb-error.txt').write_text(self.last_error,encoding='utf8')
                return False
            return True

    def run(self):
        while not self.stop_event.wait(self.interval): self.tick()

    def start(self): self.thread.start()
    def stop(self):
        self.stop_event.set()
        self.thread.join(timeout=10)
