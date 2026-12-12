import unittest
import test_fifo
import app, extensions as ex
class WarehouseFIFO(unittest.TestCase):
 setUp=test_fifo.FIFO.setUp
 tearDown=test_fifo.FIFO.tearDown
 add=test_fifo.FIFO.add
 def test_transfer_origin(self):
  self.c.execute("INSERT INTO locations VALUES(2,'B','R','P')")
  self.add('P','2026-01-01',10,100)
  ex.line(self.c,ex.doc(self.c,'P','2026-01-02',1),1,2,10000,150000)
  a=ex.line(self.c,ex.doc(self.c,'V','2026-01-03',1),1,1,5000)
  b=ex.line(self.c,ex.doc(self.c,'P','2026-01-03',1),1,2,5000)
  self.c.execute('INSERT INTO transfers VALUES(?,?)',(a,b))
  v=ex.line(self.c,ex.doc(self.c,'V','2026-01-04',1),1,2,5000)
  audit={}; stock,cost=app.replay(self.c,audit=audit)
  self.assertEqual(cost[v],500000000); self.assertEqual(audit[v][0][0][0],'2026-01-01')
  self.assertEqual(app.replay(self.c,'2026-01-02')[0][(1,2)][0],10000)
 def test_warehouse_not_shelf(self):
  self.c.execute("INSERT INTO locations VALUES(2,'S','R','P2')")
  self.add('P','2026-01-01',10,100)
  ex.line(self.c,ex.doc(self.c,'P','2026-01-02',1),1,2,10000,150000)
  v=ex.line(self.c,ex.doc(self.c,'V','2026-01-03',1),1,2,5000)
  stock,cost=app.replay(self.c); self.assertEqual(cost[v],500000000); self.assertEqual(stock[(1,2)][0],5000)
  self.assertEqual(sum(v for q,v in stock.values()),2000000000)
