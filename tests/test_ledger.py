import unittest
import test_fifo
import app
import ledger
import extensions as ex


class Ledger(unittest.TestCase):
    setUp = test_fifo.FIFO.setUp
    tearDown = test_fifo.FIFO.tearDown
    add = test_fifo.FIFO.add

    def test_issue_cancellation_restores_original_price_and_date(self):
        self.add('P','2025-01-01',10,100)
        self.add('P','2025-01-02',10,200)
        self.add('V','2025-01-03',8)
        ledger.cancel(self.c,3,'2025-01-04','Chybný odběratel',1)
        later = ex.line(self.c,ex.doc(self.c,'V','2025-01-05',1),1,1,10000)
        audit = {}
        stock,cost = app.replay(self.c,audit=audit)
        self.assertEqual(cost[later],1_000_000_000)
        self.assertEqual(audit[later][0][0][0],'2025-01-01')
        self.assertEqual(app.replay(self.c,'2025-01-03')[0][(1,1)][0],12000)
        with self.assertRaises(ValueError):
            ledger.cancel(self.c,3,'2025-01-06','Znovu',1)

    def test_consumed_receipt_cannot_be_cancelled(self):
        self.add('P','2025-01-01',10,100)
        self.add('V','2025-01-02',1)
        with self.assertRaises(ValueError):
            ledger.cancel(self.c,1,'2025-01-03','Chyba',1)

    def test_transfer_document_and_cancellation(self):
        self.c.execute("INSERT INTO locations VALUES(2,'B','R','P')")
        self.add('P','2025-01-01',10,100)
        self.add('P','2025-01-02',10,200)
        op = ledger.transfer(self.c,'2025-01-03',1,[(1,1,2,3000),(1,1,2,4000)])
        self.assertEqual(self.c.execute('SELECT num FROM operations WHERE id=?',(op,)).fetchone()[0],'T-2025-00001')
        doc = self.c.execute('SELECT doc FROM operation_docs WHERE operation=? ORDER BY doc',(op,)).fetchone()[0]
        ledger.cancel(self.c,doc,'2025-01-04','Chybné místo',1)
        self.assertEqual(app.replay(self.c)[0][(1,1)],(20000,3_000_000_000))

    def test_full_inventory_and_closure_keep_layers(self):
        self.add('P','2025-01-01',10,100)
        self.add('P','2025-01-02',10,200)
        ledger.inventory(self.c,'2025-11-01','S',2025,1,[(1,1,18000,0)])
        self.add('V','2025-12-01',3)
        before = app.replay(self.c)[0]
        calls=[]
        op = ledger.close(self.c,2025,1,lambda:calls.append(True))
        self.assertEqual(calls,[True])
        self.assertEqual(before,app.replay(self.c)[0])
        self.assertEqual(sum(r[0]*r[1] for r in self.c.execute('SELECT quantity,price FROM closing_layers WHERE operation=?',(op,))),sum(v for q,v in before.values()))
        with self.assertRaises(ValueError):
            ex.check_day(self.c,'2025-12-31')
        with self.assertRaises(ValueError):
            ledger.close(self.c,2025,1,lambda:None)

    def test_inventory_after_year_end_and_continuing_operations(self):
        self.add('P','2025-12-01',10,100)
        self.add('V','2026-01-03',2)
        ledger.inventory(self.c,'2026-01-10','S',2025,1,[(1,1,7000,0)])
        self.assertEqual(app.replay(self.c,'2025-12-31')[0][(1,1)][0],9000)
        self.assertEqual(app.replay(self.c)[0][(1,1)][0],7000)
        self.add('V','2026-01-11',1)
        ledger.close(self.c,2025,1,lambda:None)
        self.assertEqual(app.replay(self.c)[0][(1,1)][0],6000)

    def test_inventory_must_include_stock_and_all_warehouses(self):
        self.add('P','2025-01-01',10,100)
        with self.assertRaises(ValueError):
            ledger.inventory(self.c,'2025-11-01','S',2025,1,[])
        with self.assertRaises(ValueError):
            ledger.close(self.c,2025,1,lambda:None)

    def test_reason_and_admin_required(self):
        self.add('P','2025-01-01',10,100)
        with self.assertRaises(ValueError):
            ledger.cancel(self.c,1,'2025-01-03','',1)
        self.c.execute("INSERT INTO users VALUES(2,'w','s','h','worker')")
        for action in [lambda:ledger.cancel(self.c,1,'2025-01-03','chyba',2),lambda:ledger.inventory(self.c,'2025-11-01','S',2025,2,[]),lambda:ledger.close(self.c,2025,2,lambda:None)]:
            with self.assertRaises(ValueError): action()

    def test_ordinary_inventory_is_allowed_outside_annual_window(self):
        self.add('P','2025-01-01',10,100)
        op=ledger.inventory(self.c,'2025-05-01','S',None,1,[(1,1,10000,0)])
        self.assertIsNone(self.c.execute('SELECT year FROM operations WHERE id=?',(op,)).fetchone()[0])
        self.assertEqual(app.replay(self.c)[0][(1,1)][0],10000)
        with self.assertRaises(ValueError): ledger.close(self.c,2025,1,lambda:None)
