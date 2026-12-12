import unittest, tempfile
from pathlib import Path
import app, seed_demo
class Demo(unittest.TestCase):
 def test_seed(self):
  old=app.DB
  try:
   with tempfile.TemporaryDirectory() as tmp:
    app.DB=Path(tmp)/'demo.db'; seed_demo.seed()
    with app.connect() as c:
     self.assertEqual(c.execute('SELECT count(*) FROM items').fetchone()[0],102)
     self.assertEqual(c.execute('SELECT count(*) FROM docs').fetchone()[0],62)
     self.assertEqual(sum(v for q,v in app.replay(c)[0].values()),1646740*1000000)
     self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
    with self.assertRaises(FileExistsError): seed_demo.seed()
  finally: app.DB=old
