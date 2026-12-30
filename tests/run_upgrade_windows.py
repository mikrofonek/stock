"""Test both setup decisions against an isolated synthetic predecessor."""
from pathlib import Path
import tempfile, subprocess, sys, os, shutil, secrets
from contextlib import closing
import sqlite3

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import app

def main():
    compiler=shutil.which('ISCC') or Path(os.environ['LOCALAPPDATA'])/'Programs/Inno Setup 6/ISCC.exe'
    with tempfile.TemporaryDirectory(prefix='sklad-upgrade-') as td:
        root=Path(td)
        app.DB=root/'SKLAD-data/sklad.db'
        app.init()
        with app.connect() as c:
            salt=secrets.token_hex(16)
            c.execute('INSERT INTO users VALUES(1,?,?,?,?)',('tester',salt,app.password(secrets.token_hex(20),salt),'admin'))
            c.execute("INSERT INTO items VALUES(1,'A','Pokus','MJ')")
        original=app.DB.read_bytes()
        old=root/'Programs/SKLAD-CLEAN/SKLAD-CLEAN.exe'
        old.parent.mkdir(parents=True)
        old.write_bytes(b'original')
        script=(ROOT/'installer.iss').read_text('utf-8-sig')
        # Redirect all installation paths, disable shortcuts and isolate the uninstall key.
        script=script.replace('{localappdata}',td).replace('{userdesktop}',td).replace('{userprograms}',td)
        script=script.replace('AppId=SKLAD-', 'AppId='+root.name+'-').replace('OutputDir=release','OutputDir='+td)
        script=script.replace('[Setup]','[Setup]\nSourceDir='+str(ROOT))
        setup=root/'SKLAD-0.9.2-CLEAN-Windows-Setup.exe'
        env=dict(os.environ,SKLAD_DATA_DIR=str(app.DB.parent),SKLAD_NO_BROWSER='1')
        for answer in ('IDNO','IDYES'):
            path=root/'branch.iss'
            path.write_text(script.replace('MB_YESNOCANCEL, IDNO','MB_YESNOCANCEL, '+answer),'utf-8-sig')
            subprocess.run([compiler,'/Q',path],check=True)
            subprocess.run([setup,'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',f'/LOG={root}/setup.log'],check=True,env=env)
            target=root/'Programs/SKLAD-CLEAN-2'
            dest=root/'SKLAD-data-2/sklad.db'
            try:
                assert old.read_bytes()==b'original' and app.DB.read_bytes()==original
                assert (target/'SKLAD-CLEAN-2.exe').is_file(),list(old.parent.parent.iterdir())
                assert (target/'_internal/docs/SKLAD-Uzivatel.pdf').read_bytes()==(ROOT/'docs/SKLAD-Uzivatel.pdf').read_bytes()
                if answer=='IDYES':
                    assert dest.is_file()
                    with closing(sqlite3.connect(dest)) as c:
                        assert c.execute('SELECT code FROM items').fetchall()==[('A',)]
                        assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
                    assert list((app.DB.parent/'pred-aktualizaci').glob('*.db'))
                else:
                    assert not dest.exists()
            finally:
                subprocess.run([target/'unins000.exe','/VERYSILENT','/NORESTART'],check=True)
            assert old.read_bytes()==b'original' and app.DB.read_bytes()==original
            print(answer,'PASS',flush=True)

if __name__=='__main__':main()
