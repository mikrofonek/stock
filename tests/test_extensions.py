import unittest,tempfile,sqlite3
from pathlib import Path
import app,extensions as ex
class Extensions(unittest.TestCase):
 def test_transfer_and_backup(self):
  with tempfile.TemporaryDirectory() as tmp:
   c=sqlite3.connect(Path(tmp)/'test.db'); c.row_factory=sqlite3.Row
   c.executescript((app.BASE/'schema.sql').read_text()); ex.migrate(c)
   c.execute("INSERT INTO users VALUES(1,'a','s','h','admin')"); c.execute("INSERT INTO items VALUES(1,'a','Ložisko','ks')")
   c.executemany('INSERT INTO locations VALUES(?,?,?,?)',[(1,'A','1','1'),(2,'B','1','1')]); day='2025-01-01'
   ex.line(c,ex.doc(c,'P',day,1),1,1,10000,12000)
   a=ex.line(c,ex.doc(c,'V',day,1),1,1,3000); b=ex.line(c,ex.doc(c,'P',day,1),1,2,3000); c.execute('INSERT INTO transfers VALUES(?,?)',(a,b)); c.commit()
   stock,cost=app.replay(c); self.assertEqual(stock[(1,2)],(3000,36000000)); self.assertEqual(cost[a],cost[b]); self.assertTrue(ex.backup(c,Path(tmp)/'backup').exists())
   self.assertTrue(ex.pdf(c,1,cost,app.money,app.fmt,app.BASE).startswith(b'%PDF')); self.assertTrue(ex.excel(c,stock).startswith(b'PK'))
   c.execute("INSERT INTO closures VALUES(2025,'2026-01-01',1)"); self.assertRaises(ValueError,ex.check_day,c,day); c.close()
