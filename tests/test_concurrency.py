import concurrent.futures
import http.cookiejar
import re
import secrets
import tempfile
import unittest
import urllib.request
import urllib.parse
from pathlib import Path
import app
from support import LocalServer


class Concurrency(unittest.TestCase):
    def test_twenty_simultaneous_receipts_have_unique_numbers_and_full_stock(self):
        old,port=app.DB,app.PORT
        try:
            with tempfile.TemporaryDirectory() as td:
                app.DB=Path(td)/'db'; app.init(); app.SESS.clear(); app.ATTEMPTS.clear()
                with app.connect() as c:
                    salt=secrets.token_hex(16)
                    c.execute('INSERT INTO users VALUES(1,?,?,?,?)',('a',salt,app.password('TestPassword123',salt),'admin'))
                    c.execute("INSERT INTO items VALUES(1,'A','Materiál','ks')")
                    c.execute("INSERT INTO locations VALUES(1,'Sklad','R','P')")
                    c.execute("INSERT INTO partners VALUES(1,'Dodavatel','D')")
                server=LocalServer(app.web); app.PORT=server.port; server.start()
                base=f'http://127.0.0.1:{app.PORT}'; jar=http.cookiejar.CookieJar(); client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
                try:
                    with client.open(base) as r:csrf=re.search('name="csrf" value="([^"]+)',r.read().decode())[1]
                    with client.open(base+'/login',data=urllib.parse.urlencode(dict(name='a',password='TestPassword123',csrf=csrf)).encode()) as r:
                        csrf=re.search('name="csrf" value="([^"]+)',r.read().decode())[1]
                    sid=next(cookie.value for cookie in jar if cookie.name=='sid')
                    def save(n):
                        data=urllib.parse.urlencode(dict(csrf=csrf,day='2025-01-01',partner=1,item0=1,loc0=1,qty0='1',price0='100')).encode()
                        with urllib.request.urlopen(urllib.request.Request(base+'/receipt',data=data,headers={'Cookie':'sid='+sid}),timeout=30) as r:
                            self.assertIn('Data byla úspěšně uložena',r.read().decode())
                    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:list(executor.map(save,range(20)))
                    with app.connect() as c:
                        self.assertEqual(c.execute('SELECT COUNT(DISTINCT num) FROM docs').fetchone()[0],20)
                        self.assertEqual(app.replay(c)[0][(1,1)],(20000,2_000_000_000))
                        self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
                finally:server.close()
        finally:app.DB=old; app.PORT=port; app.SESS.clear()
