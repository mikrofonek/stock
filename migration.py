import os, sqlite3, tempfile
from pathlib import Path
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
import base64
from fifo import replay
MAGIC=b'SKLAD07\0'
def cipher(password,salt):
    if len(password)<8: raise ValueError('Heslo zálohy musí mít alespoň 8 znaků.')
    return Fernet(base64.urlsafe_b64encode(Scrypt(salt=salt,length=32,n=2**15,r=8,p=1).derive(password.encode())))
def encrypt(data,password):
    salt=os.urandom(16); return MAGIC+salt+cipher(password,salt).encrypt(data)
def restore(db,data,password):
    """Compatibility reader for bounded legacy 0.7 exports; new files stream."""
    import io
    import backups
    db=Path(db)
    if data.startswith(backups.MAGIC):
        return backups.restore_stream(db,io.BytesIO(data),len(data),password)
    if len(data)>8_000_000 or not data.startswith(MAGIC): raise ValueError('Neplatný formát zálohy.')
    try: raw=cipher(password,data[8:24]).decrypt(data[24:])
    except Exception as e: raise ValueError('Nesprávné heslo nebo poškozená záloha.') from e
    backups.space(db.parent,len(raw)+(db.stat().st_size if db.exists() else 0))
    stream,tmp=backups.temporary(db.parent,'.restore-')
    try:
        with stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        backups.install_staged(db,tmp)
    finally: tmp.unlink(missing_ok=True)
