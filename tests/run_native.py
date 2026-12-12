"""Install from each DMG, run the bundled executable with no Python in PATH."""
import http.cookiejar
import json
import os
import platform
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import date
import urllib.request
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def main():
    (ROOT/'docs/qa').mkdir(parents=True,exist_ok=True)
    results=[]
    for variant in ('DEMO','CLEAN'):
        result={'variant':variant,'status':'FAIL','platform':platform.platform(),'python_in_path':False}
        with tempfile.TemporaryDirectory(prefix='sklad-native-') as td:
            root=Path(td); mount=root/'mount'; mount.mkdir(); installed=root/'Applications'/f'SKLAD-{variant}.app'
            dmg=ROOT/'release'/f'SKLAD-0.9-dev-{variant}-macOS-{platform.machine()}.dmg'
            subprocess.run(['hdiutil','attach','-nobrowse','-readonly','-mountpoint',str(mount),str(dmg)],check=True)
            try:shutil.copytree(mount/f'SKLAD-{variant}.app',installed,symlinks=True)
            finally:subprocess.run(['hdiutil','detach',str(mount)],check=True)
            executable=installed/'Contents/MacOS'/f'SKLAD-{variant}'
            result['source_sha256']=json.loads((installed/'Contents/Resources/distribution.json').read_text()).get('source_sha256','older-build')
            result['binary']=subprocess.check_output(['file',str(executable)],text=True).strip()
            with socket.socket() as sock:sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
            env=dict(os.environ,PATH='/usr/bin:/bin',SKLAD_DATA_DIR=str(root/'persistent-data'),SKLAD_PORT=str(port),SKLAD_NO_BROWSER='1')
            base=f'http://127.0.0.1:{port}'; client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            def get(path='/'):
                with client.open(base+path,timeout=10) as r:return r.read()
            def post(path,data):
                import urllib.parse
                if path in ('/setup','/login'):
                    data=dict(data,csrf=re.search('name="csrf" value="([^"]+)',get().decode())[1])
                with client.open(base+path,data=urllib.parse.urlencode(data).encode(),timeout=10) as r:return r.read().decode()
            log=(ROOT/'docs/qa'/f'native-{variant.lower()}.log').open('w')
            process=subprocess.Popen([str(executable)],env=env,stdout=log,stderr=log)
            try:
                deadline=time.monotonic()+30
                while True:
                    if process.poll() is not None:raise AssertionError('Native app exited early: '+str(process.returncode))
                    try:body=get().decode();break
                    except OSError:
                        if time.monotonic()>deadline:raise
                        time.sleep(.1)
                if variant=='CLEAN':
                    assert 'První spuštění' in body
                    post('/setup',{'name':'native-admin','password':'NativePassword123'})
                    name,pw='native-admin','NativePassword123'
                else:
                    assert 'Přihlášení' in body
                    name,pw='admin','DemoSklad2027!'
                body=post('/login',{'name':name,'password':pw}); assert 'Přehled skladu' in body
                for page in ['/receipt','/issue','/transfer','/inventory','/stock','/items','/analytics','/users','/backup','/excel','/manual']:
                    assert 'Stránka není dostupná' not in get(page).decode()
                assert get('/export.xlsx').startswith(b'PK')
                initial_cards=102 if variant=='DEMO' else 0
                with closing(sqlite3.connect(root/'persistent-data/sklad.db')) as c:
                    assert c.execute('SELECT COUNT(*) FROM items').fetchone()[0]==initial_cards
                if variant=='CLEAN':
                    csrf=re.search('name="csrf" value="([^"]+)',body)[1]
                    post('/items',dict(csrf=csrf,code='NATIVE-001',name='Nativní ověřovací materiál',unit='ks'))
                    post('/locations',dict(csrf=csrf,warehouse='Testovací sklad',rack='A',shelf='01'))
                    post('/partners',dict(csrf=csrf,name='Testovací dodavatel',kind='D'))
                    body=post('/receipt',dict(csrf=csrf,day=date.today().isoformat(),partner=1,item0=1,loc0=1,qty0='2',price0='100'))
                    assert 'Data byla úspěšně uložena' in body
                assert get('/pdf?id=1').startswith(b'%PDF')
                if variant=='DEMO':assert get('/operation-pdf?id=1').startswith(b'%PDF')
                with closing(sqlite3.connect(root/'persistent-data/sklad.db')) as c:
                    count=c.execute('SELECT COUNT(*) FROM items').fetchone()[0]
                    assert count==(102 if variant=='DEMO' else 1)
                    assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
                result.update(status='PASS',initial_cards=initial_cards,cards_after_test=count,clean_install_from_dmg=True,pdf_export=True,xlsx_export=True)
            finally:
                process.terminate(); process.wait(timeout=15); log.close()
            shutil.rmtree(installed)
            assert (root/'persistent-data/sklad.db').is_file()
            result['data_survived_uninstall']=True
        results.append(result)
    (ROOT/'docs/qa/native-macos.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    print(json.dumps(results,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
