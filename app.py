import catalog, warehouse_tools, counting, purchases, usb_backup, extra_web
import ui, reports, stock_view, history_view
import extensions as ex
import analytics, migration, backups, schema_updates, ledger, accounts
import base64, sys, zipfile, re, json, shutil
import time, collections, sqlite3, os, secrets, hashlib, hmac, html, webbrowser
from pathlib import Path
from datetime import date
from decimal import Decimal, InvalidOperation
from flask import Flask, request, Response, redirect, send_file, session as browser_session
import io
from contextlib import nullcontext
from urllib.parse import parse_qs, urlsplit, urlencode
BASE=Path(__file__).resolve().parent
DISTRIBUTION=json.loads((BASE/'distribution.json').read_text('utf-8')) if (BASE/'distribution.json').exists() else {'variant':'DEVELOPMENT'}
PORT=int(os.environ.get('SKLAD_PORT','8765'))
web=Flask(__name__,static_folder=None)
web.secret_key=secrets.token_bytes(32)
web.config.update(MAX_CONTENT_LENGTH=8_000_000, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict')
def data_directory():
    if os.environ.get('SKLAD_DATA_DIR'):
        folder=Path(os.environ['SKLAD_DATA_DIR']).expanduser().resolve()
    elif not getattr(sys,'frozen',False): return BASE/'data'
    elif sys.platform=='darwin': return Path.home()/'Library'/'Application Support'/('SKLAD-DEMO' if DISTRIBUTION['variant']=='DEMO' else 'SKLAD')
    else:
        folder=Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / ('SKLAD-DEMO-data' if DISTRIBUTION['variant']=='DEMO' else 'SKLAD-data')
    if sys.platform=='win32' and getattr(sys,'frozen',False):
        import runtime
        folder=runtime.instance_directory(folder,Path(sys.executable))
    return folder
DB=data_directory()/'sklad.db'
INSTANCE=__import__('runtime').instance_directory(Path('sid'),Path(sys.executable)).name if getattr(sys,'frozen',False) else 'sid'
web.config['SESSION_COOKIE_NAME']='session'+INSTANCE[3:]
SESS={}
ATTEMPTS={}
class ClosingConnection(sqlite3.Connection):
    def __exit__(self,*args):
        try: return super().__exit__(*args)
        finally: self.close()
def connect():
    c=sqlite3.connect(DB,factory=ClosingConnection); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
def init():
    DB.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    backups.recover_interrupted(DB)
    backups.clean_interrupted_staging(DB)
    if not DB.exists() and DISTRIBUTION['variant']=='DEMO':
        shutil.copyfile(BASE/'resources/demo.db',DB); os.chmod(DB,0o600)
    existed=DB.exists()
    if existed:
        with connect() as c:
            if c.execute('PRAGMA user_version').fetchone()[0]<schema_updates.VERSION: backups.snapshot(DB,DB.parent/'backups')
    with connect() as c:
        c.execute('PRAGMA journal_mode=DELETE')
        c.executescript((BASE/'schema.sql').read_text(encoding='utf-8')); ex.migrate(c); c.execute('CREATE TABLE IF NOT EXISTS admin_audit(id INTEGER PRIMARY KEY, actor INTEGER, action TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)')
    schema_updates.upgrade(DB,snapshot=False)
    os.chmod(DB,0o600)
def password(p,s): return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),600000).hex()
def esc(x): return html.escape(str(x),quote=True)
def number(x,allow_zero=False):
    if len(x)>40 or not re.fullmatch(r'[0-9]+(?:[.,][0-9]{1,3})?',x): raise ValueError('Použijte číslo s nejvýše třemi desetinnými místy.')
    d=Decimal(x.replace(',','.')); n=d*1000
    if not d.is_finite() or n!=n.to_integral_value() or not (0<=n<=10**12 if allow_zero else 0<n<=10**12): raise ValueError('Zadejte kladné číslo, nejvýše tři desetinná místa.')
    return int(n)
def fmt(n): return str(Decimal(n)/1000).replace('.',',')
from fifo import replay
def money(n): return f'{Decimal(n)/1000000:,.2f}'.replace(',',' ').replace('.',',')+' Kč'
def table(headers,rows): return '<table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table>'
def field(label,name,typ='text',value=''): return f'<label>{label}<input required name="{name}" type="{typ}" value="{esc(value)}"></label>'
def select(label,name,rows,selected=None):
    search='<input type="search" data-item-search autocomplete="off" placeholder="Hledat kód nebo název…" aria-label="Hledat materiál">' if name.startswith('item') else ''
    return f'<label>{label}'+search+f'<select required name="{name}"><option value="">Vyberte</option>'+''.join(f'<option value="{esc(r[0])}"'+(' selected' if str(r[0])==str(selected) else '')+f'>{esc(r[1])}</option>' for r in rows)+'</select></label>'
def part_picker(index,items):
    options=''.join(f'<option value="{item}" data-code="{esc(code)}">{esc(name)} – {esc(code)}</option>' for item,code,name in items)
    return (f'<label>Číslo dílu<input type="search" data-part-code placeholder="Číslo nebo název…" autocomplete="off"></label>'
            f'<label>Název dílu<select data-part-name name="item{index}"><option value="">Vyberte</option>{options}</select></label>')


def document_sheet(receipt,items,locations):
    headers=['#','Kód dílu','Materiál','Umístění','Množství']
    headers+=['Kč / MJ','Celkem Kč',''] if receipt else ['Dostupnost','']
    title='Položky dodávky' if receipt else 'Položky výdeje'
    last='ceně' if receipt else 'množství'
    grid=[f'<div class="delivery-info"><strong>{title}</strong><small>Enter přejde na další pole, po {last} na další řádek.</small></div>',
          '<div class="delivery-sheet"><div class="delivery-head" aria-hidden="true">',
          ''.join('<span>'+h+'</span>' for h in headers),'</div>']
    for i in range(1 if receipt else 5):
        cells=part_picker(i,items)+select('Umístění',f'loc{i}',locations)
        numbers=field('Množství',f'qty{i}')
        if receipt:
            numbers+=field('Cena za MJ bez DPH',f'price{i}')
        cells+=numbers.replace('<input','<input inputmode="decimal"')
        grid.append(f'<fieldset><legend>Položka {i+1}</legend><span class="row-index" aria-hidden="true">{i+1}</span>')
        grid.append(cells.replace(' required',''))
        if receipt:
            grid.append('<span class="row-total">—</span>')
        grid.append(f'<button type="button" class="remove-line" title="Odebrat položku" aria-label="Odebrat položku {i+1}">×</button></fieldset>')
    return ''.join(grid)+'</div>'


def search_help(items,locations):
    guidance=[]
    if not items:
        guidance.append('Nejdřív založte díl v části <a href="/items" target="_blank" rel="noopener">Skladové karty</a>.')
    if not locations:
        guidance.append('Přidejte místo v části <a href="/locations" target="_blank" rel="noopener">Sklady a umístění</a>.')
    if guidance:
        return '<p class="search-hint">'+' '.join(guidance)+' Po doplnění údajů obnovte tuto stránku před vyplněním dokladu.</p>'
    return ('<p class="search-hint">Napište část čísla nebo názvu dílu, klidně bez diakritiky. '
            'Klikněte na výsledek nebo ho vyberte šipkami a potvrďte klávesou Enter.</p>')


