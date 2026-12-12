"""Per-data-directory process ownership and desktop startup errors."""
import os
import sys
from pathlib import Path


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
