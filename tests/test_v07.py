import unittest,tempfile,shutil,sqlite3
from pathlib import Path
import migration,analytics
from contextlib import closing
from fixture_utils import legacy_database
class V07(unittest.TestCase):
 def test_transfer(self):
  with tempfile.TemporaryDirectory() as d:
   source=legacy_database(Path(d)/'source.db'); target=Path(d)/'new.db'; shutil.copy(source,target); raw=source.read_bytes(); encrypted=migration.encrypt(raw,'test12345')
   with self.assertRaises(ValueError): migration.restore(target,encrypted,'wrong12345')
   self.assertEqual(target.read_bytes(),raw)
   migration.restore(target,encrypted,'test12345'); self.assertEqual(target.read_bytes(),raw)
 def test_report(self):
  with tempfile.TemporaryDirectory() as d:
   source=legacy_database(Path(d)/'source.db')
   with closing(sqlite3.connect(source)) as c:
    c.row_factory=sqlite3.Row; rows,months,top=analytics.report(c,'1900-01-01','9999-12-31'); self.assertTrue(rows); self.assertTrue(top); self.assertEqual(sum(a[1] for a in top.values()),sum(r['value'] for r in rows if r['typ']=='V'))
