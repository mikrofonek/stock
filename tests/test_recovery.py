import io
import re
from unittest.mock import patch
import json
import secrets
import shutil
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from contextlib import closing
import app,backups,schema_updates
from fixture_utils import legacy_database


class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=app.DB; app.DB=Path(self.tmp.name)/'db'; app.init(); app.SESS.clear()
    def tearDown(self):app.DB=self.old; self.tmp.cleanup(); app.SESS.clear()

    def test_legacy_migration_preserves_data_and_creates_backup(self):
        legacy=Path(self.tmp.name)/'legacy.db'
        legacy_database(legacy)
        with closing(sqlite3.connect(legacy)) as c: before=c.execute('SELECT COUNT(*) FROM docs').fetchone()[0]
        source=Path(self.tmp.name)/'legacy.sklad'; backups.encrypt_file(legacy,source,'TestPassword123')
        with source.open('rb') as f: backups.restore_stream(app.DB,f,source.stat().st_size,'TestPassword123')
        with app.connect() as c:
            self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],schema_updates.VERSION)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],before)
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        self.assertTrue(list((app.DB.parent/'backups').glob('sklad-*.db')))

    def test_interrupted_install_recovers_on_startup(self):
        original=app.DB.read_bytes(); rollback=app.DB.parent/'.rollback-test'
        app.DB.rename(rollback); app.DB.write_bytes(b'broken-new-file')
        (app.DB.parent/'.restore-journal.json').write_text(json.dumps({'rollback':rollback.name,'original':app.DB.name,'had_original':True}))
        app.init()
        self.assertEqual(app.DB.read_bytes(),original)
        self.assertFalse(rollback.exists())

    def test_interrupted_decryption_and_upload_are_cleaned_on_restart(self):
        (app.DB.parent/'.restore-orphan').write_bytes(b'unauthenticated plaintext')
        uploads=app.DB.parent/'uploads'; uploads.mkdir()
        (uploads/'.upload-orphan').write_bytes(b'ciphertext')
        app.init()
        self.assertFalse((app.DB.parent/'.restore-orphan').exists())
        self.assertFalse(list(uploads.iterdir()))

    def test_background_restore_in_empty_installation(self):
        source=Path(self.tmp.name)/'source.db'; shutil.copyfile(app.DB,source)
        with closing(sqlite3.connect(source)) as c:
            salt=secrets.token_hex(16); c.execute('INSERT INTO users VALUES(1,?,?,?,?)',('restored',salt,app.password('TestPassword123',salt),'admin')); c.commit()
        encrypted=Path(self.tmp.name)/'source.sklad'; backups.encrypt_file(source,encrypted,'TestPassword123')
        client=app.web.test_client(); base=f'http://127.0.0.1:{app.PORT}'; body=client.get('/',base_url=base).text
        csrf=re.search('name="csrf" value="([^"]+)',body)[1]
        headers={'X-CSRF-Token':csrf}
        r=client.post('/backup-api/start',json={'size':encrypted.stat().st_size},headers=headers,base_url=base)
        self.assertEqual(r.status_code,200); uid=r.json['id']; raw=encrypted.read_bytes()
        self.assertEqual(client.post('/backup-api/chunk/'+uid,data=raw,headers={**headers,'X-Upload-Offset':'0','Content-Type':'application/octet-stream'},base_url=base).status_code,200)
        r=client.post('/backup-api/restore/'+uid,json={'password':'TestPassword123','confirm':'yes'},headers=headers,base_url=base)
        self.assertEqual(r.status_code,200); job=r.json['job']
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            state=client.get('/backup-api/status/'+job,base_url=base).json
            if state['finished']:break
            time.sleep(.02)
        self.assertTrue(state['success'],state)
        with app.connect() as c:self.assertEqual(c.execute('SELECT name FROM users').fetchone()[0],'restored')

    def test_scheduler_uses_integrity_and_reports_failure(self):
        scheduler=backups.Scheduler(app.DB)
        self.assertTrue(scheduler.tick())
        self.assertIsNone(scheduler.last_error)
        with patch('backups.snapshot',side_effect=OSError('injected disk error')):
            self.assertFalse(scheduler.tick())
        self.assertIn('disk error',(app.DB.parent/'backup-error.txt').read_text())
