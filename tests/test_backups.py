"""Recovery tests always operate on copies, never the supplied database."""
import io
from contextlib import closing
import os
import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import backups


class BoundedReader(io.BytesIO):
    def read(self, size=-1):
        if not 0 <= size <= backups.CHUNK:
            raise AssertionError('Unbounded read')
        return super().read(size)


class Backups(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db = self.root / 'sklad.db'
        with closing(sqlite3.connect(self.db)) as c, c:
            c.executescript((app.BASE / 'schema.sql').read_text())
            import extensions
            extensions.migrate(c)
            c.execute("CREATE TABLE admin_audit(id INTEGER PRIMARY KEY, actor INTEGER, action TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
            salt=secrets.token_hex(16)
            c.execute('INSERT INTO users VALUES(1,?,?,?,?)',('admin',salt,app.password('TestPassword123',salt),'admin'))
        self.raw = self.db.read_bytes()
        self.encrypted = self.root / 'export.sklad'

    def tearDown(self):
        self.tmp.cleanup()

    def export(self):
        backups.encrypt_file(self.db, self.encrypted, 'TestHeslo123')

    def test_roundtrip_bounded_and_progress(self):
        progress = []
        self.export()
        with self.encrypted.open('rb') as f:
            data = f.read()
        backups.restore_stream(self.db, BoundedReader(data), len(data), 'TestHeslo123',
                               progress=lambda n, total: progress.append((n, total)))
        self.assertEqual(self.db.read_bytes(), self.raw)
        self.assertEqual(progress[-1], (len(self.raw), len(self.raw)))
        self.assertTrue(list((self.root / 'backups').glob('sklad-*.db')))
        self.assertEqual(list(self.root.glob('.restore-*')), [])

    def test_wrong_password_tamper_truncation_and_trailing_data(self):
        self.export()
        data = self.encrypted.read_bytes()
        for raw, pw in [(data, 'WrongHeslo123'), (data[:-1], 'TestHeslo123'),
                        (data + b'x', 'TestHeslo123'),
                        (data[:100] + bytes([data[100] ^ 1]) + data[101:], 'TestHeslo123')]:
            with self.subTest(length=len(raw), pw=pw):
                with self.assertRaises(ValueError):
                    backups.restore_stream(self.db, BoundedReader(raw), len(raw), pw)
                self.assertEqual(self.db.read_bytes(), self.raw)
                self.assertFalse(list(self.root.glob('.restore-*')))

    def test_oversize_and_disk_space_preflight(self):
        with self.assertRaises(ValueError):
            backups.restore_stream(self.db, BoundedReader(b''), backups.MAX_IMPORT + 1, 'TestHeslo123')
        self.export()
        with patch('backups.shutil.disk_usage', return_value=type('Disk', (), {'free': 1})()):
            with self.encrypted.open('rb') as f, self.assertRaises(ValueError):
                backups.restore_stream(self.db, f, self.encrypted.stat().st_size, 'TestHeslo123')
        self.assertEqual(self.db.read_bytes(), self.raw)

    def test_invalid_sqlite_and_incompatible_schema(self):
        for content in [b'not sqlite', None]:
            source = self.root / 'bad.db'
            if content:
                source.write_bytes(content)
            else:
                source.unlink(missing_ok=True)
                with closing(sqlite3.connect(source)) as c, c:
                    c.execute('CREATE TABLE foreign_application(secret TEXT)')
            backups.encrypt_file(source, self.encrypted, 'TestHeslo123')
            with self.encrypted.open('rb') as f, self.assertRaises(ValueError):
                backups.restore_stream(self.db, f, self.encrypted.stat().st_size, 'TestHeslo123')
            self.assertEqual(self.db.read_bytes(), self.raw)

    def test_failure_after_install_rolls_back(self):
        self.export()
        with self.encrypted.open('rb') as f, patch('backups.validate_database', side_effect=[None, ValueError('injected')]):
            with self.assertRaises(ValueError):
                backups.restore_stream(self.db, f, self.encrypted.stat().st_size, 'TestHeslo123')
        self.assertEqual(self.db.read_bytes(), self.raw)

    def test_local_backup_integrity_retention_and_permissions(self):
        folder = self.root / 'backups'
        b = backups.snapshot(self.db, folder)
        self.assertTrue(backups.verify_snapshot(b))
        if os.name=='posix': self.assertEqual(b.stat().st_mode & 0o777, 0o600)
        # Windows access is governed by inherited profile-directory ACLs, not POSIX mode bits.
        os.utime(b, (1, 1))
        os.utime(b.with_suffix('.json'), (1, 1))
        recent = backups.snapshot(self.db, folder)
        backups.retain(folder)
        self.assertFalse(b.exists())
        self.assertTrue(recent.exists())
        recent.write_bytes(b'corrupted')
        with self.assertRaises(ValueError):
            backups.verify_snapshot(recent)

    def test_upload_offset_owner_size_and_abort(self):
        uploads = backups.Uploads(self.root / 'uploads')
        uid = uploads.start('session-a', 10)
        with self.assertRaises(ValueError):
            uploads.append(uid, 'session-b', 0, io.BytesIO(b'ab'), 2)
        with self.assertRaises(ValueError):
            uploads.append(uid, 'session-a', 2, io.BytesIO(b'ab'), 2)
        self.assertEqual(uploads.append(uid, 'session-a', 0, io.BytesIO(b'ab'), 2), 2)
        with self.assertRaises(ValueError):
            uploads.finish(uid, 'session-a')
        uploads.cancel(uid, 'session-a')
        self.assertFalse(list((self.root / 'uploads').iterdir()))

    def test_non_integer_ledger_and_unusable_credentials_are_rejected(self):
        import shutil
        for invalid in ('real','password'):
            source=self.root/'invalid.db'; shutil.copyfile(self.db,source)
            with closing(sqlite3.connect(source)) as c, c:
                if invalid=='password': c.execute("UPDATE users SET hash='invalid'")
                else:
                    c.executescript("INSERT INTO items VALUES(1,'A','Materiál','ks'); INSERT INTO locations VALUES(1,'S','R','P'); INSERT INTO partners VALUES(1,'D','D'); INSERT INTO docs VALUES(1,'P-2025-00001','P','2025-01-01',1,1); INSERT INTO lines VALUES(1,1,1,1,1.5,1000);")
            backups.encrypt_file(source,self.encrypted,'TestHeslo123')
            with self.encrypted.open('rb') as f,self.assertRaises(ValueError):
                backups.restore_stream(self.db,f,self.encrypted.stat().st_size,'TestHeslo123')
            self.assertEqual(self.db.read_bytes(),self.raw)
