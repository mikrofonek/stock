"""Windows-only enrollment. No secret is stored on the removable volume."""
from pathlib import Path
import ctypes
from ctypes import wintypes
import os,json,secrets,base64,re
from datetime import datetime
import backups


def protected(value,decode=False):
    if os.name!='nt': raise ValueError('Automatické USB zálohy jsou dostupné ve Windows.')
    class Blob(ctypes.Structure):
        _fields_=[('size',wintypes.DWORD),('ptr',ctypes.c_void_p)]
    buf=ctypes.create_string_buffer(value)
    inp=Blob(len(value),ctypes.addressof(buf))
    out=Blob()
    api=ctypes.windll.crypt32
    function=api.CryptUnprotectData if decode else api.CryptProtectData
    if not function(ctypes.byref(inp),None,None,None,None,1,ctypes.byref(out)):
        raise ValueError('Windows nemůže zpracovat heslo. Nastavte zálohu pod svým účtem znovu.')
    try: return ctypes.string_at(out.ptr,out.size)
    finally: ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.ptr))


def drives():
    result={}
    if os.name=='nt':
        kernel=ctypes.windll.kernel32
        for letter in 'DEFGHIJKLMNOPQRSTUVWXYZ':
            root=letter+':\\'
            if kernel.GetDriveTypeW(root)!=2: continue
            serial=wintypes.DWORD()
            if kernel.GetVolumeInformationW(root,None,0,ctypes.byref(serial),None,None,None,0):
                result[root]=serial.value
    return result


def atomic(path,data):
    temp=path.with_name('.'+secrets.token_hex(12)+'.tmp')
    try:
        with temp.open('x',encoding='utf8') as file:
            json.dump(data,file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp,path)
    finally:temp.unlink(missing_ok=True)


def setup(folder,root,password):
    volumes=drives()
    if root not in volumes: raise ValueError('Zvolte připojený výměnný disk.')
    backups.key(password,os.urandom(16))
    secret=base64.b64encode(protected(password.encode())).decode()
    config=folder/'usb.json'
    if config.exists():
        previous=json.loads(config.read_text('utf8'))
        if previous['serial']==volumes[root]:
            previous['secret']=secret
            atomic(config,previous)
            return
    marker=secrets.token_hex(16)
    dest=Path(root)/('SKLAD-'+marker)
    dest.mkdir()
    atomic(dest/'disk.json',marker)
    atomic(config,dict(serial=volumes[root],marker=marker,secret=secret,next=1))


def rotate(dest,snapshot,password,slot):
    if slot not in range(1,11): raise ValueError('Neplatné číslo zálohy.')
    target=dest/f'SKLAD-{slot:02}.sklad'
    # encrypt_file publishes only after write, flush and fsync of the temporary file.
    backups.encrypt_file(snapshot,target,password)
    return target.name


def run(folder,snapshot):
    config=folder/'usb.json'
    if not config.exists(): return
    cfg=json.loads(config.read_text('utf8'))
    marker=cfg['marker']
    if not re.fullmatch('[a-f0-9]{32}',marker):raise ValueError('Neplatné označení USB.')
    for root,serial in drives().items():
        if serial!=cfg['serial']:continue
        dest=Path(root)/('SKLAD-'+marker)
        if dest.is_symlink() or getattr(dest,'is_junction',lambda:False)():continue
        if not (dest/'disk.json').is_file() or json.loads((dest/'disk.json').read_text('utf8'))!=marker:continue
        password=protected(base64.b64decode(cfg['secret']),True).decode()
        file=rotate(dest,snapshot,password,cfg['next'])
        cfg.update(next=cfg['next']%10+1,last=datetime.now().strftime('%d. %m. %Y %H:%M'),file=file)
        atomic(config,cfg)
        return
    raise ValueError('Připojte označený USB disk. Místní záloha je uložená.')


def status(folder):
    from html import escape
    files=list((folder/'backups').glob('sklad-*.db'))
    last=max((f.stat().st_mtime for f in files if f.with_suffix('.json').is_file()),default=0)
    stamp=datetime.fromtimestamp(last).strftime('%d. %m. %Y %H:%M') if last else 'zatím žádná'
    msg='<p>Poslední místní záloha · '+stamp+'</p>'
    if datetime.now().timestamp()-last>7200:
        msg+='<p class="shortage">Chybí záloha z posledních dvou hodin. Otevřete Zálohy a vytvořte kopii.</p>'
    if (folder/'usb-error.txt').exists():
        msg+='<p class="shortage">'+escape((folder/'usb-error.txt').read_text('utf8'))+'</p>'
    return msg


def panel(folder,controller,u):
    from html import escape
    body='<h2>Kontrola dat</h2>'+status(folder)+controller.form('/integrity','<p>Kontrola SQLite, vazeb a FIFO může chvíli trvat.</p>',u).replace('>Uložit<','>Zkontrolovat databázi<')
    if os.name!='nt':return body
    body+='<h2>Automatická záloha na USB</h2><p>Pro tento účet Windows. Při hodinové záloze se vystřídá deset souborů .sklad. Heslo si poznamenejte mimo USB. Po změně hesla vyžadují starší soubory původní heslo.</p>'
    cfg=folder/'usb.json'
    if cfg.exists():
        conf=json.loads(cfg.read_text('utf8'))
        body+='<p>Složka SKLAD-'+escape(conf['marker'])+' · poslední zápis '+escape(conf.get('last','zatím žádný'))+' '+escape(conf.get('file',''))+'</p>'
        body+=controller.form('/usb-now','',u).replace('>Uložit<','>Zálohovat na USB nyní<')
        body+=controller.form('/usb-off','',u).replace('>Uložit<','>Vypnout automatické USB zálohy<')
    options=''.join('<option>'+escape(root)+'</option>' for root in drives())
    if options:
        body+=controller.form('/usb-setup','<label>Výměnný disk<select name="root" required><option value="">Vyberte</option>'+options+'</select></label><label>Heslo zálohy<input name="password" type="password" minlength="8" maxlength="1024" required></label>',u).replace('>Uložit<','>Nastavit a zálohovat<')
    else:body+='<p>Vložte výměnný USB disk a obnovte stránku.</p>'
    return body

