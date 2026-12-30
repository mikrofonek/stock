"""Objednávky nemění stav. Ten se mění pouze standardní příjemkou."""
from collections import defaultdict
from datetime import date
from html import escape as h
import ledger
from fifo import replay


def lines(c):
    return [dict(r) for r in c.execute("""SELECT l.*,o.supplier,o.closed,i.code,i.name,i.unit,p.name vendor,
        l.qty-COALESCE((SELECT SUM(x.qty) FROM purchase_receipts pr JOIN lines x ON x.doc=pr.doc
        JOIN purchase_lines anchor ON anchor.id=pr.part JOIN locations loc ON loc.id=x.location
        WHERE anchor.ordering=l.ordering AND x.item=l.item AND loc.warehouse=l.warehouse
        AND NOT EXISTS(SELECT 1 FROM cancellations WHERE source_doc=pr.doc)),0) remaining
        FROM purchase_lines l JOIN purchase_orders o ON o.id=l.ordering JOIN items i ON i.id=l.item
        JOIN partners p ON p.id=o.supplier ORDER BY l.ordering DESC,l.id""")]


def proposals(c):
    onhand=defaultdict(int)
    locs=dict(c.execute('SELECT id,warehouse FROM locations'))
    for (i,l),(qty,_) in replay(c,date.today().isoformat(),collect_costs=False)[0].items():
        onhand[i,locs[l]]+=qty
    pending=defaultdict(int)
    for r in lines(c):
        if not r['closed']: pending[r['item'],r['warehouse']]+=r['remaining']
    result=[]
    for row in c.execute("""SELECT m.item,m.warehouse,m.quantity minimum,COALESCE(x.quantity,m.quantity) maximum,
        i.name,i.code,i.unit,p.supplier,d.name vendor FROM minimums m JOIN items i ON i.id=m.item
        LEFT JOIN maximums x ON x.item=m.item AND x.warehouse=m.warehouse
        LEFT JOIN profiles p ON p.item=m.item LEFT JOIN partners d ON d.id=p.supplier
        LEFT JOIN item_state s ON s.item=m.item WHERE COALESCE(s.active,1)=1 ORDER BY d.name,i.code,m.warehouse"""):
        r=dict(row)
        key=r['item'],r['warehouse']
        r.update(stock=onhand[key],pending=pending[key])
        r['need']=r['maximum']-r['stock']-r['pending']
        if r['stock']<r['minimum'] and r['need']>0: result.append(r)
    return result


def create(c,user,f,number):
    ledger.admin(c,user)
    if f.get('close'):
        oid=int(f['close'])
        if not c.execute('UPDATE purchase_orders SET closed=1 WHERE id=? AND closed=0',(oid,)).rowcount:
            raise ValueError('Objednávka není otevřená.')
        ledger.audit(c,user,f'Uzavření objednávky OBJ-{oid}')
        return
    vendor=int(f['supplier'])
    if not c.execute("SELECT 1 FROM partners WHERE kind='D' AND id=?",(vendor,)).fetchone():
        raise ValueError('Vyberte dodavatele.')
    if f.get('manual'):
        item=int(f['item'])
        ledger.active_item(c,item)
        warehouse=f['warehouse']
        if not c.execute('SELECT 1 FROM locations WHERE warehouse=?',(warehouse,)).fetchone():
            raise ValueError('Neznámý sklad.')
        selected=[(item,warehouse,number(f['qty']))]
    else:
        selected=[(r['item'],r['warehouse'],r['need']) for r in proposals(c) if r['supplier']==vendor]
        if not selected or signature(selected)!=f.get('selection'):
            raise ValueError('Návrh se změnil. Obnovte seznam a zkontrolujte množství.')
    oid=c.execute('INSERT INTO purchase_orders(supplier,actor) VALUES(?,?)',(vendor,user)).lastrowid
    c.executemany('INSERT INTO purchase_lines(ordering,item,warehouse,qty) VALUES(?,?,?,?)',[(oid,*row) for row in selected])
    ledger.audit(c,user,f'Založení objednávky OBJ-{oid}')


def signature(rows):
    import hashlib,json
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def open_part(c,part):
    r=next((x for x in lines(c) if x['id']==int(part)),None)
    if not r or r['closed'] or r['remaining']<=0: raise ValueError('Položka objednávky již není otevřená.')
    return r


def receive(c,part,did):
    r=open_part(c,part)
    remaining={(x['item'],x['warehouse']):x['remaining'] for x in lines(c) if x['ordering']==r['ordering']}
    rows=list(c.execute("""SELECT d.kind,d.partner,l.item,SUM(l.qty) qty,p.warehouse
        FROM docs d JOIN lines l ON l.doc=d.id JOIN locations p ON l.location=p.id
        WHERE d.id=? GROUP BY l.item,p.warehouse""",(did,)))
    if not rows or any(row['kind']!='P' or row['partner']!=r['supplier'] or
        row['qty']>remaining.get((row['item'],row['warehouse']),0) for row in rows):
        raise ValueError('Zkontrolujte dodavatele, díl, sklad a zbývající množství objednávky.')
    c.execute('INSERT INTO purchase_receipts VALUES(?,?)',(did,r['id']))


