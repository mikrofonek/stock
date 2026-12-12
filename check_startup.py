"""Read-only startup checks; no changes to warehouse data."""
import sys
from pathlib import Path
from importlib.metadata import version

def main():
    try:
        if sys.version_info < (3, 11): raise RuntimeError('Python 3.11+')
        import openpyxl, reportlab, flask, waitress
        from cryptography.fernet import Fernet
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
        for name, low, high in [('openpyxl',(3,1),4),('reportlab',(4,0),5),('cryptography',(43,0),48),('flask',(3,1),4),('waitress',(3,0),4)]:
            v=version(name); parts=tuple(int(x) for x in v.split('.')[:2]); print(name,v)
            if parts<low or parts[0]>=high: raise RuntimeError('Nepodporovaná verze '+name)
        if '--dependencies' in sys.argv: return 0
        import app
        for name in ['schema.sql','static/style.css','static/theme.js','static/import.js','docs/USER_MANUAL.md']:
            if not (app.BASE/name).is_file(): raise RuntimeError('Chybí '+name)
        if app.DB.exists():
            import sqlite3
            with sqlite3.connect(app.DB.resolve().as_uri()+'?mode=ro',uri=True) as c:
                if c.execute('PRAGMA quick_check').fetchone()[0]!='ok': raise RuntimeError('Poškozená databáze')
        print('Kontrola spuštění: OK')
        return 0
    except Exception as e:
        print('Kontrola spuštění selhala:',e,file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