def document_html(data,preview=False):
    title,notes,headers,rows=data
    heading='Náhled před uložením' if preview else title
    return ('<h2>'+esc(heading)+'</h2><p>'+esc(notes[0])+'</p>'+table(headers,rows)
            +'<p><strong>'+esc(notes[1])+'</strong></p>')


class Controller:
    def __init__(self):
        self.path=request.full_path.rstrip("?")
        self.headers=request.headers
        self.rfile=request.stream
    def session(self):
        token=request.cookies.get(INSTANCE,'')
        u=SESS.get(token)
        if u and time.monotonic()-u['last']>3600: SESS.pop(token,None); u=None
        if u:
            with connect() as c:
                current=c.execute('SELECT u.name,u.role,COALESCE(s.active,1) active,COALESCE(s.must_change,0) must_change FROM users u LEFT JOIN user_state s ON s.user=u.id WHERE u.id=?',(u['id'],)).fetchone()
            if not current or not current['active']: SESS.pop(token,None); u=None
            else: u.update(name=current['name'],role=current['role'],must_change=current['must_change'],last=time.monotonic())
        return token,u
    def send(self,body,status=200,cookie=None):
        response=Response(body,status=status,content_type='text/html; charset=utf-8')
        if cookie: response.headers['Set-Cookie']=cookie
        return response
    def page(self,body,user=None,error='',cookie=None):
        nav=''
        if user:
            nav=ui.navigation(user,urlsplit(self.path).path)
        return self.send('<!doctype html><html lang="cs"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>SKLAD 0.9.2</title><style>'+ (BASE/'static/style.css').read_text(encoding='utf-8')+'</style><script src="/theme.js" defer></script><script src="/rows.js" defer></script><script src="/desk.js" defer></script></head><body>'+nav+'<main class="'+('workspace' if user else 'login')+'">'+('' if user else ui.brand())+'<header><span>SKLAD 0.9.2 '+('DEMO ' if DISTRIBUTION['variant']=='DEMO' else '')+'· '+esc(date.today().strftime('%d.%m.%Y'))+'</span><button id="theme" type="button">☀ Denní režim</button></header>'+('<p role="alert" class="error">'+esc(error)+'</p>' if error else '')+('<p style="color:#168b65">Data byla úspěšně uložena.</p>' if 'saved=1' in self.path else '')+body+'</main></body></html>',cookie=cookie)
    def form(self,action,body,user=None): return f'<form method="post" action="{action}">'+f'<input type="hidden" name="csrf" value="{user["csrf"] if user else browser_session.setdefault("csrf",secrets.token_urlsafe(32))}">'+body+'<button>Uložit</button></form>'
    def valid_host(self):
        return self.headers.get('Host') in (f'127.0.0.1:{PORT}',f'localhost:{PORT}')
    def do_GET(self):
        if not self.valid_host(): return self.send('Nepovolený host',403)
        if self.path in ('/theme.js','/import.js','/rows.js','/backup.js','/desk.js'):
            return send_file(BASE/'static'/self.path[1:],mimetype='application/javascript')
        try: return self.render()
        except (ValueError, KeyError, ImportError, OverflowError): return self.send('Neplatné datum nebo parametr.',400)
    def render(self,error='',retry=None):
        p=urlsplit(self.path).path; _,u=self.session()
        if p in ('/user-state','/reset-password'): p='/users'
        with connect() as c:
            if not c.execute('SELECT 1 FROM users').fetchone(): return self.page('<h1>První spuštění – založení administrátora</h1>'+self.form('/setup',field('Jméno','name')+field('Heslo (min. 8 znaků)','password','password'))+self.restore_form(),error=error)
            if not u:return self.page('<h1>Přihlášení</h1>'+self.form('/login',field('Uživatel','name')+field('Heslo','password','password')),error=error)
            if u.get('must_change') and p not in ('/password','/logout'): return self.redirect('/password')
            b=''
            if p in ('/orders','/orders.pdf','/orders.xlsx') and u['role']!='admin':
                return self.send('Pouze pro administrátora.',403)
            if p=='/photo':
                row=c.execute('SELECT data FROM photos WHERE item=?',(request.args.get('id'),)).fetchone()
                return Response(row[0],mimetype='image/jpeg') if row else self.send('Fotografie chybí.',404)
            if p=='/orders':
                b=purchases.screen(c,u,sys.modules[__name__],self)
            elif p in ('/orders.pdf','/orders.xlsx'):
                return self.download(*purchases.export(c,int(request.args['id']),p,fmt))
            elif p=='/inventory.pdf':
                return self.download(counting.blank(c,request.args),'soupis.pdf','application/pdf')
            elif p=='/':
                stock,_=replay(c,date.today().isoformat(),collect_costs=False); items={r['id']:r for r in c.execute('SELECT * FROM items')}; locs={r['id']:r for r in c.execute('SELECT * FROM locations')}; total=sum(v for q,v in stock.values()); counts=[len(items),len({r['warehouse'] for r in locs.values()}),c.execute("SELECT COUNT(*) FROM docs WHERE kind='P' AND day LIKE ? AND id NOT IN (SELECT doc FROM operation_docs)",(str(date.today().year)+'%',)).fetchone()[0],c.execute("SELECT COUNT(*) FROM docs WHERE kind='V' AND day LIKE ? AND id NOT IN (SELECT doc FROM operation_docs)",(str(date.today().year)+'%',)).fetchone()[0]]
                b='<h1>Přehled skladu</h1>'+ui.tiles(u['role']=='admin')+'<div class="metrics">'+''.join(f'<section><small>{label}</small><strong>{esc(val)}</strong></section>' for label,val in zip(['Hodnota skladu bez DPH','Počet položek','Počet skladů','Příjemky (rok)','Výdejky (rok)'],[money(total)]+counts))+'</div>'
                b+=warehouse_tools.tiles(c,stock,items,locs)
                if u['role']=='admin': b+=usb_backup.status(DB.parent)
                b+=stock_view.low_stock(c,stock,items,locs,fmt,table)
                search=parse_qs(urlsplit(self.path).query).get('q',[''])[0]; rows=[]; warehouses={}; terms=stock_view.search_terms(search)
                for (i,l),(q,v) in stock.items():
                    if not q: continue
                    it,lo=items[i],locs[l]; warehouses[lo['warehouse']]=warehouses.get(lo['warehouse'],0)+v
                mode,sorter=stock_view.sort_options(request.args)
                rows,found=stock_view.overview(c,stock,items,locs,terms,mode,fmt,money)
                recent=list(c.execute('SELECT d.num,d.day,d.kind FROM docs d WHERE d.id NOT IN (SELECT doc FROM operation_docs) UNION ALL SELECT num,day,kind FROM operations ORDER BY day DESC LIMIT 5'))
                more='/stock?'+urlencode({'q':search}) if search else '/stock'
                if mode!='code': more+=('&' if search else '?')+urlencode({'sort':mode})
                label='Zobrazit všechny výsledky' if search else 'Zobrazit celý sklad'
                b+='<form class="search" method="get"><input aria-label="Hledat materiál" name="q" placeholder="Hledat materiál, kód nebo název…" value="'+esc(search)+'">'+sorter+'<button>Hledat</button></form><section style="overflow:auto"><h2>Stav skladu – vybrané položky</h2>'+table(['Kód','Materiál','Množství','Hodnota zásoby','Průměr / MJ','Poslední nákup / MJ','Sklad','Umístění'],rows[:15])+'<p>Bez DPH · Cena za MJ pro celý sklad · Zobrazeno: '+str(min(15,len(rows)))+' z '+str(found)+'</p><a href="'+esc(more)+'">'+label+' →</a></section><section><h2>Poslední pohyby</h2>'+table(['Doklad','Datum','Typ'],[(r[0],r[1],{'P':'Příjemka','V':'Výdejka','T':'Převodka','I':'Inventura','S':'Storno','U':'Uzávěrka'}[r[2]]) for r in recent])+'<a href="/docs">Všechny pohyby →</a></section><div class="dashboard"><section><h2>Hodnota podle skladů</h2>'+table(['Sklad','Hodnota'],[(k,money(v)) for k,v in sorted(warehouses.items())])+'</section><section><h2>Rychlé sestavy</h2><p><a href="/stock">Stav skladu k datu →</a></p><p><a href="/docs">Pohyby materiálu →</a></p></section></div>'
            elif p in ('/transfer','/inventory'):
                args=parse_qs(urlsplit(self.path).query); get=lambda k,d='':args.get(k,[d])[0]
                items=list(c.execute("SELECT i.id,i.code||' – '||i.name FROM items i LEFT JOIN item_state s ON s.item=i.id WHERE COALESCE(s.active,1)=1 ORDER BY i.name")); loc=list(c.execute("SELECT id,warehouse||' / '||rack||' / '||shelf FROM locations"))
                day=get('day',date.today().isoformat()); f=field('Termín inventury' if p=='/inventory' else 'Datum','day','date',day)
                b='<h1>'+('Převodka' if p=='/transfer' else 'Inventura celého skladu')+'</h1>'
                b+=search_help(items,loc)
                if p=='/transfer':
                    for i in range(1):
                        f+='<fieldset><legend>Položka '+str(i+1)+'</legend>'+select('Materiál',f'item{i}',items)+select('Výchozí umístění',f'loc{i}',loc)+select('Cílové umístění',f'target{i}',loc)+field('Množství',f'qty{i}')+'</fieldset>'
                    f+='<button type="button" id="add-row">Přidat položku</button>'
                else:
                    warehouses=[r[0] for r in c.execute('SELECT DISTINCT warehouse FROM locations ORDER BY warehouse')]; warehouse=get('warehouse',warehouses[0] if warehouses else '')
                    b+='<form method="get">'+select('Sklad','warehouse',[(w,w) for w in warehouses],warehouse)+field('Termín inventury','day','date',day)+'<button>Připravit soupis</button></form><p>Sklad: '+esc(warehouse)+'. Vyplňte skutečně spočítané množství; přebytek oceňte pořizovací cenou. Po inventuře provoz pokračuje.</p>'
                    b+=counting.screen(c,warehouse,day,u,sys.modules[__name__],self,items)
                if p=='/transfer':
                    copied=request.args.get('copy')
                    if copied:
                        source=c.execute("SELECT id,num FROM operations WHERE id=? AND kind='T'",(int(copied),)).fetchone()
                        if not source:raise ValueError('Převodka neexistuje.')
                        records=c.execute('''SELECT a.item,a.location,b.location,a.qty FROM operation_docs od
                            JOIN lines a ON a.doc=od.doc JOIN transfers t ON t.out_line=a.id
                            JOIN lines b ON b.id=t.in_line WHERE od.operation=? ORDER BY a.id''',(source['id'],))
                        f=field('Datum','day','date',date.today().isoformat())
                        for n,(item,loc1,loc2,qty) in enumerate(records):
                            parts=select('Materiál',f'item{n}',items,item)+select('Výchozí umístění',f'loc{n}',loc,loc1)+select('Cílové umístění',f'target{n}',loc,loc2)+field('Množství',f'qty{n}',value=fmt(qty))
                            f+=f'<fieldset><legend>Položka {n+1}</legend>'+parts.replace(' required','')+'</fieldset>'
                        f+='<button type="button" id="add-row">Přidat položku</button>'
                        b+='<p>Kopie '+esc(source['num'])+' · před uložením zkontrolujte umístění a množství.</p>'
                    b+=self.form(p,f,u)
            elif p=='/close' and u['role']!='admin':
                b='<h1>Roční uzávěrky</h1><p>Uzávěrku provádí administrátor.</p>'+table(['Rok','Vytvořeno'],c.execute('SELECT year,created FROM closures ORDER BY year DESC'))
            elif p in ('/close','/excel','/backup') and u['role']=='admin':
                if p=='/close': b='<h1>Roční uzávěrky</h1>'+self.form(p,field('Rok','year','number',str(date.today().year-1)),u)+table(['Rok','Vytvořeno'],c.execute('SELECT year,created FROM closures'))
                elif p=='/backup':
                    b='<h1>Zálohování</h1><p>Automatická záloha každou hodinu při spuštěné aplikaci. Retence 30 dní.</p>'+('<p role="alert" class="error">'+esc((DB.parent/'backup-error.txt').read_text('utf-8'))+'</p>' if (DB.parent/'backup-error.txt').exists() else '')+self.form(p,'<p>Vytvořit lokální zálohu databáze.</p>',u).replace('>Uložit<','>Vytvořit zálohu<')
                    b=b.replace('</h1>','</h1><p><a href="/manual?section=admin#export">Jak zálohovat, přenést a obnovit data</a></p><p>Datová složka <code>'+esc(DB.parent)+'</code></p>',1)
                    b+=usb_backup.panel(DB.parent,self,u)
                    sources=[('current','Aktuální databáze')]+[(key+'/'+f.name,label+' · '+f.name) for key,label in [('backups','Místní kopie'),('pred-aktualizaci','Před aktualizací')] for f in sorted((DB.parent/key).glob('sklad-*.db'),reverse=True)]
                    b+='<h2>Export databáze</h2><p>Pro obnovu nebo přenos na jiný počítač uložte soubor .sklad. Heslo si bezpečně uschovejte odděleně.</p>'
                    b+=self.form('/portable-export',select('Zdroj zálohy','source',sources,'current')+field('Heslo přenosné zálohy (8 až 1024 znaků)','password','password'),u).replace('>Uložit<','>Exportovat šifrovanou zálohu<')+self.restore_form(u)
                    b+='<h2>Místní kopie</h2><p>Stažený soubor .db je nešifrovaný. Pro obnovu vyberte výše stejnou kopii jako zdroj exportu.</p>'
                    for f in sorted((DB.parent/'backups').glob('sklad-*.db'),reverse=True):
                        b+='<p>'+esc(f.name)+' <a href="/backup-download?name='+esc(f.name)+'">Stáhnout zálohu</a></p>'
                else: b='<h1>Excel</h1><p><a href="/template.xlsx">Šablony pro import</a> · <a href="/export.xlsx">Kompletní export</a></p><p>Karty, partneři, umístění, počáteční zásoby, P/V/T a inventurní soupisy. Řádky stejné dodávky na listu Pohyby musí mít shodné číslo dokladu, datum a dodavatele. Nejprve se zobrazí náhled a chyby. Maximum 5 MB; rozbalený obsah 100 MB.</p><form method="post" action="/excel" enctype="multipart/form-data"><input type="hidden" name="csrf" value="'+u['csrf']+'"><label>Soubor Excel<input name="file" type="file" accept=".xlsx" required></label><button>Zkontrolovat a zobrazit náhled</button></form>'
            elif p in ('/export.xlsx','/template.xlsx') and u['role']=='admin':
                import workbooks
                return self.download(workbooks.export(c,p=='/template.xlsx'),'sklad.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            elif p=='/operation-pdf':
                oid=int(parse_qs(urlsplit(self.path).query)['id'][0]); return self.download(reports.operation(c,oid,money,fmt),'protokol.pdf','application/pdf')
            elif p=='/pdf':
                did=int(parse_qs(urlsplit(self.path).query)['id'][0]); return self.download(reports.document(c,did,money,fmt),'doklad.pdf','application/pdf')
            elif p=='/items':
                b='<h1>Skladové karty</h1>'+self.form(p,field('Číslo dílu (kód)','code')+field('Název','name')+field('Měrná jednotka','unit',value='ks'),u)
                b+=warehouse_tools.cards(c,request.args,u['id'],table)
            elif p=='/locations': b='<h1>Sklady, regály a police</h1>'+self.form(p,field('Sklad','warehouse')+field('Regál','rack')+field('Police','shelf'),u)+table(['Sklad','Regál','Police'],c.execute('SELECT warehouse,rack,shelf FROM locations'))
            elif p=='/partners': b='<h1>Dodavatelé a odběratelé</h1>'+self.form(p,field('Název','name')+select('Typ','kind',[('D','Dodavatel'),('O','Odběratel')]),u)+table(['Název','Typ'],c.execute("SELECT name,CASE kind WHEN 'D' THEN 'Dodavatel' ELSE 'Odběratel' END FROM partners"))
            elif p in ('/receipt','/issue'):
                receipt=p=='/receipt'; items=list(c.execute("SELECT i.id,i.code,i.name FROM items i LEFT JOIN item_state s ON s.item=i.id WHERE COALESCE(s.active,1)=1 ORDER BY i.name,i.code")); loc=list(c.execute("SELECT id,warehouse||' / '||rack||' / '||shelf FROM locations")); partners=list(c.execute('SELECT id,name FROM partners WHERE kind=?',('D' if receipt else 'O',)))
                b='<h1>'+('Příjemka' if receipt else 'Výdejka')+'</h1>'+search_help(items,loc)
                if not partners:
                    partner_type='dodavatele' if receipt else 'odběratele'
                    b+=f'<p class="search-hint">V části <a href="/partners" target="_blank" rel="noopener">Partneři</a> přidejte {partner_type}. Potom obnovte tuto stránku.</p>'
                today=date.today().isoformat()
                f=f'<label>Datum pohybu<input required name="day" type="date" max="{today}" value="{today}"></label>'+select('Partner','partner',partners)
                if not receipt: b+='<p>Cena výdeje se určí podle FIFO. Před uložením ji zobrazíte tlačítkem Náhled cen FIFO.</p>'
                if receipt:
                    f=f.replace('<label>Partner','<label>Dodavatel')
                corrected=retry.get('corrects','') if retry else parse_qs(urlsplit(self.path).query).get('corrects',[''])[0]
                if corrected:
                    source=int(corrected); old=c.execute('SELECT num FROM docs WHERE id=?',(source,)).fetchone()
                    if not old: raise ValueError('Původní doklad neexistuje.')
                    f+='<input type="hidden" name="corrects" value="'+str(source)+'"><p>Opravný doklad k '+esc(old['num'])+'</p>'+field('Důvod opravy','correction_reason')
                copying=request.args.get('copy')
                part=request.args.get('part') or (retry or {}).get('part')
                if copying and not retry:
                    retry,num=warehouse_tools.duplicate(c,int(copying),'P' if receipt else 'V',fmt)
                    b+='<p>Kopie '+esc(num)+' · zkontrolujte dnešní datum, množství a ceny. Kopie ještě není uložená.</p>'
                if part and receipt:
                    if u['role']!='admin': return self.send('Objednávky spravuje administrátor.',403)
                    try:
                        order=purchases.open_part(c,part)
                    except ValueError as err:
                        return self.page('<h1>Příjemka</h1><a href="/orders">Zpět na objednávky</a>',u,str(err))
                    f+=f'<input type="hidden" name="part" value="{order["id"]}">'
                    b+='<p>OBJ-'+str(order['ordering'])+' · sklad '+esc(order['warehouse'])+' · doplňte cenu a zkontrolujte skutečně přijaté množství.</p>'
                    retry=retry or dict(partner=order['supplier'],item0=order['item'],qty0=fmt(order['remaining']))
                    order_places=list(c.execute('SELECT id FROM locations WHERE warehouse=?',(order['warehouse'],)))
                    if len(order_places)==1:retry.setdefault('loc0',order_places[0][0])
                b+=warehouse_tools.quick_items(c,u['id'])
                codes={r[0]:r[1] for r in c.execute("SELECT item,barcode FROM profiles WHERE barcode<>''")}
                b+='<span id="scanner" hidden data-codes="'+esc(json.dumps(codes))+'"></span>'
                ref='OBJ-'+str(order['ordering']) if receipt and part else ''
                caption='Číslo objednávky' if receipt else 'Číslo opravy nebo protokolu'
                reference=field(caption+' (nepovinné)','reference',value=(retry or {}).get('reference',ref)).replace(' required',' maxlength="80"')
                f+=reference+document_sheet(receipt,items,loc)
                preview_label='Náhled příjemky' if receipt else 'Náhled cen FIFO'
                extras='<button type="button" id="add-ten">+ 10 řádků</button><output id="receipt-count" aria-live="polite"></output>'
                if receipt: extras+='<strong id="receipt-total"></strong>'
                b+=self.form(p,f+'<button type="button" id="add-row">Přidat položku</button>'+extras+'<button type="button" id="preview">'+preview_label+'</button>',u)
                draft=''
                if retry:
                    values={k:v for k,v in retry.items() if k in ('partner','day','correction_reason') or re.fullmatch(r'(item|loc|qty|price)[0-9]+',k)}
                    draft=' data-retry="'+esc(json.dumps(values))+'"'
                b+='<section hidden id="document-preview" aria-live="polite"'+draft+'></section>'
            elif p=='/availability':
                return stock_view.availability(c,request.args)
            elif p in ('/stock','/stock.xlsx','/stock.pdf'):
                result=stock_view.render(c,request.args,table,fmt,money,p)
                if isinstance(result,tuple): return self.download(*result)
                b=result
            elif p=='/docs':
                filters,documents,operations,links=history_view.search(c,request.args)
                b='<h1>Historie dokladů</h1>'+filters
                audit={}
                if documents:
                    replay(c,collect_costs=False,audit=audit,audit_docs={d['id'] for d in documents})
                for d in documents:
                    b+='<section>'+document_html(reports.document_data(c,d['id'],audit,money,fmt))+'<a href="/pdf?id='+str(d['id'])+'">Stáhnout PDF</a></section>'
                    if d['kind']=='V' or u['role']=='admin':
                        path='/receipt' if d['kind']=='P' else '/issue'
                        b+=f'<p><a href="{path}?copy={d["id"]}">Duplikovat {esc(d["num"])}</a></p>'
                if links and links[0]: b+='<p><a href="'+esc(links[0])+'">Starší doklady →</a></p>'
                if operations: b+='<h2>Převodky, inventury, storna a uzávěrky</h2>'
                for op in operations:
                    b+='<section><a href="/operation-pdf?id='+str(op['id'])+'">'+esc(op['num'])+' · PDF</a><p>'+esc(op['day']+' '+op['reason'])+'</p></section>'
                    if op['kind']=='T': b+=f'<p><a href="/transfer?copy={op["id"]}">Duplikovat {esc(op["num"])}</a></p>'
                if links and links[1]: b+='<p><a href="'+esc(links[1])+'">Starší protokoly →</a></p>'
                if u['role']=='admin': b+=history_view.actions(c,documents,operations)
                b+='<p>Pro tisk použijte PDF nebo Ctrl+P.</p>'
            elif p=='/cancel' and u['role']=='admin':
                did=int(parse_qs(urlsplit(self.path).query).get('id',['0'])[0]); d=c.execute('SELECT * FROM docs WHERE id=?',(did,)).fetchone()
                if not d: raise ValueError('Doklad neexistuje.')
                b='<h1>Storno '+esc(d['num'])+'</h1>'+self.form('/cancel','<input type="hidden" name="doc" value="'+str(did)+'">'+field('Den storna','day','date',date.today().isoformat())+field('Povinný důvod','reason'),u)
            elif p=='/item':
                item=int(parse_qs(urlsplit(self.path).query).get('id',['0'])[0]); it=c.execute('SELECT * FROM items WHERE id=?',(item,)).fetchone()
                if not it: raise ValueError('Materiál neexistuje.')
                audit={}; stock,costs=replay(c,audit=audit)
                b='<h1>'+esc(it['code']+' – '+it['name'])+'</h1><p>Měrná jednotka: '+esc(it['unit'])+'</p><p><a href="/analytics?item='+str(item)+'">Statistiky a vývoj nákupních cen →</a></p>'
                total_qty=sum(q for (i,_),(q,_) in stock.items() if i==item)
                b+=f'<section class="item-total">Celkem na všech skladech <strong>{fmt(total_qty)} {esc(it["unit"])}</strong></section>'
                b+=table(['Umístění','Množství'],[(c.execute("SELECT warehouse||' / '||rack||' / '||shelf FROM locations WHERE id=?",(l,)).fetchone()[0],fmt(q)+' '+it['unit']) for (i,l),(q,v) in stock.items() if i==item])
                if u['role']=='admin':
                    moved=c.execute('SELECT 1 FROM lines WHERE item=? LIMIT 1',(item,)).fetchone()
                    fields=field('Název materiálu','name',value=it['name'])
                    if moved:
                        fields+='<p>Po prvním pohybu už měrnou jednotku nelze změnit.</p>'
                    else:
                        fields+=field('Měrná jednotka','unit',value=it['unit'])
                    b+='<details><summary>Upravit kartu</summary><p>Nový název se zobrazí i při opětovném otevření starších dokladů. Množství a cenu opravujte přes doklady.</p>'+self.form('/item?id='+str(item),fields,u).replace('>Uložit<','>Uložit změny<')+'</details>'
                b+=catalog.detail(c,u,item)
                b+='<h2>Pohyby a původ FIFO vrstev</h2>'
                for r in c.execute('SELECT d.num,d.day,d.kind,l.id,l.qty FROM lines l JOIN docs d ON d.id=l.doc WHERE l.item=? ORDER BY d.day DESC,d.id DESC,l.id LIMIT 200',(item,)):
                    b+='<section><h2>'+esc(r['num']+' · '+r['day'])+'</h2>'+table(['Pohyb','Množství','Hodnota FIFO'],[(r['kind'],fmt(r['qty']),money(costs[r['id']]))])+table(['Původní příjemka','Datum','Množství','Pořizovací cena / MJ'],[(c.execute('SELECT num FROM docs WHERE id=?',(origin[1],)).fetchone()[0],origin[0],fmt(q),fmt(price)+' Kč') for origin,price,q in audit[r['id']]])+'</section>'
            elif p=='/audit' and u['role']=='admin':
                cursor=int(parse_qs(urlsplit(self.path).query).get('before',['9223372036854775807'])[0]); rows=list(c.execute('SELECT a.id,u.name,a.action,a.created FROM admin_audit a LEFT JOIN users u ON u.id=a.actor WHERE a.id<? ORDER BY a.id DESC LIMIT 100',(cursor,)))
                b='<h1>Auditní přehled</h1>'+table(['ID','Uživatel','Operace','Čas'],rows)
                if len(rows)==100: b+='<p><a href="/audit?before='+str(rows[-1]['id'])+'">Starší záznamy →</a></p>'
            elif p in ('/manual','/manual.pdf'):
                manuals={'user':('Uživatelská příručka','USER_MANUAL.md'),'admin':('Administrátorská příručka','ADMIN_MANUAL.md'),'technical':('Technická dokumentace','TECHNICAL.md'),'database':('Databázový model','DATABASE.md')}
                section=request.args.get('section','user' if p=='/manual.pdf' or u['role']!='admin' else 'admin')
                if u['role']!='admin' and section!='user':
                    return self.send('Tato příručka je dostupná pouze administrátorovi.',status=403)
                if u['role']!='admin' or p=='/manual.pdf':
                    return send_file(BASE/'docs/SKLAD-Uzivatel.pdf',mimetype='application/pdf',as_attachment=False,max_age=0)
                if section not in manuals: raise ValueError('Příručka neexistuje.')
                title,file=manuals[section]
                b='<h1>'+title+'</h1><p><a href="/manual.pdf" target="_blank" rel="noopener">Obrázková příručka pro skladníka (PDF)</a></p><p>'+ ' · '.join('<a href="/manual?section='+key+'">'+label+'</a>' for key,(label,_) in manuals.items())+'</p>'
                b+=ui.manual((BASE/'docs'/file).read_text(encoding='utf-8'))
            elif p=='/password': b='<h1>Moje heslo</h1>'+self.form(p,field('Současné heslo','old','password')+field('Nové heslo','password','password'),u)
            elif p=='/backup-download' and u['role']=='admin':
                name=parse_qs(urlsplit(self.path).query).get('name',[''])[0]; f=DB.parent/'backups'/name
                if Path(name).name!=name or not name.startswith('sklad-') or f.suffix!='.db' or not f.is_file(): raise ValueError('Neplatná záloha')
                return send_file(f,as_attachment=True,download_name=name,mimetype='application/octet-stream')
            elif p=='/users' and u['role']=='admin':
                b=ui.account_table(c,u,self.form,field,select)
            else:b='<h1>Stránka není dostupná</h1>'
            if p=='/items' and u['role']=='admin':
                b+='<h2>Aktivace karty</h2>'+self.form('/item-state',select('Materiál','item',c.execute('SELECT id,name FROM items'))+select('Stav','active',[(1,'Aktivní'),(0,'Deaktivovaný')]),u)
                b+='<h2>Minimální zásoba</h2>'+self.form('/minimum',select('Materiál','item',c.execute('SELECT id,name FROM items'))+select('Sklad','warehouse',[(r[0],r[0]) for r in c.execute('SELECT DISTINCT warehouse FROM locations')])+field('Minimum','qty')+field('Maximum (nepovinné)','maximum').replace(' required',''),u)
                b+=table(['Kód','Sklad','Minimum','Maximum'],[(r[0],r[1],fmt(r[2]),fmt(r[3]) if r[3] is not None else '—') for r in c.execute('SELECT i.code,m.warehouse,m.quantity,x.quantity FROM minimums m JOIN items i ON i.id=m.item LEFT JOIN maximums x ON x.item=m.item AND x.warehouse=m.warehouse')])
            if p=='/':
                b+='<section><h2>Upozornění</h2><p>Karty bez zásoby: '+str(len(set(items)-{i for (i,l),(q,v) in stock.items() if q}))+'</p></section><section><h2>Graf hodnoty skladů</h2>'+''.join('<p>'+esc(k)+' <progress max="100" value="'+str(round(v*100/total,2) if total else 0)+'"></progress> '+money(v)+'</p>' for k,v in warehouses.items())+'</section>'
                b+='<section><h2>Podíl skladů na hodnotě zásob</h2><canvas id="warehouse-chart" aria-label="Podíl skladů na hodnotě zásob" height="150"></canvas><div id="warehouse-data" data-values="'+esc(json.dumps([(w,str(Decimal(v)/1000000)) for w,v in warehouses.items()]))+'"></div></section><script src="/chart.js" defer></script><script src="/charts.js" defer></script>'
            return self.page(b,u,error)
    def restore_form(self,u=None):
        csrf=u['csrf'] if u else browser_session.setdefault('csrf',secrets.token_urlsafe(32))
        return '<h2>Import zálohy – nahradí všechna data</h2><form data-restore><input type="hidden" name="csrf" value="'+csrf+'"><label>Soubor zálohy (nejvýše 5 GB)<input name="backup" type="file" accept=".sklad" required></label>'+field('Heslo zálohy','password','password')+'<label><input type="checkbox" name="confirm" value="yes" required> Potvrzuji nahrazení databáze</label><button type="submit">Importovat zálohu</button><button type="button" data-cancel hidden>Zrušit nahrávání</button><progress max="100" value="0" aria-label="Průběh importu"></progress><p role="status" aria-live="polite"></p></form><script src="/backup.js" defer></script>'
    def do_POST(self):
        if not self.valid_host(): return self.send('Nepovolený host',403)
        p=urlsplit(self.path).path; token,u=self.session()
        retry=None
        try:
            size=int(self.headers.get('Content-Length','0')); 
            if not 0<size<8000000: return self.send('Neplatná velikost požadavku',413)
            fields=parse_qs(self.rfile.read(size).decode(),keep_blank_values=True)
            f={k:v[0] for k,v in fields.items()}; g=lambda k:f.get(k,'').strip()
            if self.headers.get('Origin') not in (None,f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}') or self.headers.get('Sec-Fetch-Site')=='cross-site': raise ValueError('Nepovolený původ požadavku.')
            if p=='/restore': raise ValueError('Použijte bezpečný formulář pro import zálohy.')
            if p in ('/setup','/login') and not hmac.compare_digest(g('csrf'),browser_session.get('csrf','invalid')): raise ValueError('Obnovte přihlašovací formulář.')
            with connect() as c:
                c.execute('BEGIN IMMEDIATE')
                if p in ('/setup','/users'):
                    if p=='/setup':
                        if c.execute('SELECT 1 FROM users').fetchone(): raise ValueError('Administrátor již existuje.')
                    elif not u or u['role']!='admin' or g('csrf')!=u['csrf']: raise ValueError('Přístup odepřen.')
                    if not g('name') or len(g('name'))>100 or not 8<=len(g('password'))<=1024: raise ValueError('Zadejte jméno a heslo alespoň 8 znaků.')
                    if p=='/users': accounts.create(c,g('name'),g('password'),g('role') or 'worker',u['id'],password)
                    else:
                        s=secrets.token_hex(16); c.execute('INSERT INTO users(name,salt,hash,role) VALUES(?,?,?,?)',(g('name'),s,password(g('password'),s),'admin'))
                elif p=='/login':
                    if len(g('password'))>1024 or len(g('name'))>100: raise ValueError('Nesprávné jméno nebo heslo.')
                    now=time.monotonic(); recent=[t for t in ATTEMPTS.get('local',[]) if now-t<60]; ATTEMPTS['local']=recent
                    if len(recent)>=5: return self.send('Příliš mnoho pokusů. Počkejte minutu.',429)
                    recent.append(now)
                    r=c.execute('SELECT * FROM users WHERE name=?',(g('name'),)).fetchone()
                    if r and c.execute('SELECT 1 FROM user_state WHERE user=? AND active=0',(r['id'],)).fetchone(): r=None
                    if not r or not hmac.compare_digest(r['hash'],password(g('password'),r['salt'])): raise ValueError('Nesprávné jméno nebo heslo.')
                    ATTEMPTS.clear(); SESS.pop(token,None); token=secrets.token_urlsafe(32); SESS[token]={'id':r['id'],'role':r['role'],'csrf':secrets.token_urlsafe(32),'last':time.monotonic()}; c.commit(); return self.redirect('/',token)
                else:
                    if not u or not hmac.compare_digest(g('csrf'),u['csrf']): raise ValueError('Přihlaste se znovu.')
                    if p=='/active':return Response(status=204)
                    if p=='/logout': SESS.pop(token,None); return self.redirect('/')
                    if u.get('must_change') and p!='/password': raise ValueError('Nejprve změňte dočasné heslo.')
                    if p in ('/receipt','/receipt-preview') and g('part') and u['role']!='admin':
                        return self.send('Objednávky spravuje administrátor.',403)
                    if p in ('/password','/reset-password'):
                        if p=='/reset-password' and u['role']!='admin': raise ValueError('Přístup odepřen.')
                        target=int(g('target')) if p=='/reset-password' else u['id']
                        accounts.change_password(c,target,g('password'),u['id'],password,None if p=='/reset-password' else g('old'))
                        c.commit()
                        for key,session in list(SESS.items()):
                            if session['id']==target: SESS.pop(key,None)
                        return self.redirect('/users?saved=1' if p=='/reset-password' and target!=u['id'] else '/')
                    elif p=='/user-state':
                        target=int(g('target')); accounts.update(c,target,g('role'),int(g('active')),u['id'],f.get('name'))
                        for key,session in list(SESS.items()):
                            if session['id']==target: SESS.pop(key,None)
                    elif p=='/item':
                        ledger.admin(c,u['id'])
                        item=int(request.args.get('id','0'))
                        old=c.execute('SELECT code,name,unit FROM items WHERE id=?',(item,)).fetchone()
                        if not old: raise ValueError('Materiál neexistuje.')
                        name=g('name')
                        unit=g('unit') if 'unit' in f else old['unit']
                        if not name or not unit: raise ValueError('Vyplňte název i měrnou jednotku.')
                        if unit!=old['unit'] and c.execute('SELECT 1 FROM lines WHERE item=? LIMIT 1',(item,)).fetchone():
                            raise ValueError('Po prvním pohybu už měrnou jednotku nelze změnit.')
                        if (name,unit)!=(old['name'],old['unit']):
                            c.execute('UPDATE items SET name=?,unit=? WHERE id=?',(name,unit,item))
                            catalog.log(c,u['id'],item,f"Úprava karty {old['code']}: {old['name']} ({old['unit']}) → {name} ({unit})")
                        return self.redirect('/item?id='+str(item)+'&saved=1')
                    elif p=='/item-state':
                        ledger.admin(c,u['id']); item=int(g('item')); active=int(g('active'))
                        if active not in (0,1): raise ValueError('Neplatný stav karty.')
                        if not active and any(q for (i,l),(q,v) in replay(c)[0].items() if i==item): raise ValueError('Nelze deaktivovat kartu s nenulovou zásobou.')
                        c.execute('INSERT INTO item_state VALUES(?,?) ON CONFLICT(item) DO UPDATE SET active=excluded.active',(item,active)); catalog.log(c,u['id'],item,'Aktivní' if active else 'Deaktivováno')
                    elif p=='/minimum':
                        ledger.admin(c,u['id'])
                        item=int(g('item')); w=g('warehouse'); q=number(g('qty'),allow_zero=True)
                        if not c.execute('SELECT 1 FROM locations WHERE warehouse=?',(w,)).fetchone():raise ValueError('Neznámý sklad.')
                        c.execute('INSERT OR REPLACE INTO minimums VALUES(?,?,?)',(item,w,q))
                        maximum=number(g('maximum'),allow_zero=True) if g('maximum') else None
                        if maximum is not None and maximum<q: raise ValueError('Maximum musí být alespoň rovné minimu.')
                        c.execute('DELETE FROM maximums WHERE item=? AND warehouse=?',(item,w))
                        if maximum is not None: c.execute('INSERT INTO maximums VALUES(?,?,?)',(item,w,maximum))
                        catalog.log(c,u['id'],item,'Limity '+w+' · minimum '+fmt(q)+' · maximum '+(fmt(maximum) if maximum is not None else '—'))
                    elif p in ('/items','/locations','/partners'):
                        cols={'/items':('items','code,name,unit'),'/locations':('locations','warehouse,rack,shelf'),'/partners':('partners','name,kind')}[p]; vals=[g(k) for k in cols[1].split(',')]
                        if not all(vals): raise ValueError('Vyplňte všechna pole.')
                        if p=='/items' and c.execute('SELECT 1 FROM profiles WHERE barcode=?',(g('code'),)).fetchone():raise ValueError('Kód již patří jiné kartě.')
                        inserted=c.execute(f'INSERT INTO {cols[0]}({cols[1]}) VALUES({",".join("?" for _ in vals)})',vals)
                        if p=='/items':catalog.log(c,u['id'],inserted.lastrowid,'Založení karty '+g('code'))
                        ledger.audit(c,u['id'],'Založení záznamu '+cols[0])
                    elif p in ('/transfer','/inventory'):
                        if p=='/inventory' and any(re.fullmatch('again[0-9]+',k) and v for k,v in f.items()):
                            raise ValueError('Přepočítejte označené řádky.')
                        rows=[]
                        for i in sorted({int(m.group(1)) for k in f if (m:=re.fullmatch(r'item([0-9]+)',k))}):
                            if not g('item'+str(i)):
                                if any(g(key+str(i)) for key in ('loc','qty','price','target')):raise ValueError('Vyberte díl na každém vyplněném řádku.')
                                continue
                            if not g('qty'+str(i)): raise ValueError(f'Položka {i+1} – doplňte množství, při nulovém stavu zadejte 0.')
                            item=int(g('item'+str(i))); loc=int(g('loc'+str(i))); qty=number(g('qty'+str(i)),allow_zero=p=='/inventory')
                            if p=='/transfer': rows.append((item,loc,int(g('target'+str(i))),qty))
                            else:
                                price=None if not g('price'+str(i)) else number(g('price'+str(i)),allow_zero=True)
                                rows.append((item,loc,qty,price))
                        if p=='/transfer': ledger.transfer(c,g('day'),u['id'],rows)
                        else:
                            if g('confirm')!='yes': raise ValueError('Potvrďte úplnost soupisu.')
                            counting.validate(c,f)

                            c.execute('DELETE FROM draft_counts WHERE warehouse=? AND day=?',(g('warehouse'),g('day')))
                            ledger.inventory(c,g('day'),g('warehouse'),int(g('year')) if g('year') else None,u['id'],rows)
                    elif p=='/cancel': ledger.cancel(c,int(g('doc')),g('day'),g('reason'),u['id'])
                    elif p in ('/close','/backup'):
                        if u['role']!='admin': raise ValueError('Přístup odepřen.')
                        if p=='/close':
                            year=int(g('year'))
                            if not 1900<=year<date.today().year: raise ValueError('Uzavřít lze pouze minulý rok.')
                            ledger.close(c,year,u['id'],lambda:ex.backup(c,DB.parent/'backups'))
                        elif p=='/backup': ex.backup(c,DB.parent/'backups')
                    elif p in ('/receipt','/issue','/receipt-preview','/issue-preview'):
                        if not p.endswith('-preview'): retry=f
                        day=ex.check_day(c,g('day')); kind='P' if p in ('/receipt','/receipt-preview') else 'V'
                        if any(len(values)>1 and re.fullmatch(r'(item|loc|qty|price)[0-9]+',key)
                               for key,values in fields.items()):
                            raise ValueError('Duplicitní pole v řádku dokladu. Zkontrolujte položky.')
                        if day>date.today().isoformat(): raise ValueError('Datum nesmí být v budoucnosti.')
                        if not c.execute('SELECT 1 FROM partners WHERE id=? AND kind=?',(g('partner'),'D' if kind=='P' else 'O')).fetchone(): raise ValueError('Vyberte partnera.')
                        did=c.execute('INSERT INTO docs(num,kind,day,partner,user) VALUES(?,?,?,?,?)',(ex.next_number(c,kind,day),kind,day,g('partner'),u['id'])).lastrowid; count=0
                        reference=g('reference')
                        if len(reference)>80 or any(ord(x)<32 for x in reference):
                            raise ValueError('Číslo objednávky nebo opravy musí být na jednom řádku do 80 znaků.')
                        if reference:
                            c.execute('INSERT INTO document_refs(doc,reference) VALUES(?,?)',(did,reference))
                        for i in sorted({int(m.group(1)) for k in f if (m:=re.fullmatch(r"(?:item|loc|qty|price)([0-9]+)",k))}):
                            if not any(g(k+str(i)) for k in ('item','loc','qty','price')):continue
                            if not g(f'item{i}').isdigit():
                                raise ValueError(f'Položka {i+1} – vyberte díl ze seznamu.')
                            ledger.active_item(c,int(g('item'+str(i))))
                            if not c.execute('SELECT 1 FROM locations WHERE id=?',(g(f'loc{i}'),)).fetchone():
                                raise ValueError(f'Položka {i+1} – vyberte platné umístění.')
                            try:
                                qty=number(g(f'qty{i}'))
                            except (ValueError,InvalidOperation) as e:
                                raise ValueError(f'Položka {i+1} – zadejte kladné množství, nejvýše na tři desetinná místa.') from e
                            try:
                                price=number(g(f'price{i}'),allow_zero=True) if kind=='P' else 0
                            except (ValueError,InvalidOperation) as e:
                                raise ValueError(f'Položka {i+1} – zadejte nezápornou cenu, nejvýše na tři desetinná místa.') from e
                            c.execute('INSERT INTO lines(doc,item,location,qty,price) VALUES(?,?,?,?,?)',(did,g('item'+str(i)),g('loc'+str(i)),qty,price)); count+=1
                        if not count: raise ValueError('Přidejte alespoň jednu položku.')
                        if g('part'):
                            ledger.admin(c,u['id'])
                            purchases.receive(c,g('part'),did)
                        if g('corrects'):
                            source=int(g('corrects')); original=c.execute('SELECT d.kind,o.day FROM docs d JOIN cancellations s ON s.source_doc=d.id JOIN operations o ON o.id=s.operation WHERE d.id=?',(source,)).fetchone()
                            if not original or original['kind']!=kind or day<original['day'] or not g('correction_reason'): raise ValueError('Opravný doklad musí navazovat na storno stejného typu, nejdříve ke dni storna, s důvodem opravy.')
                            c.execute('INSERT INTO corrections VALUES(?,?,?)',(source,did,g('correction_reason')))
                        if p.endswith('-preview'):
                            audit={}
                            replay(c,collect_costs=False,audit=audit,audit_docs={did})
                            html_preview=document_html(reports.document_data(c,did,audit,money,fmt),preview=True)
                            c.rollback()
                            return Response(html_preview,mimetype='text/html',headers={'X-Sklad-Preview':'1'})
                        replay(c)
                        ledger.audit(c,u['id'],'Potvrzení dokladu '+str(did))
                    else: raise ValueError('Neznámá operace.')
            if p in ('/receipt','/issue','/transfer','/inventory','/excel','/close'):
                try:
                    with connect() as bc: ex.backup(bc,DB.parent/'backups')
                except (OSError,sqlite3.Error):
                    return self.render('Doklad byl uložen, ale záloha selhala. Nezadávejte jej znovu.')
            return self.redirect({'/receipt':'/docs','/issue':'/docs','/cancel':'/docs','/transfer':'/docs','/inventory':'/docs','/close':'/docs','/setup':'/','/user-state':'/users','/item-state':'/items','/minimum':'/items'}.get(p,p)+'?saved=1')
        except (ValueError,sqlite3.Error,InvalidOperation,AssertionError,OverflowError,ImportError,zipfile.BadZipFile) as e:
            if p in ('/receipt-preview','/issue-preview'):
                return Response(str(e) if isinstance(e,ValueError) else 'Zkontrolujte zadané údaje.',400,mimetype='text/plain')
            return self.render('Operace nebyla uložena: '+str(e) if isinstance(e,ValueError) else 'Operace nebyla uložena. Zkontrolujte údaje a duplicity.',retry=retry)
    def download(self,data,name,mime):
        return send_file(io.BytesIO(data),mimetype=mime,as_attachment=True,download_name=name,max_age=0)
    def redirect(self,path,token=None):
        response=redirect(path,303)
        if token: response.set_cookie(INSTANCE,token,httponly=True,samesite='Strict')
        elif urlsplit(self.path).path=='/logout': response.delete_cookie(INSTANCE,httponly=True,samesite='Strict')
        return response

@web.before_request
def guard():
    if request.host not in (f'127.0.0.1:{PORT}',f'localhost:{PORT}'):
        return Response('Nepovolený host',403)
    if request.method != 'GET' and (request.headers.get('Origin') not in (None,f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}') or request.headers.get('Sec-Fetch-Site')=='cross-site'):
        return Response('Nepovolený původ požadavku.',403)
    if not request.path.startswith('/backup-api/status/'):
        backups.DB_LOCK.acquire()
        request.environ['sklad.lock']=True

@web.teardown_request
def release(error):
    if request.environ.pop('sklad.lock',False): backups.DB_LOCK.release()

@web.after_request
def secure_headers(response):
    response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
        'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; script-src 'self'; connect-src 'self'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'",
        'Referrer-Policy':'same-origin'})
    return response