def screen(c,u,app,view):
    body='<h1>Objednávky</h1><p>Pod minimem se doplňuje do maxima. Bez maxima se doplňuje do minima. Otevřené objednávky se odečítají. Dodavateli se nic automaticky neposílá.</p>'
    grouped=defaultdict(list)
    for r in proposals(c): grouped[r['supplier']].append(r)
    for vendor,rows in grouped.items():
        body+='<section><h2>'+h(rows[0]['vendor'] or 'Chybí dodavatel')+'</h2>'
        body+=app.table(['Díl','Sklad','Stav','Min.','Max.','Na cestě','Objednat'],[
            [r['code']+' – '+r['name'],r['warehouse']]+[app.fmt(r[k])+' '+r['unit'] for k in ('stock','minimum','maximum','pending','need')] for r in rows])
        if vendor:
            key=signature([(r['item'],r['warehouse'],r['need']) for r in rows])
            body+=view.form('/orders',f'<input type="hidden" name="supplier" value="{vendor}"><input type="hidden" name="selection" value="{key}">',u).replace('>Uložit<','>Založit objednávku<')
        else:
            body+='<p>V detailu karty nastavte preferovaného dodavatele nebo objednejte ručně.</p>'
        body+='</section>'
    if not grouped: body+='<p>Aktuálně není co doplnit podle nastavených limitů.</p>'
    form='<input type="hidden" name="manual" value="1">'+app.select('Dodavatel','supplier',c.execute("SELECT id,name FROM partners WHERE kind='D' ORDER BY name"))
    form+=app.select('Díl','item',c.execute("SELECT id,code||' – '||name FROM items ORDER BY name"))+app.select('Sklad','warehouse',c.execute('SELECT DISTINCT warehouse,warehouse FROM locations'))+app.field('Množství','qty')
    body+='<details><summary>Ruční objednávka</summary>'+view.form('/orders',form,u)+'</details><h2>Evidence objednávek</h2>'
    grouped=defaultdict(list)
    for r in lines(c): grouped[r['ordering']].append(r)
    for oid,rows in grouped.items():
        closed=rows[0]['closed']
        pending=not closed and any(r['remaining'] for r in rows)
        label='Uzavřeno' if closed else 'Otevřeno' if pending else 'Přijato'
        body+=f'<section><h3>OBJ-{oid} · {h(rows[0]["vendor"])} · {label}</h3>'
        for r in rows:
            body+='<p>'+h(f"{r['code']} – {r['name']} · {r['warehouse']} · objednáno {app.fmt(r['qty'])} {r['unit']} · zbývá {app.fmt(r['remaining'])} {r['unit']} ")
            if not closed and r['remaining']: body+=f'<a href="/receipt?part={r["id"]}">Přijmout díl</a>'
            body+='</p>'
        body+=f'<p><a href="/orders.pdf?id={oid}">PDF objednávky</a> · <a href="/orders.xlsx?id={oid}">Excel objednávky</a></p>'
        if pending: body+=view.form('/orders',f'<label><input type="checkbox" name="close" value="{oid}" required> Uzavřít bez dalšího příjmu</label>',u)
        body+='</section>'
    return body


def export(c,oid,path,fmt):
    rows=[r for r in lines(c) if r['ordering']==oid]
    if not rows: raise ValueError('Neznámá objednávka.')
    title=f'OBJ-{oid}'
    headers=['Číslo dílu','Název','Sklad','Množství','MJ']
    records=[(r['code'],r['name'],r['warehouse'],fmt(r['qty']),r['unit']) for r in rows]
    vendor=rows[0]['vendor']
    day=c.execute('SELECT date(created,"localtime") FROM purchase_orders WHERE id=?',(oid,)).fetchone()[0]
    if path.endswith('.pdf'):
        from reports import build
        return build('Objednávka '+title,headers,records,['Dodavatel: '+vendor,'Datum: '+day]),title+'.pdf','application/pdf'
    from openpyxl import Workbook
    from decimal import Decimal
    import io
    wb=Workbook()
    ws=wb.active
    ws.title=title
    ws.append(['Dodavatel',vendor,'Datum',day])
    ws.append(headers)
    for code,name,w,qty,unit in records: ws.append([code,name,w,Decimal(qty.replace(',','.')),unit])
    for row in ws:
        for cell in row:
            if isinstance(cell.value,str): cell.data_type='s'
    for k,width in zip('ABCDE',[24,44,26,18,12]): ws.column_dimensions[k].width=width
    ws.freeze_panes='A3'
    out=io.BytesIO()
    wb.save(out)
    return out.getvalue(),title+'.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

