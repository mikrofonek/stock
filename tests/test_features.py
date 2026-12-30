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
        data=self.book({'Pohyby':[['import-1','P','2025-01-01','Dodavatel','A',1,'10','100',''],['import-2','P','2025-01-01','Dodavatel','A',1,'5','200','']]})
        with app.connect() as c:
            parsed,errors=workbooks.preview(c,data,1); self.assertEqual(errors,[])
            self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],0)
            workbooks.apply(c,parsed,1)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],2)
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

    def test_fifo_preview_history_and_pdf(self):
        from pypdf import PdfReader
        line=dict(csrf=self.csrf,partner=1,item0=1,loc0=1,qty0='5')
        for day,price in [('2025-01-01','100'),('2025-01-02','120')]:
            receipt=dict(line,day=day,price0=price)
            self.assertIn('Číslo dílu',self.post('/receipt-preview',receipt).text)
            self.assertEqual(self.post('/receipt',receipt).status_code,303)
        issue=dict(line,partner=2,day='2025-01-03',qty0='10',price0='999')
        preview=self.post('/issue-preview',issue)
        self.assertEqual(preview.headers['X-Sklad-Preview'],'1')
        self.assertEqual(self.post('/issue-preview',dict(issue,qty0='11')).status_code,400)
        with app.connect() as c:
            self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],2)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM lines').fetchone()[0],2)
            self.assertEqual(app.replay(c)[0][(1,1)][0],10000)
        self.assertEqual(self.post('/issue',issue).status_code,303)
        history=self.client.get('/docs',base_url=self.base).text.split('</section>')[0]
        for html in (preview.text,history):
            self.assertIn('Odběratel',html)
            self.assertIn('1 100,00 Kč',html)
            for price,total,origin in [('100','500','00001'),('120','600','00002')]:
                self.assertIn(f'<td>5</td><td>ks</td><td>{price},00 Kč</td><td>{total},00 Kč</td><td>P-2025-{origin}</td>',html)
        def pdf(n):
            raw=self.client.get('/pdf?id='+str(n),base_url=self.base).data
            return ' '.join(PdfReader(io.BytesIO(raw)).pages[0].extract_text().split())
        receipt_pdf=pdf(1)
        self.assertIn('Příjemka P-2025-00001',receipt_pdf)
        self.assertIn('Partner: Dodavatel',receipt_pdf)
        self.assertIn('5 ks 100,00 Kč 500,00 Kč',receipt_pdf)
        issue_pdf=pdf(3)
        for s in ('Výdejka V-2025-00001','Datum pohybu: 2025-01-03','Partner: Odběratel',
                  'Číslo dílu','Název','1 100,00 Kč','5 ks 100,00 Kč 500,00 Kč','5 ks 120,00 Kč 600,00 Kč'):
            self.assertIn(s,issue_pdf)
        self.assertEqual(issue_pdf.count('A Ložisko'),2)

    def test_row_validation_reports_position_without_partial_save(self):
        fields=dict(csrf=self.csrf,day='2025-01-02',partner=1,
                    item0=1,loc0=1,qty0='1',price0='1')
        extra=dict(fields,item1=1,loc1=1,qty1='2',price1='-3')
        for url in ('/receipt','/receipt-preview'):
            self.assertIn('Položka 2',self.post(url,extra).text)
        for key,value,message in [('item0','','díl'),('loc0','999','umístění'),('qty0','2,1234','množství'),('price0','-1','cenu')]:
            with self.subTest(key=key):
                result=self.post('/receipt-preview',dict(fields,**{key:value}))
                self.assertEqual(result.status_code,400)
                self.assertIn('Položka 1',result.text)
                self.assertIn(message,result.text)
                self.assertIn('Položka 1',self.post('/receipt',dict(fields,**{key:value})).text)
        with app.connect() as c:
            self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],0)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM lines').fetchone()[0],0)

    def test_empty_warehouse_points_to_required_records(self):
        with app.connect() as c:
            for name in ('items','locations','partners'):
                c.execute('DELETE FROM '+name)
        for path,kind in [('/receipt','dodavatele'),('/issue','odběratele')]:
            body=self.client.get(path,base_url=self.base).text
            self.assertIn('Nejdřív založte díl',body)
            self.assertIn('Přidejte místo',body)
            self.assertIn('přidejte '+kind,body)

    def test_fifo_preview_preserves_thousandths_and_reprices_after_backdating(self):
        line=dict(csrf=self.csrf,partner=1,item0=1,loc0=1,qty0='1')
        self.post('/receipt',dict(line,day='2025-01-02',price0='12,345'))
        self.post('/issue',dict(line,partner=2,day='2025-01-03'))
        def latest():
            return self.client.get('/docs',base_url=self.base).text.split('</section>')[0]
        self.assertIn('12,345 Kč',latest())
        self.post('/receipt',dict(line,day='2025-01-01',price0='0',qty0='0,125'))
        self.assertIn('<td>0,125</td><td>ks</td><td>0,00 Kč</td>',latest())
        self.assertIn('<td>0,875</td><td>ks</td><td>12,345 Kč</td>',latest())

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

    def test_copy_upgrade_and_historical_export(self):
        import runtime, backups, sqlite3
        from contextlib import closing
        original=app.DB.read_bytes()
        dest=app.DB.parent/'new'/'sklad.db'
        self.assertEqual(runtime.prepare_upgrade(app.DB,dest),0)
        self.assertEqual(original,app.DB.read_bytes())
        with closing(sqlite3.connect(dest)) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM items').fetchone()[0],1)
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        self.assertNotEqual(runtime.prepare_upgrade(app.DB,dest),0)
        saved=next((app.DB.parent/'pred-aktualizaci').glob('*.db'))
        with app.connect() as c:
            c.execute("INSERT INTO items VALUES(2,'B','Test','ks')")
        form=dict(csrf=self.csrf,source='pred-aktualizaci/'+saved.name,password='Zaloha123')
        response=self.post('/portable-export',form)
        raw=response.data
        self.assertEqual(response.mimetype,'application/octet-stream')
        backups.restore_stream(dest,io.BytesIO(raw),len(raw),form['password'])
        with closing(sqlite3.connect(dest)) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM items').fetchone()[0],1)
        with app.connect() as c:
            self.assertEqual(c.execute('SELECT count(*) FROM items').fetchone()[0],2)
        self.assertIn('id="export"',self.client.get('/manual',base_url=self.base).text)
        saved.with_suffix('.json').write_text('{}')
        self.assertNotEqual(self.post('/portable-export',form).mimetype,'application/octet-stream')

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
        self.assertNotIn('Upravit kartu',worker.get('/item?id=1',base_url=self.base).text)
        worker.post('/item?id=1',data=dict(csrf=csrf,name='Zakázáno'),base_url=self.base)
        with app.connect() as c:self.assertEqual(c.execute('SELECT name FROM items WHERE id=1').fetchone()[0],'Ložisko')
        with worker.get('/manual',base_url=self.base) as pdf:
            self.assertEqual(pdf.mimetype,'application/pdf')
            self.assertTrue(pdf.data.startswith(b'%PDF'))
        for section in ('admin','technical','database'):
            self.assertEqual(worker.get('/manual?section='+section,base_url=self.base).status_code,403)
        self.assertEqual(worker.post('/backup-api/start',json={'size':1000},headers={'X-CSRF-Token':csrf},base_url=self.base).status_code,400)

    def test_edit_card(self):
        path='/item?id=1'
        def edit(name,**changes):
            return self.post(path,dict(csrf=self.csrf,name=name,**changes))
        self.assertIn('Upravit kartu',self.client.get(path,base_url=self.base).text)
        self.assertEqual(edit('Díl',unit='bal').status_code,303)
        self.assertEqual(self.post('/receipt',dict(csrf=self.csrf,day='2025-01-01',partner=1,item0=1,loc0=1,qty0='1',price0='5')).status_code,303)
        self.assertNotIn('name="unit"',self.client.get(path,base_url=self.base).text)
        self.assertIn('nelze změnit',edit('Chyba',unit='kg').text)
        self.assertEqual(edit('Opravený díl').status_code,303)
        with app.connect() as c:
            self.assertEqual(tuple(c.execute('SELECT code,name,unit FROM items').fetchone()),('A','Opravený díl','bal'))
            self.assertEqual(app.replay(c)[0][(1,1)],(1000,5000000))
            self.assertEqual(c.execute("SELECT COUNT(*) FROM admin_audit WHERE action LIKE 'Úprava karty %'").fetchone()[0],2)

    def test_excel_receipt_multiple_rows(self):
        row=['P1','P','2025-01-01','Dodavatel','A',1,'10','100','']
        data=self.book({'Karty':[['B','Pokus','ks']],'Pohyby':[row,row]})
        with app.connect() as c:
            parsed,errors=workbooks.preview(c,data,1)
            self.assertEqual(errors,[])
            self.assertEqual(c.execute('SELECT COUNT(*) FROM items').fetchone()[0],1)
            self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],0)

    def test_stock_filters_totals_and_fifo_scope(self):
        with app.connect() as c:
            c.execute("INSERT INTO locations VALUES(2,'Sklad','R','P2')")
            c.execute("INSERT INTO locations VALUES(3,'Dílna','A','P')")
            c.execute("INSERT INTO items VALUES(2,'A-02','Ložisko','kg')")
            for n,(item,loc,qty) in enumerate([(1,1,3),(1,2,7),(1,3,4),(2,1,2)],1):
                c.execute("INSERT INTO docs VALUES(?,?, 'P',?,1,1)",(n,'TEST'+str(n),'2025-01-0'+str(n)))
                c.execute("INSERT INTO lines VALUES(?,?,?,?,?,10000)",(n,n,item,loc,qty*1000))
        def find(**params):
            return self.client.get('/stock',query_string=params,base_url=self.base).text
        body=find(q='lozisKO')
        sheet=body.split('class="stock-sheet"')[1].split('</table>')[0]
        self.assertEqual(sheet.count('<th scope="col">'),7)
        self.assertEqual(sheet.count('<th scope="row">'),2)
        for s in ('Sklad / R / P2 · 7 ks','Dílna / A / P · 4 ks','10,000</td><td>140,00 Kč'):
            self.assertIn(s,sheet)
        for s in ('14 ks','2 kg','160,00 Kč','Počet druhů<strong>2','A-02'):
            self.assertIn(s,body)
        self.assertIn('10 ks',find(warehouse='Sklad',day='2025-01-02'))
        self.assertIn('3 ks',find(day='2025-01-01'))
        self.assertIn('2 kg',find(q='a02'))
        self.assertNotIn('14 ks',find(q='a02'))
        body=find(warehouse='Sklad',rack='R',shelf='P2')
        self.assertIn('<td>7 ks</td><td>—</td><td>—</td>',body)
        self.assertIn('7 ks',body)
        self.assertIn('100,00 Kč',body)
        self.assertNotIn('70,00 Kč',body)
        self.assertNotIn('A-02',body)
        self.assertIn('Nalezeno druhů: 0',find(q='není'))
        self.assertNotIn('<script>bad',find(q='<script>bad'))
        with app.connect() as c:
            c.execute("UPDATE lines SET price=12000 WHERE id=2")
        # 3 × 10 + 7 × 12 + 4 × 10 = 154. The unit price is weighted by quantity.
        self.assertIn('<td>14 ks</td><td>11,000</td><td>154,00 Kč</td>',find())
        self.assertIn('<td>10 ks</td><td>11,400</td><td>114,00 Kč</td>',find(day='2025-01-02'))

    def test_available_low_and_totals(self):
        with app.connect() as c:
            c.execute("INSERT INTO minimums VALUES(1,'Sklad',10000)")
        get=lambda url:self.client.get(url,base_url=self.base)
        self.assertIn('class="low-stock"',get('/').text)
        self.post('/receipt',dict(csrf=self.csrf,day='2025-01-02',partner=1,item0=1,loc0=1,qty0='10',price0='1'))
        self.post('/locations',dict(csrf=self.csrf,warehouse='Sklad',rack='R',shelf='P2'))
        self.post('/transfer',dict(csrf=self.csrf,day='2025-01-03',item0=1,loc0=1,target0=2,qty0='2,125'))
        self.assertNotIn('class="low-stock"',get('/').text)
        self.assertIn('Celkem na všech skladech <strong>10 ks',get('/item?id=1').text)
        self.assertEqual(get('/availability?day=2025-01-01&item=1').json['locations'],{})
        self.assertEqual(get('/availability?day=2025-01-03&item=1').json['locations'],{'1':'7875','2':'2125'})
        self.post('/issue',dict(csrf=self.csrf,day='2025-01-04',partner=2,item0=1,loc0=2,qty0='0,125'))
        self.assertIn('0,125 ks',get('/').text)

    def test_history_combined_filters(self):
        for day in ('01','02'):
            self.post('/receipt',dict(csrf=self.csrf,day='2025-01-'+day,partner=1,item0=1,loc0=1,qty0='10',price0='1'))
        with app.connect() as c:
            one,two=[r[0] for r in c.execute('SELECT num FROM docs ORDER BY id')]
        def search(**kwargs):
            return self.client.get('/docs',query_string=kwargs,base_url=self.base).text
        body=search(q='lozis',start='2025-01-02',end='2025-01-02')
        self.assertIn(two,body)
        self.assertNotIn(one,body)
        self.assertNotIn(two,search(number=one.lower()))
        self.assertIn('Žádný doklad',search(q='zzzz'))
        self.assertIn('Datum Od',search(start='2025-01-02',end='2025-01-01'))
        self.post('/locations',dict(csrf=self.csrf,warehouse='Sklad',rack='R',shelf='P2'))
        self.post('/transfer',dict(csrf=self.csrf,day='2025-01-03',item0=1,loc0=1,target0=2,qty0='1'))
        self.assertIn('/operation-pdf',search(q='lozis',number='T-',start='2025-01-03'))
        self.assertNotIn('/operation-pdf',search(q='zzzz'))

    def test_selected_stock_files(self):
        from pypdf import PdfReader
        self.post('/receipt',dict(csrf=self.csrf,day='2025-01-01',partner=1,item0=1,loc0=1,qty0='3,125',price0='10'))
        self.post('/items',dict(csrf=self.csrf,code='B',name='Nezařazený',unit='kg'))
        self.post('/receipt',dict(csrf=self.csrf,day='2025-01-01',partner=1,item0=2,loc0=1,qty0='5',price0='10'))
        def download(ext):
            r=self.client.get('/stock.'+ext,query_string=dict(q='lozis',day='2025-01-01',shelf='P'),base_url=self.base)
            return io.BytesIO(r.data)
        book=load_workbook(download('xlsx'))
        self.assertEqual([tuple(map(str,row)) for row in list(book['Podle dílu'].values)[1:]],[('A','Ložisko','3.125','ks')])
        self.assertEqual(book['Umístění'].max_row,2)
        self.assertEqual(str(book['Hodnota skladu']['D2'].value),'31.25')
        text=' '.join(page.extract_text() for page in PdfReader(download('pdf')).pages)
        self.assertIn('Ložisko',text)
        self.assertIn('31,25',text)
        self.assertNotIn('Nezařazený',text)
