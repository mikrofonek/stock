import unittest
import app
import test_features


class UserAdmin(unittest.TestCase):
    setUp=test_features.Features.setUp
    tearDown=test_features.Features.tearDown
    post=test_features.Features.post
    token=test_features.Features.token

    def test_worker_receipt_browser(self):
        from playwright.sync_api import sync_playwright
        from support import LocalServer
        with app.connect() as c:
            c.execute("UPDATE users SET name='skladnik',role='worker' WHERE id=1")
            c.executemany("INSERT INTO items VALUES(?,?,?,'ks')",[(i,f'B{i}',f'Díl {i}') for i in range(2,51)])
        old=app.PORT
        server=LocalServer(app.web).start()
        app.PORT=server.port
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                for width in (1440,390):
                    page=browser.new_page(viewport=dict(width=width,height=844))
                    page.set_default_timeout(7000)
                    page.goto(f'http://127.0.0.1:{app.PORT}/')
                    page.locator('[name=name]').fill('skladnik')
                    page.locator('[name=password]').fill('TestPassword123')
                    page.locator('form[action="/login"] button').click()
                    page.locator('.tile-receipt').click()
                    form=page.locator('form[action="/receipt"]')
                    for field in ('partner','item0','loc0'):
                        form.locator(f'[name={field}]').select_option('1')
                    for field,value in [('qty0','3'),('price0','2,50'),('reference','PO-'+str(width))]:
                        form.locator(f'[name={field}]').fill(value)
                    self.assertIn('7,50',form.locator('#receipt-total').inner_text())
                    form.locator('[name=qty0]').press('Enter')
                    self.assertTrue(form.locator('[name=price0]').evaluate('e=>e===document.activeElement'))
                    form.locator('[name=price0]').press('Enter')
                    self.assertEqual(form.locator('fieldset').count(),2)
                    form.locator('.remove-line').last.click()
                    self.assertEqual(form.locator('[name=price0]').input_value(),'2,50')
                    for _ in range(5):form.locator('#add-ten').click()
                    self.assertEqual(form.locator('fieldset').count(),51)
                    form.evaluate("""f=>{
                        for(let i=1;i<50;i++){
                            f.elements['item'+i].value=String(i+1)
                            f.elements['loc'+i].value='1'
                            f.elements['qty'+i].value='2'
                            f.elements['price'+i].value=String(i)
                        }
                    }""")
                    form.locator('[name=price49]').fill('-1')
                    form.locator('#preview').click()
                    self.assertIn('Položka 50',form.locator('.row-error').inner_text())
                    form.locator('[name=price49]').fill('49')
                    form.locator('#preview').click()
                    page.locator('#document-preview table').wait_for()
                    self.assertIn('PO-'+str(width),page.locator('#document-preview').inner_text())
                    form.get_by_role('button',name='Uložit',exact=True).click()
                    page.wait_for_url('**/docs?saved=1')
                    page.reload()
                    self.assertIn('PO-'+str(width),page.locator('main').inner_text())
                    page.close()
                browser.close()
            with app.connect() as c:
                self.assertEqual(app.replay(c)[0][1,1],(6000,15000000))
                self.assertEqual(c.execute('SELECT COUNT(*) FROM docs').fetchone()[0],2)
                self.assertEqual(c.execute('SELECT COUNT(*) FROM lines').fetchone()[0],100)
                self.assertEqual(app.replay(c)[0][50,1],(4000,196000000))
        finally:
            server.close()
            app.PORT=old

    def test_delivery_atomic(self):
        data=dict(csrf=self.csrf,day='2025-01-01',partner=1,reference='PO-50')
        for i in range(50):
            data.update({f'item{i}':1,f'loc{i}':1,f'qty{i}':'2',f'price{i}':str(i)})
        data['price49']='-1'
        self.assertIn('Položka 50',self.post('/receipt',data).text)
        with app.connect() as c:
            for table in ('docs','lines','document_refs'):
                self.assertEqual(c.execute('SELECT COUNT(*) FROM '+table).fetchone()[0],0)

    def test_references_and_prices(self):
        data=dict(csrf=self.csrf,day='2025-01-01',item0=1,loc0=1,qty0='4')
        for price in ['2','4']:
            self.assertEqual(self.post('/receipt',dict(data,price0=price,partner=1,reference='PO-123')).status_code,303)
        html=self.client.get('/',base_url=self.base).text
        self.assertIn('3,000 Kč',html)
        self.assertIn('4 Kč',html)
        for _ in range(2):
            self.assertEqual(self.post('/issue',dict(data,partner=2,qty0='1',reference='OP-12')).status_code,303)
        body=self.client.get('/docs?reference=op-12',base_url=self.base).text
        self.assertEqual(body.count('Oprava / protokol: OP-12'),2)
        self.assertNotIn('PO-123',body)
        self.assertIn('Objednávka: PO-123',self.client.get('/docs?reference=PO',base_url=self.base).text)

    def test_codes(self):
        from stock_view import sort_key
        codes=['Z','B','10','2','A10','A2','A']
        self.assertEqual(sorted(codes,key=lambda x:sort_key(dict(code=x,name=x),'code')),
                         ['2','10','A','A2','A10','B','Z'])

    def test_personal_shortcuts(self):
        from playwright.sync_api import sync_playwright
        from support import LocalServer
        with app.connect() as c:
            c.execute("INSERT INTO users SELECT 2,'skladnik',salt,hash,'worker' FROM users WHERE id=1")
        old=app.PORT
        server=LocalServer(app.web).start()
        app.PORT=server.port
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                p=browser.new_page(viewport=dict(width=390,height=844))
                p.set_default_timeout(6000)
                p.goto(f'http://127.0.0.1:{app.PORT}/')
                for user,expected in [('admin',0),('skladnik',0),('admin',1)]:
                    p.locator('[name=name]').fill(user)
                    p.locator('[name=password]').fill('TestPassword123')
                    p.locator('form[action="/login"] button').click()
                    p.locator('#pinned a').first.wait_for()
                    self.assertEqual(p.locator('#app-menu [href="/users"]').count(),int(user=='admin'))
                    shortcut=p.locator('#pinned [href="/partners"]')
                    self.assertEqual(shortcut.count(),expected)
                    if user=='admin':
                        p.locator('#open-menu').click()
                        p.locator('#app-menu').get_by_text('Sklad',exact=True).click()
                        p.locator('#app-menu [href="/partners"] + button').click()
                        p.reload()
                        self.assertEqual(shortcut.count(),1-expected)
                    p.locator('.who summary').click()
                    p.locator('[form="logout-form"]').click()
                    p.locator('form[action="/login"]').wait_for()
                browser.close()
        finally:
            server.close()
            app.PORT=old

    def test_browser(self):
        from playwright.sync_api import sync_playwright
        from support import LocalServer
        old=app.PORT
        server=LocalServer(app.web)
        server.start()
        app.PORT=server.port
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                p=browser.new_page()
                p.set_default_timeout(6000)
                url=f'http://127.0.0.1:{app.PORT}'
                p.goto(url)
                p.locator('[name=name]').fill('admin')
                p.locator('[name=password]').fill('TestPassword123')
                p.locator('form[action="/login"] button').click()
                p.goto(url+'/users')
                p.locator('[data-open="new-user"]').click()
                form=p.locator('form[action="/users"]')
                form.locator('[name=name]').fill('Jana')
                form.locator('[name=password]').fill('Temporary123')
                form.locator('[name=role]').select_option('worker')
                form.locator('button[type=submit]').click()
                card=p.locator('#account-2')
                card.wait_for()
                for name in ['name','password','role']:
                    self.assertEqual(form.locator('[name='+name+']').input_value(),'')
                card.locator('[data-open="edit-2"]').click()
                self.assertEqual(card.locator('select[name=role]').input_value(),'worker')
                card.locator('[name=name]').fill('Jana Nová')
                card.locator('dialog[open] button[type=submit]').click()
                self.assertIn('Jana Nová',card.inner_text())
                p.locator('#user-search').fill('nova')
                self.assertEqual(p.locator('#account-list tbody tr:visible').count(),1)
                for active in ('0','1'):
                    card.locator('[data-open="state-2"]').click()
                    card.locator('dialog[open] button[type=submit]').click()
                    p.locator(f'#account-2[data-enabled="{active}"]').wait_for()
                    p.locator(f'[data-filter="{active}"]').click()
                    self.assertTrue(card.is_visible())
                browser.close()
        finally:
            server.close()
            app.PORT=old

    def test_account_actions(self):
        def save(path,**data):
            return self.post(path,dict(csrf=self.csrf,**data))
        def screen():
            return self.client.get('/users',base_url=self.base).text
        self.assertEqual(save('/users',name='Jan',role='worker',password='Temporary123').status_code,303)
        html=screen()
        self.assertIn('Jan · Skladník · Aktivní',html)
        self.assertNotIn('Temporary123',html)
        self.assertIn('name="name" type="text" value=""',html)
        self.assertIn('name="target" value="2"',html)
        self.assertEqual(save('/user-state',target=2,name='Eva',role='worker',active=1).status_code,303)
        self.assertIn('Eva · Skladník',screen())
        save('/user-state',target=2,name='admin',role='admin',active=1)
        self.assertIn('Eva · Skladník',screen())
        self.assertEqual(save('/reset-password',target=2,password='AnotherTemp123').status_code,303)
        with app.connect() as c:
            salt,digest,must=c.execute('SELECT salt,hash,must_change FROM users JOIN user_state ON user=id WHERE id=2').fetchone()
            self.assertEqual(digest,app.password('AnotherTemp123',salt))
            self.assertTrue(must)
        save('/user-state',target=2,name='Eva',role='worker',active=0)
        self.assertIn('Eva · Skladník · Přístup odebrán',screen())
        save('/user-state',target=1,name='Jiný',role='worker',active=0)
        self.assertIn('admin · Administrátor · Aktivní',screen())
