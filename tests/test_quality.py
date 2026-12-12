import unittest, tempfile, threading, time, urllib.request, urllib.error, urllib.parse, http.cookiejar, re, os
from pathlib import Path
import app
from support import LocalServer
class Quality(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory(); cls.old=app.DB; app.DB=Path(cls.tmp.name)/'test.db'; app.init(); app.SESS.clear(); app.ATTEMPTS.clear(); cls.old_port=app.PORT; cls.server=LocalServer(app.web); app.PORT=cls.server.port; cls.url=f'http://127.0.0.1:{app.PORT}'; cls.server.start()
 @classmethod
 def tearDownClass(cls):
  cls.server.close(); app.DB=cls.old; app.PORT=cls.old_port; cls.tmp.cleanup()
 def client(self): return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def req(self,c,path='/',data=None,headers=None):
  if data is not None and path in ('/setup','/login'):
   body,_=self.req(c); data=dict(data,csrf=re.search('name="csrf" value="([^"]+)',body)[1])

  try: r=c.open(urllib.request.Request(self.url+path, None if data is None else urllib.parse.urlencode(data).encode(),headers or {}))
  except urllib.error.HTTPError as error: r=error
  with r: return r.read().decode(),r.headers
 def test_01_gui(self):
  try: from playwright.sync_api import sync_playwright
  except ImportError: self.skipTest('Playwright není instalován')
  with sync_playwright() as p:
   try: browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox'])
   except Exception as e: self.skipTest(str(e))
   page=browser.new_page(viewport={'width':1440,'height':900});
   try: page.goto(self.url);
   except Exception as e:
    browser.close(); self.skipTest(str(e))
   try:
    page.get_by_role('heading',name='První spuštění – založení administrátora').wait_for()
    page.locator('form[action="/setup"] [name=name]').fill('admin')
    page.locator('form[action="/setup"] [name=password]').fill('TestPassword123')
    page.locator('form[action="/setup"] button').click()
    page.get_by_role('heading',name='Přihlášení',exact=True).wait_for()
    page.locator('form[action="/login"] [name=name]').fill('admin')
    page.locator('form[action="/login"] [name=password]').fill('TestPassword123')
    page.locator('form[action="/login"] button').click()
    page.get_by_role('heading',name='Přehled skladu').wait_for()
    page.screenshot(path='docs/dashboard-light.png')
    page.locator('#theme').click()
    self.assertEqual(page.locator('html').get_attribute('data-theme'),'dark')
    page.reload()
    self.assertEqual(page.locator('html').get_attribute('data-theme'),'dark')
    page.screenshot(path='docs/dashboard-dark.png')
    page.get_by_role('link',name='Příjemka',exact=True).click()
    page.get_by_role('heading',name='Příjemka',exact=True).wait_for()
    page.get_by_role('button',name='Odhlásit se').click()
    page.get_by_role('heading',name='Přihlášení',exact=True).wait_for()
   except Exception:
    page.screenshot(path='docs/qa/quality-failure.png',full_page=True)
    Path('docs/qa/quality-failure.html').write_text(page.content())
    raise
   finally: browser.close()
 def test_02_security_regression(self):
  c=self.client();
  with app.connect() as db: exists=db.execute('SELECT 1 FROM users').fetchone()
  if not exists: self.req(c,'/setup',{'name':'admin','password':'TestPassword123'})
  self.assertIn('Přihlášení',self.req(c,'/users')[0]); self.req(c,'/login',{'name':'admin','password':'TestPassword123'}); body,h=self.req(c); self.assertIn('frame-ancestors',h['Content-Security-Policy']); csrf=re.search('name="csrf" value="([^"]+)',body)[1]; self.req(c,'/items',{'code':'A','name':'<script>alert(1)</script>','unit':'ks','csrf':csrf}); self.assertIn('&lt;script&gt;',self.req(c,'/items')[0]); self.req(c,'/items',{'code':'BAD','name':'bad','unit':'ks'}); self.req(c,'/items',{'code':'BAD2','name':'bad','unit':'ks','csrf':csrf},{'Origin':'https://evil.example'}); self.req(c,'/users',{'name':'worker','password':'WorkerPassword123','csrf':csrf}); w=self.client(); self.req(w,'/login',{'name':'worker','password':'WorkerPassword123'}); wb=self.req(w)[0]; wc=re.search('name="csrf" value="([^"]+)',wb)[1]; self.req(w,'/users',{'name':'intruder','password':'WorkerPassword123','csrf':wc});
  with app.connect() as db:
   self.assertEqual(db.execute('SELECT count(*) FROM items').fetchone()[0],1); self.assertEqual(db.execute('SELECT count(*) FROM users').fetchone()[0],2)
  for path,fields in [('/locations',{'warehouse':'S','rack':'R','shelf':'P'}),('/partners',{'name':'D','kind':'D'}),('/partners',{'name':'O','kind':'O'})]: self.req(c,path,dict(fields,csrf=csrf))
  base={'csrf':csrf,'day':'2026-01-01','item0':'1','loc0':'1','qty0':'10','partner':'1','price0':'100'}; self.req(c,'/receipt',base); self.req(c,'/issue',dict(base,partner='2',qty0='11',price0='')); self.req(c,'/issue',dict(base,partner='2',qty0='3',price0='')); self.assertIn('700,00 Kč',self.req(c,'/stock')[0]);
  with app.connect() as db: self.assertEqual(db.execute('SELECT count(*) FROM docs').fetchone()[0],2)
  self.req(c,'/logout',{'csrf':csrf}); self.assertIn('Přihlášení',self.req(c)[0])
 def test_03_performance(self):
  with app.connect() as db:
   db.execute('BEGIN'); start=time.perf_counter()
   for i in range(100000):
    k='P' if i%2==0 else 'V'; d=db.execute('INSERT INTO docs(num,kind,day,partner,user) VALUES(?,?,?,?,1)',('BENCH'+str(i),k,'2026-02-01',1 if k=='P' else 2)).lastrowid; db.execute('INSERT INTO lines(doc,item,location,qty,price) VALUES(?,1,1,1000,1000)',(d,))
   t=time.perf_counter(); stock,_=app.replay(db); elapsed=time.perf_counter()-t; print(f'PERF 100000 pohybů: FIFO {elapsed:.4f} s; příprava {t-start:.4f} s'); self.assertLess(elapsed,3); self.assertEqual(stock[(1,1)][0],7000); db.rollback()
if __name__=='__main__': unittest.main()
