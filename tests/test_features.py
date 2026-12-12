import io
import re
import secrets
import tempfile
import unittest
from pathlib import Path
from openpyxl import Workbook,load_workbook
import app
import accounts
import ledger
import workbooks


class Features(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=app.DB; app.DB=Path(self.tmp.name)/'test.db'; app.init(); app.SESS.clear(); app.ATTEMPTS.clear()
        with app.connect() as c:
            salt=secrets.token_hex(16)
            c.execute('INSERT INTO users VALUES(1,?,?,?,?)',('admin',salt,app.password('TestPassword123',salt),'admin'))
            c.execute("INSERT INTO items VALUES(1,'A','Ložisko','ks')")
            c.execute("INSERT INTO locations VALUES(1,'Sklad','R','P')")
            c.execute("INSERT INTO partners VALUES(1,'Dodavatel','D')")
            c.execute("INSERT INTO partners VALUES(2,'Odběratel','O')")
        self.client=app.web.test_client(); self.base=f'http://127.0.0.1:{app.PORT}'
        self.client.get('/',base_url=self.base)
        self.post('/login',dict(name='admin',password='TestPassword123'))
        self.csrf=self.token(self.client.get('/',base_url=self.base).text)
    def tearDown(self): app.DB=self.old; self.tmp.cleanup(); app.SESS.clear()
    def token(self,body): return re.search('name="csrf" value="([^"]+)',body)[1]
    def post(self,path,data,**kwargs):
        if path in ('/setup','/login'): data=dict(data,csrf=self.token(self.client.get('/',base_url=self.base).text))
        return self.client.post(path,data=data,base_url=self.base,**kwargs)
    def book(self,rows):
        w=Workbook(); w.remove(w.active)
        for sheet,data in rows.items():
            s=w.create_sheet(sheet); s.append(workbooks.SHEETS[sheet])
            for r in data:s.append(r)
        out=io.BytesIO(); w.save(out); return out.getvalue()

    def test_preview_atomic_documents_and_no_side_effects(self):
        data=self.book({'Pohyby':[['import-1','P','2025-01-01','Dodavatel','A',1,'10','100',''],['import-1','P','2025-01-01','Dodavatel','A',1,'5','200','']]})
        with app.connect() as c:
            parsed,errors=workbooks.preview(c,data,1); self.assertEqual(errors,[])
            self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],0)
            workbooks.apply(c,parsed,1)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],1)
            self.assertEqual(app.replay(c)[0][(1,1)],(15000,2_000_000_000))

    def test_bad_last_row_does_not_save_first_row(self):
        data=self.book({'Karty':[['NEW','Nová','ks'],['A','Duplicitní','ks']]})
        with app.connect() as c:
            parsed,errors=workbooks.preview(c,data,1)
            self.assertTrue(errors)
            self.assertFalse(c.execute("SELECT 1 FROM items WHERE code='NEW'").fetchone())

    def test_formula_rejected_and_export_uses_literal_strings(self):
        data=self.book({'Karty':[['NEW','=1+1','ks']]})
        self.assertTrue(workbooks.parse(data)[1])
        with app.connect() as c:
            c.execute("INSERT INTO items VALUES(2,'=1+1','Materiál','ks')")
            book=load_workbook(io.BytesIO(workbooks.export(c)),read_only=True,data_only=False)
            try: self.assertEqual(list(book['Karty'].rows)[2][0].data_type,'s')
            finally:book.close()

    def test_excel_web_requires_confirmation(self):
        data=self.book({'Karty':[['NEW','Nová','ks']]})
        r=self.post('/excel',{'csrf':self.csrf,'file':(io.BytesIO(data),'karty.xlsx')})
        self.assertIn('Náhled importu',r.text)
        with app.connect() as c:self.assertFalse(c.execute("SELECT 1 FROM items WHERE code='NEW'").fetchone())
        key=re.search('name="preview" value="([^"]+)',r.text)[1]
        self.assertEqual(self.post('/excel',{'csrf':self.csrf,'preview':key}).status_code,303)
        with app.connect() as c:self.assertTrue(c.execute("SELECT 1 FROM items WHERE code='NEW'").fetchone())

    def test_accounts_force_change_preserve_last_admin_and_audit(self):
        with app.connect() as c:
            worker=accounts.create(c,'skladnik','Temporary123','worker',1,app.password)
            self.assertEqual(c.execute('SELECT must_change FROM user_state WHERE user=?',(worker,)).fetchone()[0],1)
            with self.assertRaises(ValueError):accounts.update(c,1,'worker',1,1)
            with self.assertRaises(ValueError):accounts.update(c,1,'admin',0,1)
            accounts.change_password(c,worker,'NewPassword123',worker,app.password,'Temporary123')
            self.assertEqual(c.execute('SELECT must_change FROM user_state WHERE user=?',(worker,)).fetchone()[0],0)
            accounts.update(c,worker,'worker',0,1)
            self.assertGreaterEqual(c.execute('SELECT COUNT(*) FROM admin_audit').fetchone()[0],3)

    def test_escaped_select_and_sql_injection_login(self):
        self.assertNotIn('value=""><script',app.select('Sklad','warehouse',[('\"><script>','x')]))
        client=app.web.test_client(); csrf=self.token(client.get('/',base_url=self.base).text)
        r=client.post('/login',data={'name':"' OR 1=1 --",'password':'anything','csrf':csrf},base_url=self.base)
        self.assertIn('Nesprávné',r.text)
        self.assertNotIn('Přehled skladu',r.text)

    def test_multirow_rollback_and_cancellation_pdf(self):
        r=self.post('/receipt',{'csrf':self.csrf,'day':'2025-01-01','partner':1,'item0':1,'loc0':1,'qty0':'10','price0':'100','item1':999,'loc1':1,'qty1':'1','price1':'1'})
        with app.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],0)
        self.post('/receipt',{'csrf':self.csrf,'day':'2025-01-01','partner':1,'item0':1,'loc0':1,'qty0':'10','price0':'100'})
        self.post('/cancel',{'csrf':self.csrf,'doc':1,'day':'2025-01-02','reason':'Chyba'})
        r=self.client.get('/operation-pdf?id=1',base_url=self.base)
        self.assertTrue(r.data.startswith(b'%PDF'))
        with app.connect() as c:self.assertEqual(app.replay(c)[0][(1,1)][0],0)

    def test_transfer_inventory_continuing_operation_and_closure_through_forms(self):
        self.post('/receipt',{'csrf':self.csrf,'day':'2025-01-01','partner':1,'item0':1,'loc0':1,'qty0':'10','price0':'100'})
        self.post('/locations',{'csrf':self.csrf,'warehouse':'Sklad','rack':'R','shelf':'P2'})
        r=self.post('/transfer',{'csrf':self.csrf,'day':'2025-01-02','item0':1,'loc0':1,'target0':2,'qty0':'5'})
        self.assertEqual(r.status_code,303)
        r=self.post('/inventory',{'csrf':self.csrf,'day':'2025-11-01','warehouse':'Sklad','year':'2025','confirm':'yes','item0':1,'loc0':1,'qty0':'4','price0':'0','item1':1,'loc1':2,'qty1':'6','price1':'200'})
        self.assertEqual(r.status_code,303)
        r=self.post('/issue',{'csrf':self.csrf,'day':'2025-11-02','partner':2,'item0':1,'loc0':1,'qty0':'3'})
        self.assertEqual(r.status_code,303)
        r=self.post('/close',{'csrf':self.csrf,'year':'2025'})
        self.assertEqual(r.status_code,303)
        with app.connect() as c:
            self.assertEqual(sum(v for q,v in app.replay(c)[0].values()),800_000_000)
            ops=list(c.execute('SELECT id,kind FROM operations ORDER BY id'))
            self.assertEqual([r['kind'] for r in ops],['T','I','U'])
        for op,kind in ops:
            r=self.client.get('/operation-pdf?id='+str(op),base_url=self.base)
            self.assertTrue(r.data.startswith(b'%PDF'),kind)

    def test_corrected_document_is_linked_and_cannot_precede_storno(self):
        base={'csrf':self.csrf,'partner':1,'item0':1,'loc0':1,'qty0':'10','price0':'100'}
        self.post('/receipt',dict(base,day='2025-01-01'))
        self.post('/cancel',{'csrf':self.csrf,'doc':1,'day':'2025-01-02','reason':'Chybná cena'})
        self.post('/receipt',dict(base,day='2025-01-01',corrects=1,correction_reason='Správná cena',price0='120'))
        with app.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM corrections').fetchone()[0],0)
        r=self.post('/receipt',dict(base,day='2025-01-02',corrects=1,correction_reason='Správná cena',price0='120'))
        self.assertEqual(r.status_code,303)
        with app.connect() as c:
            self.assertEqual(c.execute('SELECT COUNT(*) FROM corrections').fetchone()[0],1)
            self.assertEqual(sum(v for q,v in app.replay(c)[0].values()),1_200_000_000)

    def test_large_document_rows_and_import_opening_transfer_inventory(self):
        fields={'csrf':self.csrf,'day':'2025-01-01','partner':1}
        for n in range(120):fields.update({f'item{n}':1,f'loc{n}':1,f'qty{n}':'1',f'price{n}':'1'})
        self.assertEqual(self.post('/receipt',fields).status_code,303)
        with app.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM lines').fetchone()[0],120)
        issue={'csrf':self.csrf,'day':'2025-01-02','partner':2}
        for n in range(120):issue.update({f'item{n}':1,f'loc{n}':1,f'qty{n}':'0,5'})
        self.assertEqual(self.post('/issue',issue).status_code,303)
        with app.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM lines').fetchone()[0],240)
        self.post('/locations',{'csrf':self.csrf,'warehouse':'Other','rack':'R','shelf':'P'})
        data=self.book({'Počáteční zásoby':[['2025-02-01','A',1,'10','2']], 'Pohyby':[['t1','T','2025-02-02','','A',1,'3','','2']], 'Inventura':[['Other','2025-11-01','2025','A',2,'2','0']]})
        with app.connect() as c:
            parsed,errors=workbooks.preview(c,data,1); self.assertEqual(errors,[])
            workbooks.apply(c,parsed,1)
            self.assertEqual(app.replay(c)[0][(1,2)][0],2000)

    def test_complete_export_material_detail_and_audit(self):
        self.post('/receipt',{'csrf':self.csrf,'day':'2025-01-01','partner':1,'item0':1,'loc0':1,'qty0':'10','price0':'100'})
        self.post('/issue',{'csrf':self.csrf,'day':'2025-01-02','partner':2,'item0':1,'loc0':1,'qty0':'2'})
        body=self.client.get('/item?id=1',base_url=self.base).text
        self.assertIn('P-2025-00001',body)
        self.assertIn('Původní příjemka',body)
        self.assertIn('Potvrzení dokladu',self.client.get('/audit',base_url=self.base).text)
        with app.connect() as c: raw=workbooks.export(c)
        book=load_workbook(io.BytesIO(raw),read_only=True)
        try:
            self.assertTrue({'Historie','FIFO audit','FIFO vrstvy','Hodnota skladů','Zásoby po umístění','Protokoly','Inventurní soupisy','Uzávěrkové stavy','Uzávěrkové vrstvy','Opravné vazby','Audit operací'}<=set(book.sheetnames))
            self.assertEqual(len(list(book['Historie'].rows)),3)
            self.assertEqual(list(book['Zásoby po umístění'].values)[1][2],'8')
            self.assertEqual(list(book['Hodnota skladů'].values)[1][3],'800')
            self.assertNotIn('value',list(book['Zásoby po umístění'].values)[0])
        finally:book.close()

    def test_zero_prices_and_legacy_number_gaps(self):
        fields={'csrf':self.csrf,'day':'2025-01-01','partner':1,'item0':1,'loc0':1,'qty0':'1','price0':'0,0'}
        self.assertEqual(self.post('/receipt',fields).status_code,303)
        with app.connect() as c:
            did=c.execute("INSERT INTO docs(num,kind,day,partner,user) VALUES('P-2025-00003','P','2025-01-01',1,1)").lastrowid
            c.execute('INSERT INTO lines(doc,item,location,qty,price) VALUES(?,1,1,1000,0)',(did,))
        self.assertEqual(self.post('/receipt',fields).status_code,303)
        with app.connect() as c:self.assertTrue(c.execute("SELECT 1 FROM docs WHERE num='P-2025-00004'").fetchone())

    def test_surplus_requires_explicit_price(self):
        fields={'csrf':self.csrf,'day':'2025-11-01','warehouse':'Sklad','year':'2025','confirm':'yes','item0':1,'loc0':1,'qty0':'1','price0':''}
        self.assertIn('zadejte pořizovací cenu',self.post('/inventory',fields).text)
        with app.connect() as c:self.assertFalse(c.execute('SELECT 1 FROM operations').fetchone())
        self.assertEqual(self.post('/inventory',dict(fields,price0='0,00')).status_code,303)

    def test_csrf_dns_rebinding_and_inactive_session(self):
        bad=app.web.test_client()
        r=bad.post('/setup',data={'name':'intruder','password':'AttackPassword123'},base_url=self.base)
        self.assertIn('Obnovte přihlašovací formulář',r.text)
        self.assertEqual(self.client.get('/',base_url='http://attacker.example:8765').status_code,403)
        self.assertEqual(self.post('/items',{'csrf':self.csrf,'code':'X','name':'X','unit':'ks'},headers={'Origin':'https://attacker.example'}).status_code,403)
        with app.connect() as c:c.execute('INSERT INTO user_state(user,active) VALUES(1,0)')
        self.assertIn('Přihlášení',self.client.get('/',base_url=self.base).text)

    def test_manual_links_and_statistics_exports(self):
        for section in ('user','admin','technical','database'):
            r=self.client.get('/manual?section='+section,base_url=self.base)
            self.assertEqual(r.status_code,200)
            self.assertNotIn('Stránka není dostupná',r.text)
        self.post('/receipt',{'csrf':self.csrf,'day':'2025-01-01','partner':1,'item0':1,'loc0':1,'qty0':'10','price0':'100'})
        for path,signature in [('/statistics.xlsx?start=2025-01-01&end=2025-12-31',b'PK'),('/statistics.pdf?start=2025-01-01&end=2025-12-31',b'%PDF')]:
            self.assertTrue(self.client.get(path,base_url=self.base).data.startswith(signature))

    def test_worker_must_change_password_before_any_operation(self):
        self.post('/users',{'csrf':self.csrf,'name':'worker','password':'Temporary123','role':'worker'})
        worker=app.web.test_client(); csrf=self.token(worker.get('/',base_url=self.base).text)
        r=worker.post('/login',data={'csrf':csrf,'name':'worker','password':'Temporary123'},base_url=self.base,follow_redirects=True)
        self.assertIn('Moje heslo',r.text); csrf=self.token(r.text)
        worker.post('/receipt',data={'csrf':csrf,'day':'2025-01-01','partner':1,'item0':1,'loc0':1,'qty0':'1','price0':'100'},base_url=self.base)
        with app.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],0)
        worker.post('/password',data={'csrf':csrf,'old':'Temporary123','password':'Permanent123'},base_url=self.base)
        csrf=self.token(worker.get('/',base_url=self.base).text)
        r=worker.post('/login',data={'csrf':csrf,'name':'worker','password':'Permanent123'},base_url=self.base,follow_redirects=True)
        self.assertIn('Přehled skladu',r.text)
        csrf=self.token(r.text)
        self.assertEqual(worker.post('/backup-api/start',json={'size':1000},headers={'X-CSRF-Token':csrf},base_url=self.base).status_code,400)
