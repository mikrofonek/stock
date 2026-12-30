import unittest
import test_fifo
import app,analytics,ledger,extensions as ex


class Analytics(unittest.TestCase):
    setUp=test_fifo.FIFO.setUp
    tearDown=test_fifo.FIFO.tearDown
    add=test_fifo.FIFO.add
    def test_consumption_excludes_transfers_and_inventory_and_offsets_storno(self):
        self.c.execute("INSERT INTO locations VALUES(2,'B','R','P')")
        self.add('P','2025-01-01',20,100)
        self.add('V','2025-01-02',5)
        ledger.transfer(self.c,'2025-01-03',1,[(1,1,2,2000)])
        ledger.inventory(self.c,'2025-11-01','S',2025,1,[(1,1,12000,0)])
        ledger.cancel(self.c,2,'2025-11-02','Vrácení',1)
        rows,months,top=analytics.report(self.c,'2025-01-01','2025-12-31')
        self.assertEqual(sum(r['value'] for r in rows if r['typ']=='V'),0)
        self.assertEqual(sum(v[0] for v in top.values()),0)
        self.assertEqual(len([r for r in rows if r['typ']=='Inventura']),1)

    def test_minimum_idle_history_price_and_partner_filters(self):
        self.add('P','2025-01-01',10,100)
        self.add('V','2025-01-02',2)
        self.c.execute("INSERT INTO minimums VALUES(1,'S',12000)")
        result=analytics.extended(self.c,'2025-01-01','2025-12-31','S',1,'month',180)
        self.assertEqual(result['recommendations'][0][5],4000)
        self.assertEqual(result['idle'][0][3],8000)
        self.assertEqual(result['values'][-1][1],800_000_000)
        self.assertEqual(result['prices'][0][3],100000)
        self.assertTrue(result['partners'])
        self.assertEqual(analytics.extended(self.c,'2025-01-01','2025-12-31','Other',1)['rows'],[])

    def test_abc_80_95_100_and_ranking_metrics(self):
        self.c.execute("INSERT INTO items VALUES(2,'B','Druhý','ks')")
        self.c.execute("INSERT INTO items VALUES(3,'C','Třetí','ks')")
        for item,qty in [(1,80),(2,15),(3,5)]:
            ex.line(self.c,ex.doc(self.c,'P','2025-01-01',1),item,1,qty*1000,1000)
            ex.line(self.c,ex.doc(self.c,'V','2025-01-02',1),item,1,qty*1000)
        result=analytics.extended(self.c,'2025-01-01','2025-12-31')
        self.assertEqual([r[3] for r in result['abc']],['A','B','C'])
        self.assertEqual(sorted(result['top'].values(),key=lambda r:r[0],reverse=True)[0][0],80000)
        single=analytics.extended(self.c,'2025-01-01','2025-12-31',item=1)
        self.assertEqual(single['abc'][0][3],'A')

    def test_graph_matches_full_fifo_at_each_date(self):
        self.c.execute("INSERT INTO locations VALUES(2,'B','R','P')")
        self.add('P','2025-01-01',20,100)
        self.add('V','2025-01-02',5)
        ledger.transfer(self.c,'2025-02-03',1,[(1,1,2,2000)])
        ledger.inventory(self.c,'2025-11-01','S',2025,1,[(1,1,12000,0)])
        ledger.cancel(self.c,2,'2025-11-02','Vrácení',1)
        for group in ('day','month','year'):
            for warehouse in ('','S','B'):
                points=analytics.extended(self.c,'2025-01-02','2025-12-31',warehouse,1,group)['values']
                for day,amount in points:
                    stock,_=app.replay(self.c,day)
                    self.assertEqual(amount,sum(v for (_,loc),(_,v) in stock.items()
                        if not warehouse or warehouse=={1:'S',2:'B'}[loc]))
