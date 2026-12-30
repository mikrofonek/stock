from html import escape as h
import io
import ledger

FIELDS={'category':'Kategorie','subcategory':'Podkategorie','maker':'Výrobce','machine':'Typ stroje','alias':'Alternativní katalogové číslo','barcode':'Čárový kód nebo obsah QR'}


def log(c,user,item,message):
    c.execute('INSERT INTO card_log(item,actor,message) VALUES(?,?,?)',(item,user,message))
    ledger.audit(c,user,message if message.startswith('Úprava karty ') else f'Karta {item} · {message}')


def update(c,u,item,f,files):
    if not c.execute('SELECT 1 FROM items WHERE id=?',(item,)).fetchone():
        raise ValueError('Karta neexistuje.')
    action=f.get('action')
    uid=u['id']
    if action=='fav':
        if f.get('value')=='1':
            c.execute('INSERT OR IGNORE INTO favourites VALUES(?,?)',(uid,item))
        else:
            c.execute('DELETE FROM favourites WHERE user=? AND item=?',(uid,item))
        return
    if action=='note':
        note=f.get('note','').strip()
        if not note or len(note)>1500: raise ValueError('Zadejte poznámku do 1500 znaků.')
        log(c,uid,item,'Poznámka · '+note)
        return
    ledger.admin(c,uid)
    if action=='photo':
        if f.get('remove'):
            c.execute('DELETE FROM photos WHERE item=?',(item,))
            log(c,uid,item,'Odstranění fotografie')
            return
        from PIL import Image,ImageOps
        try:
            with Image.open(files['photo'].stream,formats=['JPEG','PNG','WEBP']) as picture:
                if picture.width*picture.height>25_000_000: raise ValueError()
                picture.thumbnail((1200,1200))
                buf=io.BytesIO()
                ImageOps.exif_transpose(picture).convert('RGB').save(buf,'JPEG',quality=86)
        except (KeyError,ValueError,OSError,Image.DecompressionBombError) as err:
            raise ValueError('Použijte obrázek JPG, PNG nebo WebP do 25 megapixelů.') from err
        c.execute('INSERT OR REPLACE INTO photos VALUES(?,?)',(item,buf.getvalue()))
        log(c,uid,item,'Uložení fotografie')
        return
    if action!='profile': raise ValueError('Neznámá změna.')
    data={k:f.get(k,'').strip() for k in FIELDS}
    if any(len(x)>180 for x in data.values()): raise ValueError('Každý údaj smí mít nejvýše 180 znaků.')
    if data['barcode'] and c.execute('SELECT 1 FROM items WHERE code=? AND id<>?',(data['barcode'],item)).fetchone():
        raise ValueError('Tento kód již patří jinému dílu.')
    data['supplier']=int(f['supplier']) if f.get('supplier') else None
    if data['supplier'] and not c.execute("SELECT 1 FROM partners WHERE id=? AND kind='D'",(data['supplier'],)).fetchone():
        raise ValueError('Vyberte dodavatele.')
    old=c.execute('SELECT * FROM profiles WHERE item=?',(item,)).fetchone()
    changes=[(FIELDS.get(k,'Dodavatel')+': '+str((old[k] if old else None) or '—')+' → '+str(v or '—')) for k,v in data.items() if (old[k] if old else None)!=(v or None) and (v or (old and old[k]))]
    c.execute('INSERT OR REPLACE INTO profiles VALUES(?,?,?,?,?,?,?,?)',(item,*data.values()))
    before={r[0] for r in c.execute('SELECT other FROM alternatives WHERE item=?',(item,))}
    after={int(x) for x in f.getlist('other')}
    if before!=after:
        c.execute('DELETE FROM alternatives WHERE item=?',(item,))
        c.executemany('INSERT INTO alternatives VALUES(?,?)',[(item,x) for x in after])
        changes.append(f'Náhradní díly {sorted(before)} → {sorted(after)}')
    if changes: log(c,uid,item,' · '.join(changes))


def detail(c,u,item):
    def form(action,fields,label,upload=False):
        enc=' enctype="multipart/form-data"' if upload else ''
        return f'<form method="post" action="/catalog"{enc}><input type="hidden" name="csrf" value="{u["csrf"]}"><input type="hidden" name="item" value="{item}"><input type="hidden" name="action" value="{action}">'+fields+f'<button>{label}</button></form>'
    fav=c.execute('SELECT 1 FROM favourites WHERE item=? AND user=?',(item,u['id'])).fetchone()
    body=form('fav',f'<input type="hidden" name="value" value="{0 if fav else 1}">','★ Odebrat z oblíbených' if fav else '☆ Přidat k oblíbeným')
    data=c.execute('SELECT p.*,s.name supplier_name FROM profiles p LEFT JOIN partners s ON s.id=p.supplier WHERE item=?',(item,)).fetchone()
    data=dict(data) if data else {}
    if c.execute('SELECT 1 FROM photos WHERE item=?',(item,)).fetchone():
        body+=f'<img class="part-photo" src="/photo?id={item}" alt="Fotografie materiálu">'
    for key,label in {**FIELDS,'supplier_name':'Preferovaný dodavatel'}.items():
        if data.get(key): body+=f'<p><b>{label}</b> {h(data[key])}</p>'
    others={r[0]:r[1] for r in c.execute("SELECT i.id,i.code||' – '||i.name FROM alternatives a JOIN items i ON i.id=a.other WHERE a.item=?",(item,))}
    if others: body+='<p>Náhradní díly · '+' · '.join(f'<a href="/item?id={k}">{h(v)}</a>' for k,v in others.items())+'</p>'
    if u['role']=='admin':
        fields=''.join(f'<label>{label}<input name="{key}" maxlength="180" value="{h(data.get(key,""))}"></label>' for key,label in FIELDS.items())
        fields+='<label>Preferovaný dodavatel<select name="supplier"><option value="">Bez dodavatele</option>'
        for k,name in c.execute("SELECT id,name FROM partners WHERE kind='D' ORDER BY name"):
            sel=' selected' if k==data.get('supplier') else ''
            fields+=f'<option value="{k}"{sel}>{h(name)}</option>'
        fields+='</select></label><label>Náhradní díly (Ctrl pro více)<select name="other" multiple size="5">'
        for k,code,name in c.execute('SELECT id,code,name FROM items WHERE id<>? ORDER BY code',(item,)):
            sel=' selected' if k in others else ''
            fields+=f'<option value="{k}"{sel}>{h(code)} – {h(name)}</option>'
        body+='<details><summary>Kategorie, stroj, dodavatel a fotografie</summary>'+form('profile',fields+'</select></label>','Uložit údaje')
        body+=form('photo','<label>Fotografie do 7 MB<input type="file" name="photo" accept="image/jpeg,image/png,image/webp"></label><label><input type="checkbox" name="remove"> Odstranit fotografii</label>','Uložit fotografii',True)+'</details>'
    body+=form('note','<label>Poznámka skladníka<input name="note" required maxlength="1500"></label>','Přidat poznámku')
    body+='<details><summary>Poznámky a historie změn</summary>'
    for created,name,msg in c.execute("SELECT datetime(l.created,'localtime'),u.name,l.message FROM card_log l JOIN users u ON u.id=l.actor WHERE item=? ORDER BY l.id DESC",(item,)):
        body+=f'<p><b>{h(created)} · {h(name)}</b> {h(msg)}</p>'
    return body+'</details>'

