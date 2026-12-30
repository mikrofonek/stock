import io,os,sqlite3,json,secrets,unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import closing
from PIL import Image
import app,backups,purchases,usb_backup,test_features,schema_updates


class Next(unittest.TestCase):
    setUp=test_features.Features.setUp
    tearDown=test_features.Features.tearDown
    post=test_features.Features.post
    token=test_features.Features.token

    def get(self,path):
        return self.client.get(path,base_url=self.base)

    def send(self,path,**data):
        return self.post(path,dict(csrf=self.csrf,**data))

    def test_orders_partial_storno_and_documents(self):
        self.assertEqual(self.send('/catalog',item=1,action='profile',supplier=1,category='Motor').status_code,303)
        self.send('/minimum',item=1,warehouse='Sklad',qty='4',maximum='10')
        with app.connect() as c:
            self.assertEqual(purchases.proposals(c)[0]['need'],10000)
        data=dict(supplier=1,selection=purchases.signature([(1,'Sklad',10000)]))
        self.assertEqual(self.send('/orders',**data).status_code,303)
        self.assertIn('Návrh se změnil',self.send('/orders',**data).text)
        self.assertIn('OBJ-1',self.get('/receipt?part=1').text)
        for ext,header in [('pdf',b'%PDF'),('xlsx',b'PK')]:
            self.assertTrue(self.get('/orders.'+ext+'?id=1').data.startswith(header))
        params=dict(part=1,day='2025-01-02',partner=1,item0=1,loc0=1,qty0='3',price0='2')
        self.assertEqual(self.send('/receipt-preview',**params).status_code,200)
        with app.connect() as c:self.assertEqual(purchases.lines(c)[0]['remaining'],10000)
        self.assertEqual(self.send('/receipt',**params).status_code,303)
        self.assertIn('zbývající',self.send('/receipt',**dict(params,qty0='8')).text)
        with app.connect() as c:
            self.assertEqual(purchases.lines(c)[0]['remaining'],7000)
            self.assertEqual(purchases.proposals(c),[])
            self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],1)
        self.assertEqual(self.send('/cancel',doc=1,reason='Test',day='2025-01-03').status_code,303)
        with app.connect() as c:self.assertEqual(purchases.lines(c)[0]['remaining'],10000)

    def test_delivery_multiple_order_lines(self):
        import warehouse_tools
        with app.connect() as c:
            c.execute("INSERT INTO items VALUES(2,'B','Filtr','ks')")
            c.execute('INSERT INTO purchase_orders(supplier,actor) VALUES(1,1)')
            c.executemany("INSERT INTO purchase_lines(ordering,item,warehouse,qty) VALUES(1,?,'Sklad',?)",[(1,10000),(2,6000)])
        data=dict(day='2025-01-02',partner=1,part=1,item0=1,loc0=1,qty0='3',price0='2',
                  item1=2,loc1=1,qty1='4',price1='5,125')
        self.assertIn('zbývající',self.send('/receipt-preview',**data,item2=2,loc2=1,qty2='3',price2='2').text)
        self.assertEqual(self.send('/receipt',**data).status_code,303)
        with app.connect() as c:
            self.assertEqual([r['remaining'] for r in purchases.lines(c)],[7000,2000])
            draft,_=warehouse_tools.duplicate(c,1,'P',app.fmt)
            self.assertEqual((draft['price0'],draft['price1']),('2','5,125'))
        self.assertEqual(self.send('/cancel',doc=1,reason='Test',day='2025-01-03').status_code,303)
        with app.connect() as c:
            self.assertEqual([r['remaining'] for r in purchases.lines(c)],[10000,6000])

    def test_catalog_preferences_photo_and_duplicate(self):
        self.send('/items',code='B',name='Díl B',unit='ks')
        self.send('/catalog',action='fav',value='1',item=1)
        self.send('/catalog',action='note',item=1,note='<Test>')
        self.send('/catalog',action='profile',item=1,alias='Z-12',machine='Zetor',category='Stroj',other=2,barcode='EAN01')
        self.assertIn('&lt;Test&gt;',self.get('/item?id=1').text)
        self.assertIn('Díl B',self.get('/item?id=1').text)
        self.assertIn('★ A',self.get('/issue').text)
        self.assertIn('data-more="EAN01 Z-12"',self.get('/items?fav=1&category=Stroj').text)
        buf=io.BytesIO()
        Image.new('RGB',(3,3)).save(buf,'PNG')
        buf.seek(0)
        self.assertEqual(self.send('/catalog',item=1,action='photo',photo=(buf,'part.png')).status_code,303)
        self.assertEqual(self.get('/photo?id=1').mimetype,'image/jpeg')
        self.send('/receipt',day='2025-01-02',partner=1,item0=1,loc0=1,qty0='3',price0='2')
        self.assertIn('data-retry=',self.get('/receipt?copy=1').text)
        with app.connect() as c:self.assertEqual(c.execute('SELECT count(*) FROM docs').fetchone()[0],1)

    def test_shared_count_revision_and_print(self):
        self.send('/receipt',day='2025-01-01',partner=1,item0=1,loc0=1,qty0='10',price0='2')
        fields=dict(warehouse='Sklad',day='2025-06-02',item0=1,loc0=1,qty0='9',again0='1')
        r=self.send('/save-count',**fields)
        fields['revision']=r.json['revision']
        self.assertEqual(self.send('/save-count',**dict(fields,revision='')).status_code,409)
        self.assertIn('value="9"',self.get('/inventory?warehouse=Sklad&day=2025-06-02').text)
        self.assertTrue(self.get('/inventory.pdf?warehouse=Sklad&day=2025-06-02&rack=R').data.startswith(b'%PDF'))
        self.assertIn('Přepočítejte',self.send('/inventory',confirm='yes',**fields).text)
        self.assertEqual(self.send('/inventory',confirm='yes',**dict(fields,again0='')).status_code,303)
        with app.connect() as c:
            self.assertFalse(c.execute('SELECT 1 FROM draft_counts').fetchone())
            self.assertEqual(app.replay(c)[0][1,1][0],9000)

    def test_worker_manual_receipt_without_order_access(self):
        with app.connect() as c:c.execute("UPDATE users SET role='worker' WHERE id=1")
        for path in ('/orders','/orders.pdf?id=1','/orders.xlsx?id=1'):
            self.assertEqual(self.get(path).status_code,403)
        for path in ('/orders','/integrity','/usb-setup'):
            self.assertEqual(self.send(path).status_code,403)
        self.assertIn('href="/receipt"',self.get('/').text)
        self.assertIn('Náhled příjemky',self.get('/receipt').text)
        self.assertEqual(self.get('/receipt?part=1').status_code,403)
        data=dict(day='2025-01-02',partner=1,item0=1,loc0=1,qty0='3',price0='2,50',reference='PO-123')
        for path in ('/receipt','/receipt-preview'):
            self.assertEqual(self.send(path,part='1',**data).status_code,403)
        self.assertEqual(self.send('/receipt-preview',**data).status_code,200)
        with app.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],0)
        self.assertEqual(self.send('/receipt',**data).status_code,303)
        with app.connect() as c:
            self.assertEqual(app.replay(c)[0][1,1],(3000,7500000))
            self.assertEqual(c.execute('SELECT reference FROM document_refs').fetchone()[0],'PO-123')
        self.assertIn('Uzávěrku provádí administrátor',self.get('/close').text)
        self.assertEqual(self.send('/catalog',action='note',item=1,note='Test').status_code,303)
        self.assertNotEqual(self.send('/catalog',action='profile',item=1,maker='X').status_code,303)

    def test_migrate_v3_snapshot_and_check(self):
        with app.connect() as c:
            c.execute('DROP TABLE profiles')
            c.execute('PRAGMA user_version=3')
        app.init()
        with app.connect() as c:
            self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],schema_updates.VERSION)
            self.assertEqual(c.execute('SELECT count(*) FROM items').fetchone()[0],1)
        original=next((app.DB.parent/'backups').glob('*.db'))
        with closing(sqlite3.connect(original)) as db:self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],3)
        self.assertIn('v pořádku',self.send('/integrity').text)

    @unittest.skipUnless(os.name=='nt','Windows DPAPI')
    def test_rotating_usb_with_simulated_volume(self):
        volume=app.DB.parent/'virtual'
        volume.mkdir()
        password=secrets.token_hex(15)
        with patch.object(usb_backup,'drives',return_value={str(volume):123}):
            usb_backup.setup(app.DB.parent,str(volume),password)
            cfg=app.DB.parent/'usb.json'
            self.assertNotIn(password,cfg.read_text())
            scheduler=backups.Scheduler(app.DB)
            for _ in range(11):self.assertTrue(scheduler.tick(),scheduler.last_error)
            files=list(volume.rglob('*.sklad'))
            self.assertEqual(len(files),10)
            latest=next(f for f in files if f.name=='SKLAD-01.sklad')
            self.assertEqual(json.loads(cfg.read_text())['next'],2)
            before=latest.read_bytes()
            with patch('backups.encrypted_chunks',side_effect=OSError('full')):
                with self.assertRaises(OSError): usb_backup.rotate(latest.parent,app.DB,password,1)
            self.assertEqual(latest.read_bytes(),before)
            with latest.open('rb') as f: backups.restore_stream(app.DB,f,len(before),password)
        with patch.object(usb_backup,'drives',return_value={}):
            self.assertFalse(scheduler.tick())
            self.assertTrue((app.DB.parent/'usb-error.txt').exists())

