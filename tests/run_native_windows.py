"""Install both Inno packages on a Windows runner; report its actual OS.

A Windows Server runner is intentionally never reported as Windows 10/11.
Only generated synthetic data is used, outside the installation directory.
"""
import argparse
import hashlib
import http.cookiejar
import json
import os
import platform
import re
import socket
import sqlite3
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from contextlib import closing
from datetime import date
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    if os.name!='nt': raise RuntimeError('Tento test vyžaduje skutečný Windows systém.')
    import winreg
    parser=argparse.ArgumentParser()
    parser.add_argument('--variant',choices=['CLEAN','DEMO','both'],default='both')
    args=parser.parse_args()
    results=[]
    for variant in (('DEMO','CLEAN') if args.variant=='both' else [args.variant]):
        # Do not let a temporary test reuse a real Inno Setup installation.
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,rf'Software\Microsoft\Windows\CurrentVersion\Uninstall\SKLAD-{variant}_is1'):
                raise RuntimeError(f'SKLAD {variant} je již nainstalovaný.')
        except FileNotFoundError:
            pass
        result={'variant':variant,'status':'FAIL','platform':platform.platform(),'windows_10_11_certified':False}
        with tempfile.TemporaryDirectory(prefix='sklad-native-') as td:
            root=Path(td); installed=root/'Program'; data=root/'persistent-data'
            setup=ROOT/'release'/f'SKLAD-0.9.2-{variant}-Windows-Setup.exe'
            if variant=='CLEAN':
                with zipfile.ZipFile(setup.parent/'SKLAD-Windows-10-x64.zip') as archive:
                    assert set(archive.namelist())=={setup.name,'CTETE.txt','SHA256.txt'}
                    assert archive.testzip() is None
                    setup=Path(archive.extract(setup.name,root))
                    result['setup_sha256']=hashlib.sha256(setup.read_bytes()).hexdigest()
                    assert result['setup_sha256']==archive.read('SHA256.txt').decode().split()[0]
            install=[str(setup),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',f'/DIR={installed}',f'/LOG={root / "install.log"}']
            subprocess.run(install,check=True,timeout=120)
            executable=installed/f'SKLAD-{variant}.exe'
            assert executable.is_file()
            metadata=json.loads((installed/'_internal/distribution.json').read_text('utf-8'))
            result['source_sha256']=metadata['source_sha256']
            with socket.socket() as sock:
                sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
            env=dict(os.environ,PATH=str(Path(os.environ['WINDIR'])/'System32'),SKLAD_DATA_DIR=str(data),SKLAD_PORT=str(port),SKLAD_NO_BROWSER='1')
            env.pop('PYTHONHOME',None); env.pop('PYTHONPATH',None)
            base=f'http://127.0.0.1:{port}'; client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            def get(path='/'):
                with client.open(base+path,timeout=30) as r:return r.read()
            def post(path,fields):
                if path in ('/setup','/login'):
                    fields=dict(fields,csrf=re.search('name="csrf" value="([^"]+)',get().decode())[1])
                with client.open(base+path,data=urllib.parse.urlencode(fields).encode(),timeout=30) as r:return r.read().decode()
            process=subprocess.Popen([str(executable)],env=env)
            try:
                deadline=time.monotonic()+60
                while True:
                    if process.poll() is not None:raise AssertionError('Zabalená aplikace skončila před spuštěním serveru.')
                    try:body=get().decode();break
                    except OSError:
                        if time.monotonic()>deadline:raise
                        time.sleep(.2)
                initial=102 if variant=='DEMO' else 0
                with closing(sqlite3.connect(data/'sklad.db')) as c:assert c.execute('SELECT COUNT(*) FROM items').fetchone()[0]==initial
                if variant=='CLEAN':
                    assert 'První spuštění' in body
                    post('/setup',{'name':'native-admin','password':'SyntheticNative123!'})
                    body=post('/login',{'name':'native-admin','password':'SyntheticNative123!'})
                else:body=post('/login',{'name':'admin','password':'DemoSklad2027!'})
                assert 'Přehled skladu' in body
                csrf=re.search('name="csrf" value="([^"]+)',body)[1]
                for page in ['/receipt','/issue','/transfer','/inventory','/stock','/items','/analytics','/users','/backup','/excel','/manual']:
                    assert 'Stránka není dostupná' not in get(page).decode()
                if variant=='CLEAN':
                    post('/items',dict(csrf=csrf,code='NATIVE-001',name='Syntetický materiál',unit='ks'))
                    post('/locations',dict(csrf=csrf,warehouse='Testovací sklad',rack='A',shelf='01'))
                    post('/partners',dict(csrf=csrf,name='Testovací dodavatel',kind='D'))
                    body=post('/receipt',dict(csrf=csrf,day=date.today().isoformat(),partner=1,item0=1,loc0=1,qty0='2',price0='100'))
                    assert 'Data byla úspěšně uložena' in body
                assert get('/export.xlsx').startswith(b'PK')
                assert get('/pdf?id=1').startswith(b'%PDF')
                with closing(sqlite3.connect(data/'sklad.db')) as c:assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
                result.update(status='PASS',initial_cards=initial,pdf_export=True,xlsx_export=True,python_in_path=False)
            finally:
                process.terminate(); process.wait(timeout=30)
            uninstall=[str(installed/'unins000.exe'),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART']
            subprocess.run(uninstall,check=True,timeout=120)
            assert not executable.exists()
            assert (data/'sklad.db').is_file()
            result['data_survived_uninstall']=True
            if variant=='CLEAN':
                subprocess.run(install,check=True,timeout=120)
                process=subprocess.Popen([str(executable)],env=env)
                try:
                    client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
                    deadline=time.monotonic()+60
                    while True:
                        try:body=get().decode();break
                        except OSError:
                            if time.monotonic()>deadline or process.poll() is not None:raise
                            time.sleep(.2)
                    assert 'První spuštění' not in body
                    assert 'Přehled skladu' in post('/login',{'name':'native-admin','password':'SyntheticNative123!'})
                    assert 'NATIVE-001' in get('/items').decode()
                    assert get('/pdf?id=1').startswith(b'%PDF')
                    result['reinstall_preserved_login_card_receipt']=True
                finally:
                    process.terminate(); process.wait(timeout=30)
                    subprocess.run(uninstall,check=True,timeout=120)
        results.append(result)
    folder=ROOT/'docs/qa'; folder.mkdir(parents=True,exist_ok=True)
    (folder/'native-windows.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(results,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
