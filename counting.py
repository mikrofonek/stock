"""Shared inventory drafts. Only ledger.inventory posts a complete count."""
import json,re,secrets
from html import escape as h
from urllib.parse import urlencode
from datetime import date
from fifo import replay


def basis(c,warehouse,day):
    return str(c.execute("""SELECT COALESCE(MAX(l.id),0) FROM lines l JOIN docs d ON l.doc=d.id
        JOIN locations p ON l.location=p.id WHERE p.warehouse=? AND d.day<=?""",(warehouse,day)).fetchone()[0])


def validate(c,f):
    w=f.get('warehouse','')
    day=date.fromisoformat(f.get('day','')).isoformat()
    if not c.execute('SELECT 1 FROM locations WHERE warehouse=?',(w,)).fetchone():
        raise ValueError('Vyberte sklad.')
    row=c.execute('SELECT revision FROM draft_counts WHERE warehouse=? AND day=?',(w,day)).fetchone()
    if (row[0] if row else '')!=f.get('revision',''):
        raise ValueError('Soupis mezitím změnil jiný uživatel. Obnovte stránku.')
    if f.get('basis') is not None and f['basis']!=basis(c,w,day):
        raise ValueError('Změnil se stav skladu. Obnovte soupis a znovu ověřte množství.')
    return w,day


def save(c,f,uid):
    w,day=validate(c,f)
    content={k:v for k,v in f.items() if k=='year' or re.fullmatch('(qty|item|loc|price|again)[0-9]+',k)}
    if any(len(v)>60 for v in content.values()): raise ValueError('Příliš dlouhý údaj.')
    rev=secrets.token_hex(16)
    c.execute('INSERT OR REPLACE INTO draft_counts(warehouse,day,revision,actor,content) VALUES(?,?,?,?,?)',(w,day,rev,uid,json.dumps(content)))
    return rev


def rows(c,w,day,rack='',shelf=''):
    places={l:(r,s) for l,r,s in c.execute('SELECT id,rack,shelf FROM locations WHERE warehouse=?',(w,))}
    items={i:(code,name,unit) for i,code,name,unit in c.execute('SELECT id,code,name,unit FROM items')}
    result=[]
    for (i,l),(qty,_) in replay(c,day,collect_costs=False)[0].items():
        if not qty or l not in places:continue
        r,s=places[l]
        if (rack and r!=rack) or (shelf and s!=shelf): continue
        result.append((i,l,qty,r,s,*items[i]))
    return sorted(result,key=lambda x:(x[3],x[4],x[5]))


def blank(c,args):
    import reports
    day=date.fromisoformat(args['day']).isoformat()
    w=args['warehouse']
    lines=[(r,s,code,name,unit,'________') for i,l,q,r,s,code,name,unit in rows(c,w,day,args.get('rack'),args.get('shelf'))]
    lines.extend([('','','','','','________')]*4)
    return reports.build('Inventurní soupis · '+day,['Regál','Police','Kód','Materiál','MJ','Spočítáno'],lines,['Sklad: '+w,'Počítal/a: ________________________'],[54,54,94,174,42,87])


def screen(c,w,day,user,app,view,items):
    places={l:(r,s) for l,r,s in c.execute('SELECT id,rack,shelf FROM locations WHERE warehouse=?',(w,))}
    draft=c.execute('SELECT revision,content FROM draft_counts WHERE warehouse=? AND day=?',(w,day)).fetchone()
    data=json.loads(draft[1]) if draft else {}
    saved={}
    for k,i in data.items():
        if k.startswith('item') and i:
            n=k[4:]
            saved[i,data.get('loc'+n,'')]=[data.get(p+n,'') for p in ('qty','price','again')]
    b='<p>Rozpracované soupisy · '
    for wh,d,who in c.execute('SELECT warehouse,day,u.name FROM draft_counts x JOIN users u ON u.id=x.actor ORDER BY x.created DESC'):
        b+='<a href="/inventory?'+h(urlencode({'warehouse':wh,'day':d}))+'">'+h(wh+' '+d+' · '+who)+'</a> · '
    b+='</p>'
    if not w:return b+'<p>Nejprve založte umístění.</p>'
    b+='<div id="count-filter">'
    for n,label in enumerate(('Regál','Police')):
        b+=f'<label>{label}<select id="count-{n}"><option value="">Vše</option>'+''.join(f'<option>{h(v)}</option>' for v in sorted({p[n] for p in places.values()}))+'</select></label>'
    b+='<label><input id="count-disputed" type="checkbox"> Jen k přepočítání</label><a id="count-pdf" href="/inventory.pdf?'+h(urlencode({'warehouse':w,'day':day}))+'">Tisk bez množství (PDF)</a></div>'
    f=''.join(f'<input type="hidden" name="{k}" value="{h(v)}">' for k,v in [('warehouse',w),('day',day),('revision',draft[0] if draft else ''),('basis',basis(c,w,day))])
    import ledger
    f+=app.field('Rok roční inventury (jinak prázdné)','year','number',data.get('year',str(ledger.inventory_year(day) or ''))).replace(' required','')
    f+='<button type="button" id="save-count">Uložit rozpracované</button><span id="count-status" role="status">Změny se průběžně ukládají.</span>'
    def fields(n,values):
        qty,price,again=values
        checked=' checked' if again else ''
        return (app.field('Skutečné množství',f'qty{n}',value=qty)+app.field('Cena přebytku za MJ',f'price{n}',value=price)).replace(' required','')+f'<label><input type="checkbox" name="again{n}" value="1"{checked}> Přepočítat</label><span class="difference"></span></fieldset>'
    counted=rows(c,w,day)
    for n,(i,l,q,r,s,code,name,unit) in enumerate(counted):
        f+=f'<fieldset data-rack="{h(r)}" data-shelf="{h(s)}" data-expected="{q}"><legend>{h(code+" – "+name+" / "+r+" / "+s)}</legend><input type="hidden" name="item{n}" value="{i}"><input type="hidden" name="loc{n}" value="{l}"><p>Evidovaný stav: {app.fmt(q)} {h(unit)}</p>'
        f+=fields(n,saved.pop((str(i),str(l)),['','','']))
    for n,((i,l),values) in enumerate([*saved.items(),(('',''),['','',''])],len(counted)):
        f+='<fieldset data-expected="0"><legend>Další nalezený materiál</legend>'
        f+=app.select('Materiál',f'item{n}',items,i).replace(' required','')
        f+=app.select('Umístění',f'loc{n}',[(k,w+' / '+r+' / '+s) for k,(r,s) in places.items()],l).replace(' required','')
        f+=fields(n,values)
    f+='<button type="button" id="add-row">Přidat položku</button>'
    if user['role']=='admin':
        f+='<label><input type="checkbox" name="confirm" value="yes" required> Potvrzuji úplnost celého skladu včetně skrytých řádků</label>'
    html=view.form('/inventory',f,user)
    return b+html.replace('<button>Uložit</button>','<button>Potvrdit celý sklad</button>' if user['role']=='admin' else '<p>Celý soupis potvrdí administrátor.</p>')

