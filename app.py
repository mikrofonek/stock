import ui
import extensions as ex
import analytics, migration, backups, schema_updates, ledger, accounts
import base64, sys, zipfile, re, json, shutil
import time, collections, sqlite3, os, secrets, hashlib, hmac, html, webbrowser, threading
from pathlib import Path
from datetime import date
from decimal import Decimal, InvalidOperation
from flask import Flask, request, Response, redirect, send_file, session as browser_session
import io
from waitress import serve
from urllib.parse import parse_qs, urlsplit
BASE=Path(__file__).resolve().parent
DISTRIBUTION=json.loads((BASE/'distribution.json').read_text('utf-8')) if (BASE/'distribution.json').exists() else {'variant':'DEVELOPMENT'}
PORT=int(os.environ.get('SKLAD_PORT','8765'))
web=Flask(__name__,static_folder=None)
web.secret_key=secrets.token_bytes(32)
web.config.update(MAX_CONTENT_LENGTH=8_000_000, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict')
def data_directory():
    if os.environ.get('SKLAD_DATA_DIR'): return Path(os.environ['SKLAD_DATA_DIR']).expanduser().resolve()
    if not getattr(sys,'frozen',False): return BASE/'data'
    if sys.platform=='darwin': return Path.home()/'Library'/'Application Support'/('SKLAD-DEMO' if DISTRIBUTION['variant']=='DEMO' else 'SKLAD')
    return Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / ('SKLAD-DEMO-data' if DISTRIBUTION['variant']=='DEMO' else 'SKLAD-data')
DB=data_directory()/'sklad.db'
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
    search='<input type="search" data-item-search placeholder="Hledat kód nebo název…" aria-label="Hledat materiál">' if name.startswith('item') else ''
    return f'<label>{label}'+search+f'<select required name="{name}"><option value="">Vyberte</option>'+''.join(f'<option value="{esc(r[0])}"'+(' selected' if str(r[0])==str(selected) else '')+f'>{esc(r[1])}</option>' for r in rows)+'</select></label>'
class Controller:
    def __init__(self):
        self.path=request.full_path.rstrip("?")
        self.headers=request.headers
        self.rfile=request.stream
    def session(self):
        token=next((x.strip()[4:] for x in self.headers.get('Cookie','').split(';') if x.strip().startswith('sid=')), '')
        u=SESS.get(token)
        if u and time.monotonic()-u['last']>3600: SESS.pop(token,None); u=None
        if u:
            with connect() as c:
                current=c.execute('SELECT u.role,COALESCE(s.active,1) active,COALESCE(s.must_change,0) must_change FROM users u LEFT JOIN user_state s ON s.user=u.id WHERE u.id=?',(u['id'],)).fetchone()
            if not current or not current['active']: SESS.pop(token,None); u=None
            else: u.update(role=current['role'],must_change=current['must_change'],last=time.monotonic())
        return token,u
    def send(self,body,status=200,cookie=None):
        response=Response(body,status=status,content_type='text/html; charset=utf-8')
        if cookie: response.headers['Set-Cookie']=cookie
        return response
    def page(self,body,user=None,error='',cookie=None):
        nav=''
        if user:
            links=[('/','⌂  Přehled'),('/receipt','↓  Příjemky'),('/issue','↑  Výdejky'),('/items','□  Skladové karty'),('/locations','▤  Sklady a umístění'),('/partners','♧  Partneři'),('/stock','▥  Stav skladu k datu'),('/docs','▧  Historie dokladů')]
            links.extend([('/analytics','Statistiky a analýzy'),('/manual','Nápověda'),('/password','Moje heslo')]); links.extend([('/transfer','↔ Převodky'),('/inventory','Inventury')])
            if user['role']=='admin': links.extend([('/users','♙ Uživatelé'),('/close','Uzávěrky'),('/excel','Import / Export'),('/backup','Zálohy')])
            nav='<aside><div class="brand">'+ui.brand()+'</div><nav>'+''.join(f'<a class="{"active" if urlsplit(self.path).path==p else ""}" href="{p}">{n}</a>' for p,n in links)+'</nav><form method="post" action="/logout"><input type="hidden" name="csrf" value="'+user['csrf']+'"><button>Odhlásit se</button></form></aside>'
        return self.send('<!doctype html><html lang="cs"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>SKLAD 0.9-dev</title><style>'+ (BASE/'static/style.css').read_text(encoding='utf-8')+'</style><script src="/theme.js" defer></script><script src="/rows.js" defer></script></head><body>'+nav+'<main class="'+('workspace' if user else 'login')+'">'+('' if user else ui.brand())+'<header><span>SKLAD 0.9-dev '+('DEMO ' if DISTRIBUTION['variant']=='DEMO' else '')+'· '+esc(date.today().strftime('%d.%m.%Y'))+'</span><button id="theme" type="button">◐ Noční režim</button></header>'+('<p role="alert" class="error">'+esc(error)+'</p>' if error else '')+('<p style="color:#168b65">Data byla úspěšně uložena.</p>' if 'saved=1' in self.path else '')+body+'</main></body></html>',cookie=cookie)
    def form(self,action,body,user=None): return f'<form method="post" action="{action}">'+f'<input type="hidden" name="csrf" value="{user["csrf"] if user else browser_session.setdefault("csrf",secrets.token_urlsafe(32))}">'+body+'<button>Uložit</button></form>'
    def valid_host(self):
        return self.headers.get('Host') in (f'127.0.0.1:{PORT}',f'localhost:{PORT}')
    def do_GET(self):
        if not self.valid_host(): return self.send('Nepovolený host',403)
        if self.path in ('/theme.js','/import.js','/rows.js','/backup.js'):
            return send_file(BASE/'static'/self.path[1:],mimetype='application/javascript')
        try: return self.render()
        except (ValueError, KeyError, ImportError): self.send('Neplatné datum nebo parametr.',400)
    def render(self,error=''):
        p=urlsplit(self.path).path; _,u=self.session()
        with connect() as c:
            if not c.execute('SELECT 1 FROM users').fetchone(): return self.page('<h1>První spuštění – založení administrátora</h1>'+self.form('/setup',field('Jméno','name')+field('Heslo (min. 8 znaků)','password','password'))+self.restore_form(),error=error)
            if not u:return self.page('<h1>Přihlášení</h1>'+self.form('/login',field('Uživatel','name')+field('Heslo','password','password')),error=error)
            if u.get('must_change') and p not in ('/password','/logout'): return self.redirect('/password')
            b=''
            if p=='/':
                stock,costs=replay(c,date.today().isoformat()); items={r['id']:r for r in c.execute('SELECT * FROM items')}; locs={r['id']:r for r in c.execute('SELECT * FROM locations')}; total=sum(v for q,v in stock.values()); counts=[len(items),len({r['warehouse'] for r in locs.values()}),c.execute("SELECT COUNT(*) FROM docs WHERE kind='P' AND day LIKE ? AND id NOT IN (SELECT doc FROM operation_docs)",(str(date.today().year)+'%',)).fetchone()[0],c.execute("SELECT COUNT(*) FROM docs WHERE kind='V' AND day LIKE ? AND id NOT IN (SELECT doc FROM operation_docs)",(str(date.today().year)+'%',)).fetchone()[0]]
                b='<h1>Přehled skladu</h1>'+ui.tiles()+'<div class="metrics">'+''.join(f'<section><small>{label}</small><strong>{esc(val)}</strong></section>' for label,val in zip(['Hodnota skladu bez DPH','Počet položek','Počet skladů','Příjemky (rok)','Výdejky (rok)'],[money(total)]+counts))+'</div>'
                search=parse_qs(urlsplit(self.path).query).get('q',[''])[0]; rows=[]; warehouses={}
                for (i,l),(q,v) in stock.items():
                    if not q: continue
                    it,lo=items[i],locs[l]; warehouses[lo['warehouse']]=warehouses.get(lo['warehouse'],0)+v
                    if search.casefold() in (it['code']+' '+it['name']).casefold(): rows.append([it['code'],it['name'],lo['warehouse'],lo['rack']+' / '+lo['shelf'],fmt(q)+' '+it['unit']])
                recent=list(c.execute('SELECT d.num,d.day,d.kind FROM docs d WHERE d.id NOT IN (SELECT doc FROM operation_docs) UNION ALL SELECT num,day,kind FROM operations ORDER BY day DESC LIMIT 5'))
                b+='<form class="search" method="get"><input aria-label="Hledat materiál" name="q" placeholder="Hledat materiál, kód nebo název…" value="'+esc(search)+'"><button>Hledat</button></form><div class="dashboard"><section><h2>Stav skladu – vybrané položky</h2>'+table(['Kód','Materiál','Sklad','Umístění','Množství'],rows[:15])+'<a href="/stock">Zobrazit celý sklad →</a></section><section><h2>Poslední pohyby</h2>'+table(['Doklad','Datum','Typ'],[(r[0],r[1],{'P':'Příjemka','V':'Výdejka','T':'Převodka','I':'Inventura','S':'Storno','U':'Uzávěrka'}[r[2]]) for r in recent])+'<a href="/docs">Všechny pohyby →</a></section></div><div class="dashboard"><section><h2>Hodnota podle skladů</h2>'+table(['Sklad','Hodnota'],[(k,money(v)) for k,v in sorted(warehouses.items())])+'</section><section><h2>Rychlé sestavy</h2><p><a href="/stock">Stav skladu k datu →</a></p><p><a href="/docs">Pohyby materiálu →</a></p></section></div>'
            elif p in ('/transfer','/inventory'):
                args=parse_qs(urlsplit(self.path).query); get=lambda k,d='':args.get(k,[d])[0]
                items=list(c.execute("SELECT i.id,i.code||' – '||i.name FROM items i LEFT JOIN item_state s ON s.item=i.id WHERE COALESCE(s.active,1)=1 ORDER BY i.name")); loc=list(c.execute("SELECT id,warehouse||' / '||rack||' / '||shelf FROM locations"))
                day=get('day',date.today().isoformat()); f=field('Termín inventury' if p=='/inventory' else 'Datum','day','date',day)
                b='<h1>'+('Převodka' if p=='/transfer' else 'Inventura celého skladu')+'</h1>'
                if p=='/transfer':
                    for i in range(1):
                        f+='<fieldset><legend>Položka '+str(i+1)+'</legend>'+select('Materiál',f'item{i}',items)+select('Výchozí umístění',f'loc{i}',loc)+select('Cílové umístění',f'target{i}',loc)+field('Množství',f'qty{i}')+'</fieldset>'
                    f+='<button type="button" id="add-row">Přidat položku</button>'
                else:
                    warehouses=[r[0] for r in c.execute('SELECT DISTINCT warehouse FROM locations ORDER BY warehouse')]; warehouse=get('warehouse',warehouses[0] if warehouses else '')
                    b+='<form method="get">'+select('Sklad','warehouse',[(w,w) for w in warehouses],warehouse)+field('Termín inventury','day','date',day)+'<button>Připravit soupis</button></form><p>Sklad: '+esc(warehouse)+'. Vyplňte skutečně spočítané množství; přebytek oceňte pořizovací cenou. Po inventuře provoz pokračuje.</p>'
                    f+='<input type="hidden" name="warehouse" value="'+esc(warehouse)+'">'+field('Rok roční inventury (mimo roční inventuru prázdné)','year','number',get('year',str(ledger.inventory_year(day) or ''))).replace(' required','')
                    local=[(i,l,q) for (i,l),(q,v) in replay(c,day)[0].items() if q and c.execute('SELECT warehouse FROM locations WHERE id=?',(l,)).fetchone()[0]==warehouse]
                    for n,(i,l,q) in enumerate(local):
                        name=c.execute('SELECT code,name FROM items WHERE id=?',(i,)).fetchone(); place=c.execute("SELECT rack||' / '||shelf FROM locations WHERE id=?",(l,)).fetchone()[0]
                        f+='<fieldset><legend>'+esc(name[0]+' – '+name[1]+' / '+place)+'</legend><input type="hidden" name="item'+str(n)+'" value="'+str(i)+'"><input type="hidden" name="loc'+str(n)+'" value="'+str(l)+'"><p>Evidovaný stav: '+fmt(q)+'</p>'+field('Skutečné množství','qty'+str(n),value=fmt(q))+field('Cena přebytku za MJ','price'+str(n),value='0')+'</fieldset>'
                    # Additional surplus rows use the same searchable material selector.
                    n=len(local)
                    f+='<fieldset><legend>Další nalezený materiál (nepovinné)</legend>'+select('Materiál',f'item{n}',items).replace(' required','')+select('Umístění',f'loc{n}',[(l,nm) for l,nm in loc if c.execute('SELECT warehouse FROM locations WHERE id=?',(l,)).fetchone()[0]==warehouse]).replace(' required','')+field('Skutečné množství',f'qty{n}').replace(' required','')+field('Cena přebytku za MJ',f'price{n}').replace(' required','')+'</fieldset><button type="button" id="add-row">Přidat položku</button>'
                    f+='<label><input type="checkbox" required name="confirm" value="yes">Potvrzuji úplnost inventurního soupisu celého skladu</label>'
                b+=self.form(p,f,u)
            elif p in ('/close','/excel','/backup') and u['role']=='admin':
                if p=='/close': b='<h1>Roční uzávěrky</h1>'+self.form(p,field('Rok','year','number',str(date.today().year-1)),u)+table(['Rok','Vytvořeno'],c.execute('SELECT year,created FROM closures'))
                elif p=='/backup':
                    b='<h1>Zálohování</h1><p>Automatická záloha každou hodinu při spuštěné aplikaci. Retence 30 dní.</p>'+('<p role="alert" class="error">'+esc((DB.parent/'backup-error.txt').read_text('utf-8'))+'</p>' if (DB.parent/'backup-error.txt').exists() else '')+self.form(p,'<p>Vytvořit lokální zálohu databáze.</p>',u).replace('>Uložit<','>Vytvořit zálohu<')
                    b+=self.form('/portable-export',field('Heslo přenosné zálohy','password','password'),u).replace('>Uložit<','>Exportovat šifrovanou zálohu<')+self.restore_form(u)
                    for f in sorted((DB.parent/'backups').glob('sklad-*.db'),reverse=True):
                        b+='<p>'+esc(f.name)+' <a href="/backup-download?name='+esc(f.name)+'">Stáhnout zálohu</a></p>'
                else: b='<h1>Excel</h1><p><a href="/template.xlsx">Šablony pro import</a> · <a href="/export.xlsx">Kompletní export</a></p><p>Karty, partneři, umístění, počáteční zásoby, P/V/T a inventurní soupisy. Nejprve se zobrazí náhled a chyby. Maximum 5 MB; rozbalený obsah 100 MB.</p><form method="post" action="/excel" enctype="multipart/form-data"><input type="hidden" name="csrf" value="'+u['csrf']+'"><label>Soubor Excel<input name="file" type="file" accept=".xlsx" required></label><button>Zkontrolovat a zobrazit náhled</button></form>'
            elif p in ('/export.xlsx','/template.xlsx') and u['role']=='admin':
                import workbooks
                return self.download(workbooks.export(c,p=='/template.xlsx'),'sklad.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            elif p=='/operation-pdf':
                import reports
                oid=int(parse_qs(urlsplit(self.path).query)['id'][0]); return self.download(reports.operation(c,oid,money,fmt),'protokol.pdf','application/pdf')
            elif p=='/pdf':
                did=int(parse_qs(urlsplit(self.path).query)['id'][0]); return self.download(ex.pdf(c,did,replay(c)[1],money,fmt,BASE),'doklad.pdf','application/pdf')
            elif p=='/items': b='<h1>Skladové karty</h1>'+self.form(p,field('Kód','code')+field('Název','name')+field('Měrná jednotka','unit',value='ks'),u)+table(['Kód','Název','MJ'],c.execute('SELECT code,name,unit FROM items ORDER BY name'))
            elif p=='/locations': b='<h1>Sklady, regály a police</h1>'+self.form(p,field('Sklad','warehouse')+field('Regál','rack')+field('Police','shelf'),u)+table(['Sklad','Regál','Police'],c.execute('SELECT warehouse,rack,shelf FROM locations'))
            elif p=='/partners': b='<h1>Dodavatelé a odběratelé</h1>'+self.form(p,field('Název','name')+select('Typ','kind',[('D','Dodavatel'),('O','Odběratel')]),u)+table(['Název','Typ'],c.execute("SELECT name,CASE kind WHEN 'D' THEN 'Dodavatel' ELSE 'Odběratel' END FROM partners"))
            elif p in ('/receipt','/issue'):
                receipt=p=='/receipt'; items=list(c.execute("SELECT i.id,i.code||' – '||i.name FROM items i LEFT JOIN item_state s ON s.item=i.id WHERE COALESCE(s.active,1)=1 ORDER BY i.name")); loc=list(c.execute("SELECT id,warehouse||' / '||rack||' / '||shelf FROM locations")); partners=list(c.execute('SELECT id,name FROM partners WHERE kind=?',('D' if receipt else 'O',)))
                b='<h1>'+('Příjemka' if receipt else 'Výdejka')+'</h1><p>Další položky přidáte tlačítkem. Nepoužité řádky ponechte prázdné.</p>'; f=field('Datum pohybu','day','date',date.today().isoformat())+select('Partner','partner',partners)
                for i in range(5): f+='<fieldset><legend>Položka '+str(i+1)+'</legend>'+ (select('Materiál',f'item{i}',items)+select('Umístění',f'loc{i}',loc)+field('Množství',f'qty{i}')+(field('Cena za MJ bez DPH',f'price{i}') if receipt else '')).replace(' required','')+'</fieldset>'
                corrected=parse_qs(urlsplit(self.path).query).get('corrects',[''])[0]
                if corrected:
                    source=int(corrected); old=c.execute('SELECT num FROM docs WHERE id=?',(source,)).fetchone()
                    if not old: raise ValueError('Původní doklad neexistuje.')
                    f+='<input type="hidden" name="corrects" value="'+str(source)+'"><p>Opravný doklad k '+esc(old['num'])+'</p>'+field('Důvod opravy','correction_reason')
                b+=self.form(p,f+'<button type="button" id="add-row">Přidat položku</button>',u)
            elif p=='/stock':
                day=parse_qs(urlsplit(self.path).query).get('day',[date.today().isoformat()])[0]; date.fromisoformat(day); stock,_=replay(c,day); rows=[]
                for (i,l),(q,v) in stock.items():
                    if q: rows.append([c.execute('SELECT name FROM items WHERE id=?',(i,)).fetchone()[0],c.execute("SELECT warehouse||' / '||rack||' / '||shelf FROM locations WHERE id=?",(l,)).fetchone()[0],fmt(q)])
                b='<h1>Stav skladu k datu</h1><p>Množství podle umístění, finanční hodnota podle skladu a materiálu.</p><form>'+field('Datum','day','date',day)+'<button>Zobrazit</button></form>'+table(['Materiál','Umístění','Množství'],rows)+'<h2>Celkem: '+money(sum(v for q,v in stock.values()))+'</h2>'
                totals=collections.defaultdict(int)
                for (i,l),(q,v) in stock.items():
                    if q: totals[(i,c.execute('SELECT warehouse FROM locations WHERE id=?',(l,)).fetchone()[0])]+=v
                b+=table(['Materiál','Sklad','Hodnota bez DPH'],[(c.execute('SELECT name FROM items WHERE id=?',(i,)).fetchone()[0],w,money(v)) for (i,w),v in totals.items()])
            elif p=='/docs':
                b='<h1>Historie dokladů</h1>'; _,costs=replay(c)
                args=parse_qs(urlsplit(self.path).query); cursor_day=args.get('before_day',['9999-12-31'])[0]; cursor_id=int(args.get('before_id',[str(2**63-1)])[0]); documents=list(c.execute('SELECT * FROM docs WHERE (day,id)<(?,?) AND id NOT IN (SELECT doc FROM operation_docs) ORDER BY day DESC,id DESC LIMIT 50',(cursor_day,cursor_id)))
                for d in documents:
                    b+='<section><h2>'+esc(d['num'])+' | '+esc(d['day'])+'</h2><a href="/pdf?id='+str(d['id'])+'">Stáhnout PDF</a>'+table(['Materiál','Množství','Hodnota bez DPH'],[(r['name'],fmt(r['qty']),money(costs[r['id']])) for r in c.execute('SELECT l.*,i.name FROM lines l JOIN items i ON i.id=l.item WHERE doc=?',(d['id'],))])+'</section>'
                if len(documents)==50: b+='<p><a href="/docs?before_day='+esc(documents[-1]['day'])+'&amp;before_id='+str(documents[-1]['id'])+'">Starší doklady →</a></p>'
                b+='<h2>Převodky, inventury, storna a uzávěrky</h2>'
                for op in c.execute('SELECT * FROM operations ORDER BY day DESC,id DESC LIMIT 100'):
                    b+='<section><a href="/operation-pdf?id='+str(op['id'])+'">'+esc(op['num'])+' · PDF</a><p>'+esc(op['day']+' '+op['reason'])+'</p></section>'
                if u['role']=='admin':
                    b+='<h2>Řízené storno</h2>'+''.join('<p><a href="/cancel?id='+str(d['id'])+'">Stornovat '+esc(d['num'])+'</a></p>' for d in c.execute("SELECT * FROM docs WHERE id NOT IN (SELECT source_doc FROM cancellations) AND (id NOT IN (SELECT doc FROM operation_docs) OR id IN (SELECT od.doc FROM operation_docs od JOIN operations o ON o.id=od.operation WHERE o.kind='T')) ORDER BY day DESC,id DESC LIMIT 100"))
                b+='<h2>Opravné doklady</h2>'+''.join('<p><a href="'+('/receipt' if d['kind']=='P' else '/issue')+'?corrects='+str(d['id'])+'">Vytvořit opravu '+esc(d['num'])+'</a></p>' for d in c.execute('SELECT d.* FROM docs d JOIN cancellations s ON s.source_doc=d.id WHERE d.id NOT IN (SELECT source_doc FROM corrections) AND d.id NOT IN (SELECT doc FROM operation_docs)'))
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
                b+=table(['Umístění','Množství'],[(c.execute("SELECT warehouse||' / '||rack||' / '||shelf FROM locations WHERE id=?",(l,)).fetchone()[0],fmt(q)+' '+it['unit']) for (i,l),(q,v) in stock.items() if i==item])
                b+='<h2>Pohyby a původ FIFO vrstev</h2>'
                for r in c.execute('SELECT d.num,d.day,d.kind,l.id,l.qty FROM lines l JOIN docs d ON d.id=l.doc WHERE l.item=? ORDER BY d.day DESC,d.id DESC,l.id LIMIT 200',(item,)):
                    b+='<section><h2>'+esc(r['num']+' · '+r['day'])+'</h2>'+table(['Pohyb','Množství','Hodnota FIFO'],[(r['kind'],fmt(r['qty']),money(costs[r['id']]))])+table(['Původní příjemka','Datum','Množství','Pořizovací cena / MJ'],[(c.execute('SELECT num FROM docs WHERE id=?',(origin[1],)).fetchone()[0],origin[0],fmt(q),fmt(price)+' Kč') for origin,price,q in audit[r['id']]])+'</section>'
            elif p=='/audit' and u['role']=='admin':
                cursor=int(parse_qs(urlsplit(self.path).query).get('before',['9223372036854775807'])[0]); rows=list(c.execute('SELECT a.id,u.name,a.action,a.created FROM admin_audit a LEFT JOIN users u ON u.id=a.actor WHERE a.id<? ORDER BY a.id DESC LIMIT 100',(cursor,)))
                b='<h1>Auditní přehled</h1>'+table(['ID','Uživatel','Operace','Čas'],rows)
                if len(rows)==100: b+='<p><a href="/audit?before='+str(rows[-1]['id'])+'">Starší záznamy →</a></p>'
            elif p=='/manual':
                manuals={'user':('Uživatelská příručka','USER_MANUAL.md'),'admin':('Administrátorská příručka','ADMIN_MANUAL.md'),'technical':('Technická dokumentace','TECHNICAL.md'),'database':('Databázový model','DATABASE.md')}
                section=parse_qs(urlsplit(self.path).query).get('section',['user'])[0]
                if section not in manuals: raise ValueError('Příručka neexistuje.')
                title,file=manuals[section]; b='<h1>'+title+'</h1><p>'+ ' · '.join('<a href="/manual?section='+key+'">'+title+'</a>' for key,(title,file) in manuals.items())+'</p><pre style="white-space:pre-wrap">'+esc((BASE/'docs'/manuals[section][1]).read_text(encoding='utf-8'))+'</pre>'
            elif p=='/password': b='<h1>Moje heslo</h1>'+self.form(p,field('Současné heslo','old','password')+field('Nové heslo','password','password'),u)
            elif p=='/backup-download' and u['role']=='admin':
                name=parse_qs(urlsplit(self.path).query).get('name',[''])[0]; f=DB.parent/'backups'/name
                if Path(name).name!=name or not name.startswith('sklad-') or f.suffix!='.db' or not f.is_file(): raise ValueError('Neplatná záloha')
                return send_file(f,as_attachment=True,download_name=name,mimetype='application/octet-stream')
            elif p=='/users' and u['role']=='admin': b='<h1>Uživatelé</h1>'+self.form(p,field('Jméno','name')+field('Dočasné heslo (min. 8 znaků)','password','password')+select('Role','role',[('worker','Skladník'),('admin','Administrátor')]),u)+table(['Jméno','Role','Aktivní','Změna hesla'],c.execute("SELECT u.name,CASE u.role WHEN 'admin' THEN 'Administrátor' ELSE 'Skladník' END,CASE COALESCE(s.active,1) WHEN 1 THEN 'Ano' ELSE 'Ne' END,CASE COALESCE(s.must_change,0) WHEN 1 THEN 'Ano' ELSE 'Ne' END FROM users u LEFT JOIN user_state s ON s.user=u.id"))
            else:b='<h1>Stránka není dostupná</h1>'
            if p=='/items':
                b+='<h2>Detail materiálu</h2><ul>'+''.join('<li><a href="/item?id='+str(r['id'])+'">'+esc(r['code']+' – '+r['name'])+'</a></li>' for r in c.execute('SELECT * FROM items ORDER BY name'))+'</ul>'
            if p=='/items' and u['role']=='admin':
                b+='<h2>Aktivace karty</h2>'+self.form('/item-state',select('Materiál','item',c.execute('SELECT id,name FROM items'))+select('Stav','active',[(1,'Aktivní'),(0,'Deaktivovaný')]),u)
                b+='<h2>Minimální zásoba</h2>'+self.form('/minimum',select('Materiál','item',c.execute('SELECT id,name FROM items'))+select('Sklad','warehouse',[(r[0],r[0]) for r in c.execute('SELECT DISTINCT warehouse FROM locations')])+field('Minimum','qty'),u)
            if p=='/users' and u['role']=='admin':
                b+='<p><a href="/audit">Úplný auditní přehled →</a></p>'
                b+='<h2>Role a aktivace účtu</h2>'+self.form('/user-state',select('Uživatel','target',c.execute('SELECT id,name FROM users'))+select('Role','role',[('worker','Skladník'),('admin','Administrátor')])+select('Stav','active',[(1,'Aktivní'),(0,'Deaktivovaný')]),u)
                b+='<h2>Změna hesla uživatele</h2>'+self.form('/reset-password',select('Uživatel','target',c.execute('SELECT id,name FROM users'))+field('Nové heslo','password','password'),u)
                b+=table(['Kdo','Operace','Čas'],c.execute('SELECT actor,action,created FROM admin_audit ORDER BY id DESC LIMIT 50'))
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
        try:
            size=int(self.headers.get('Content-Length','0')); 
            if not 0<size<8000000: return self.send('Neplatná velikost požadavku',413)
            f={k:v[0] for k,v in parse_qs(self.rfile.read(size).decode(),keep_blank_values=True).items()}; g=lambda k:f.get(k,'').strip()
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
                    if p=='/logout': SESS.pop(token,None); return self.redirect('/')
                    if u.get('must_change') and p!='/password': raise ValueError('Nejprve změňte dočasné heslo.')
                    if p in ('/password','/reset-password'):
                        if p=='/reset-password' and u['role']!='admin': raise ValueError('Přístup odepřen.')
                        target=int(g('target')) if p=='/reset-password' else u['id']
                        accounts.change_password(c,target,g('password'),u['id'],password,None if p=='/reset-password' else g('old'))
                        c.commit()
                        for key,session in list(SESS.items()):
                            if session['id']==target: SESS.pop(key,None)
                        return self.redirect('/users?saved=1' if p=='/reset-password' and target!=u['id'] else '/')
                    elif p=='/user-state':
                        target=int(g('target')); accounts.update(c,target,g('role'),int(g('active')),u['id'])
                        for key,session in list(SESS.items()):
                            if session['id']==target: SESS.pop(key,None)
                    elif p=='/item-state':
                        ledger.admin(c,u['id']); item=int(g('item')); active=int(g('active'))
                        if active not in (0,1): raise ValueError('Neplatný stav karty.')
                        if not active and any(q for (i,l),(q,v) in replay(c)[0].items() if i==item): raise ValueError('Nelze deaktivovat kartu s nenulovou zásobou.')
                        c.execute('INSERT INTO item_state VALUES(?,?) ON CONFLICT(item) DO UPDATE SET active=excluded.active',(item,active)); ledger.audit(c,u['id'],'Změna aktivace karty '+str(item))
                    elif p=='/minimum':
                        ledger.admin(c,u['id']); q=0 if g('qty')=='0' else number(g('qty')); c.execute('INSERT INTO minimums VALUES(?,?,?) ON CONFLICT(item,warehouse) DO UPDATE SET quantity=excluded.quantity',(int(g('item')),g('warehouse'),q))
                    elif p in ('/items','/locations','/partners'):
                        cols={'/items':('items','code,name,unit'),'/locations':('locations','warehouse,rack,shelf'),'/partners':('partners','name,kind')}[p]; vals=[g(k) for k in cols[1].split(',')]
                        if not all(vals): raise ValueError('Vyplňte všechna pole.')
                        c.execute(f'INSERT INTO {cols[0]}({cols[1]}) VALUES({",".join("?" for _ in vals)})',vals)
                        ledger.audit(c,u['id'],'Založení záznamu '+cols[0])
                    elif p in ('/transfer','/inventory'):
                        rows=[]
                        for i in sorted({int(m.group(1)) for k in f if (m:=re.fullmatch(r'item([0-9]+)',k))}):
                            if not g('item'+str(i)): continue
                            item=int(g('item'+str(i))); loc=int(g('loc'+str(i))); qty=0 if Decimal(g('qty'+str(i)).replace(',','.'))==0 else number(g('qty'+str(i)))
                            if p=='/transfer': rows.append((item,loc,int(g('target'+str(i))),qty))
                            else:
                                price=None if not g('price'+str(i)) else number(g('price'+str(i)),allow_zero=True)
                                rows.append((item,loc,qty,price))
                        if p=='/transfer': ledger.transfer(c,g('day'),u['id'],rows)
                        else:
                            if g('confirm')!='yes': raise ValueError('Potvrďte úplnost soupisu.')
                            ledger.inventory(c,g('day'),g('warehouse'),int(g('year')) if g('year') else None,u['id'],rows)
                    elif p=='/cancel': ledger.cancel(c,int(g('doc')),g('day'),g('reason'),u['id'])
                    elif p in ('/close','/backup'):
                        if u['role']!='admin': raise ValueError('Přístup odepřen.')
                        if p=='/close':
                            year=int(g('year'))
                            if not 1900<=year<date.today().year: raise ValueError('Uzavřít lze pouze minulý rok.')
                            ledger.close(c,year,u['id'],lambda:ex.backup(c,DB.parent/'backups'))
                        elif p=='/backup': ex.backup(c,DB.parent/'backups')
                    elif p in ('/receipt','/issue'):
                        day=ex.check_day(c,g('day')); kind='P' if p=='/receipt' else 'V'
                        if day>date.today().isoformat(): raise ValueError('Datum nesmí být v budoucnosti.')
                        if not c.execute('SELECT 1 FROM partners WHERE id=? AND kind=?',(g('partner'),'D' if kind=='P' else 'O')).fetchone(): raise ValueError('Vyberte partnera.')
                        did=c.execute('INSERT INTO docs(num,kind,day,partner,user) VALUES(?,?,?,?,?)',(ex.next_number(c,kind,day),kind,day,g('partner'),u['id'])).lastrowid; count=0
                        for i in sorted({int(m.group(1)) for k in f if (m:=re.fullmatch(r"(?:item|loc|qty|price)([0-9]+)",k))}):
                            if not any(g(k+str(i)) for k in ('item','loc','qty','price')):continue
                            ledger.active_item(c,int(g('item'+str(i))))
                            qty=number(g('qty'+str(i))); price=number(g('price'+str(i)),allow_zero=True) if kind=='P' else 0
                            c.execute('INSERT INTO lines(doc,item,location,qty,price) VALUES(?,?,?,?,?)',(did,g('item'+str(i)),g('loc'+str(i)),qty,price)); count+=1
                        if not count: raise ValueError('Přidejte alespoň jednu položku.')
                        if g('corrects'):
                            source=int(g('corrects')); original=c.execute('SELECT d.kind,o.day FROM docs d JOIN cancellations s ON s.source_doc=d.id JOIN operations o ON o.id=s.operation WHERE d.id=?',(source,)).fetchone()
                            if not original or original['kind']!=kind or day<original['day'] or not g('correction_reason'): raise ValueError('Opravný doklad musí navazovat na storno stejného typu, nejdříve ke dni storna, s důvodem opravy.')
                            c.execute('INSERT INTO corrections VALUES(?,?,?)',(source,did,g('correction_reason')))
                        replay(c)
                        ledger.audit(c,u['id'],'Potvrzení dokladu '+str(did))
                    else: raise ValueError('Neznámá operace.')
            if p in ('/receipt','/issue','/transfer','/inventory','/excel','/close'):
                try:
                    with connect() as bc: ex.backup(bc,DB.parent/'backups')
                except (OSError,sqlite3.Error):
                    return self.render('Doklad byl uložen, ale záloha selhala. Nezadávejte jej znovu.')
            return self.redirect({'/receipt':'/docs','/issue':'/docs','/cancel':'/docs','/transfer':'/docs','/inventory':'/docs','/close':'/docs','/setup':'/','/user-state':'/users','/item-state':'/items','/minimum':'/items'}.get(p,p)+'?saved=1')
        except (ValueError,sqlite3.Error,InvalidOperation,AssertionError,OverflowError,ImportError,zipfile.BadZipFile) as e: return self.render('Operace nebyla uložena: '+str(e) if isinstance(e,ValueError) else 'Operace nebyla uložena. Zkontrolujte údaje a duplicity.')
    def download(self,data,name,mime):
        return send_file(io.BytesIO(data),mimetype=mime,as_attachment=True,download_name=name,max_age=0)
    def redirect(self,path,token=None):
        response=redirect(path,303)
        if token: response.set_cookie('sid',token,httponly=True,samesite='Strict')
        elif urlsplit(self.path).path=='/logout': response.delete_cookie('sid',httponly=True,samesite='Strict')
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
backup_web.register(web,sys.modules[__name__])
excel_web.register(web,sys.modules[__name__])
analytics_web.register(web,sys.modules[__name__])

def main():
    import runtime
    try:
        with runtime.InstanceLock(DB.parent):
            init()
            scheduler=backups.Scheduler(DB); scheduler.start()
            print(f'SKLAD: http://127.0.0.1:{PORT}')
            if not os.environ.get('SKLAD_NO_BROWSER'):
                threading.Timer(.5,lambda:webbrowser.open(f'http://127.0.0.1:{PORT}')).start()
            try: serve(web,host='127.0.0.1',port=PORT,threads=4,max_request_body_size=8_000_000)
            finally: scheduler.stop()
    except Exception as e:
        runtime.startup_error(DB.parent,e)
        raise

if __name__=='__main__': main()
