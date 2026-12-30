"""Per-data-directory process ownership and desktop startup errors."""
import os
import sys
from pathlib import Path
from contextlib import contextmanager


def instance_directory(folder, executable):
    """Parallel CLEAN installations have distinct executable names and data roots."""
    import re
    match=re.fullmatch(r'SKLAD-CLEAN-([1-9][0-9]*)',executable.stem,re.IGNORECASE)
    if match:
        return folder.with_name(folder.name+'-'+match[1])
    return folder


def prepare_upgrade(db, destination=None):
    """Installer preflight. Never run schema changes on the original database."""
    import shutil
    import tempfile
    from contextlib import closing
    import backups, schema_updates
    try:
        with InstanceLock(db.parent):
            if not db.is_file() or (db.parent/'.restore-journal.json').exists():
                return 2
            with closing(backups.readonly(db)) as source:
                if source.execute('PRAGMA user_version').fetchone()[0] > schema_updates.VERSION:
                    return 3
                source.execute('SELECT id,name,salt,hash,role FROM users LIMIT 0')
                source.execute('SELECT id,code,name,unit FROM items LIMIT 0')
                source.execute('SELECT id,doc,item,location,qty,price FROM lines LIMIT 0')
                source.execute('SELECT id,num,kind,day,partner,user FROM docs LIMIT 0')
            backups.space(db.parent,2*db.stat().st_size)
            original=backups.snapshot(db,db.parent/'pred-aktualizaci')
            backups.verify_snapshot(original)
            if destination is not None:
                destination.parent.mkdir(exist_ok=False)
            with tempfile.TemporaryDirectory(dir=destination.parent if destination else db.parent) as tmp:
                probe=Path(tmp)/'test.db'
                shutil.copyfile(original,probe)
                schema_updates.upgrade(probe,snapshot=False)
                with closing(backups.readonly(probe)) as c:
                    if not c.execute('SELECT 1 FROM users LIMIT 1').fetchone():
                        # A fresh installation can exist before the first administrator is set up.
                        if c.execute('SELECT 1 FROM docs LIMIT 1').fetchone(): return 2
                        populated=False
                    else:
                        populated=True
                if populated: backups.validate_database(probe)
                if destination is not None:
                    os.link(probe,destination)
        return 0
    except RuntimeError:
        return 4
    except Exception:
        return 2


@contextmanager
def desktop_launcher(folder):
    """A second Windows shortcut click asks the original process to open its own URL."""
    import ctypes
    import hashlib
    import threading
    from ctypes import wintypes

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateEventW.restype = wintypes.HANDLE
    kernel.SetEvent.argtypes = kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    key = hashlib.sha256(os.fsencode(os.path.normcase(folder.resolve()))).hexdigest()
    event = kernel.CreateEventW(None, False, False, 'Local\\SKLAD-open-' + key)
    if not event:
        raise ctypes.WinError(ctypes.get_last_error())
    listener = None
    stop = threading.Event()
    try:
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            kernel.SetEvent(event)
            yield None
            return

        def launch(url):
            nonlocal listener
            def reopen():
                while kernel.WaitForSingleObject(event, 0xffffffff) == 0 and not stop.is_set():
                    os.startfile(url)
            os.startfile(url)
            listener = threading.Thread(target=reopen, daemon=True)
            listener.start()
        yield launch
    finally:
        if listener:
            stop.set()
            kernel.SetEvent(event)
            listener.join()
        kernel.CloseHandle(event)


def local_server(web, port, fallback):
    import socket
    from waitress import create_server
    # Keep the socket bound between selecting the port and starting Waitress.
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if os.name == 'nt':
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(('127.0.0.1', port))
        except OSError:
            if not fallback:
                raise
            sock.bind(('127.0.0.1', 0))
        return create_server(web, sockets=[sock], threads=4, max_request_body_size=8_000_000)
    except Exception:
        sock.close()
        raise


class InstanceLock:
    def __init__(self,folder):
        self.folder=Path(folder); self.file=None
    def __enter__(self):
        self.folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.file=(self.folder/'.instance.lock').open('a+b')
        os.chmod(self.file.name,0o600)
        self.file.seek(0)
        if self.file.read(1)==b'':self.file.write(b'0'); self.file.flush()
        self.file.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as e:
            self.file.close(); self.file=None
            raise RuntimeError('Tuto databázi již používá jiná spuštěná instance SKLAD.') from e
        return self
    def __exit__(self,*args):
        if self.file:
            if os.name=='nt':
                import msvcrt
                self.file.seek(0); msvcrt.locking(self.file.fileno(),msvcrt.LK_UNLCK,1)
            self.file.close(); self.file=None


def startup_error(folder,error):
    import traceback
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    (folder/'startup-error.log').write_text(traceback.format_exc(),encoding='utf-8')
    if not getattr(sys,'frozen',False):return
    message='SKLAD nelze spustit. Zkontrolujte, zda již neběží, a protokol startup-error.log v datové složce.'
    if os.name=='nt':
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,message,'SKLAD',0x10)
    elif sys.platform=='darwin' and not os.environ.get('SKLAD_NO_BROWSER'):
        import subprocess
        subprocess.run(['osascript','-e','display dialog "'+message+'" buttons {"OK"} with icon stop'],check=False)