@web.route('/',defaults={'path':''},methods=['GET','POST'])
@web.route('/<path:path>',methods=['GET','POST'])
def dispatch(path):
    view=Controller()
    return view.do_GET() if request.method=='GET' else view.do_POST()

import backup_web, excel_web, analytics_web
extra_web.register(web,sys.modules[__name__])
backup_web.register(web,sys.modules[__name__])
excel_web.register(web,sys.modules[__name__])
analytics_web.register(web,sys.modules[__name__])

def main():
    global PORT
    import runtime
    desktop = sys.platform == 'win32' and getattr(sys, 'frozen', False)
    silent = bool(os.environ.get('SKLAD_NO_BROWSER'))
    try:
        with (runtime.desktop_launcher(DB.parent) if desktop and not silent else nullcontext(webbrowser.open)) as launch:
            if launch is None:
                return
            with runtime.InstanceLock(DB.parent):
                init()
                server = runtime.local_server(web, PORT, fallback=desktop and 'SKLAD_PORT' not in os.environ)
                PORT = int(server.effective_port)
                scheduler=backups.Scheduler(DB); scheduler.start()
                try:
                    url = f'http://127.0.0.1:{PORT}/'
                    print(f'SKLAD: {url}')
                    if not silent:
                        launch(url)
                    server.run()
                finally:
                    scheduler.stop()
                    server.close()
    except Exception as e:
        runtime.startup_error(DB.parent,e)
        raise

if __name__=='__main__':
    if sys.argv[1:]==['--copy-original']:
        import runtime
        source=DB.parent.with_name('SKLAD-data')/'sklad.db'
        sys.exit(runtime.prepare_upgrade(source,DB))
    if sys.argv[1:]==['--prepare-upgrade']:
        import runtime
        sys.exit(runtime.prepare_upgrade(DB))
    main()
