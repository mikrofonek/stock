import unittest,tempfile
from pathlib import Path
import app
class FIFO(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=app.DB; app.DB=Path(self.tmp.name)/'data'/'test.db'; app.init(); self.c=app.connect(); self.c.executescript("INSERT INTO users VALUES(1,'a','s','h','admin'); INSERT INTO items VALUES(1,'A','Materiál','ks'); INSERT INTO locations VALUES(1,'S','R','P'); INSERT INTO partners VALUES(1,'D','D');")
    def tearDown(self): self.c.close(); app.DB=self.old; self.tmp.cleanup()
    def add(self,k,d,q,p=0):
        i=self.c.execute('INSERT INTO docs(num,kind,day,partner,user) VALUES(?,?,?,?,1)',(str(self.c.execute('SELECT COUNT(*) FROM docs').fetchone()[0]),k,d,1)).lastrowid; self.c.execute('INSERT INTO lines(doc,item,location,qty,price) VALUES(?,1,1,?,?)',(i,q*1000,p*1000))
    def test_fifo(self):
        self.add('P','2026-01-01',10,100); self.add('P','2026-01-02',10,150); self.add('V','2026-01-03',15); self.assertEqual(app.replay(self.c)[0][(1,1)],(5000,750000000)); self.assertEqual(app.replay(self.c,'2026-01-01')[0][(1,1)],(10000,1000000000))
    def test_negative(self):
        self.add('P','2026-01-02',10,100); self.add('V','2026-01-01',1); self.assertRaises(ValueError,app.replay,self.c)
    def test_backdate(self):
        self.add('P','2026-01-02',10,150); self.add('V','2026-01-03',5); self.add('P','2026-01-01',5,100); self.assertEqual(app.replay(self.c)[0][(1,1)],(10000,1500000000))
