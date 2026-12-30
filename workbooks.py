"""Excel templates, bounded validation, preview and atomic import."""
import io
import zipfile
from collections import defaultdict
from decimal import Decimal, InvalidOperation

SHEETS={
    'Karty':('code','name','unit'),
    'Partneři':('name','kind'),
    'Umístění':('warehouse','rack','shelf'),
    'Počáteční zásoby':('day','item','location','quantity','price'),
    'Pohyby':('number','kind','day','partner','item','location','quantity','price','target'),
    'Inventura':('warehouse','day','year','item','location','quantity','price'),
}


def scaled(value, zero=False):
    try:
        n=Decimal(str(value).replace(',','.'))*1000
        if not n.is_finite() or n!=n.to_integral_value() or not (0 if zero else 1)<=n<=10**12:
            raise ValueError('Použijte kladné množství / nezápornou cenu s nejvýše třemi desetinnými místy.')
        return int(n)
    except InvalidOperation as e:
        raise ValueError('Neplatné číslo.') from e


def parse(data):
    from openpyxl import load_workbook
    if len(data)>5_000_000: raise ValueError('Excel smí mít nejvýše 5 MB.')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries=z.infolist()
        if len(entries)>1000 or sum(i.file_size for i in entries)>100_000_000 or any(i.file_size>50_000_000 for i in entries):
            raise ValueError('Rozbalený Excel překračuje bezpečný limit.')
        if any('..' in i.filename.split('/') or i.filename.startswith('/') for i in entries):
            raise ValueError('Neplatný archiv Excelu.')
    book=load_workbook(io.BytesIO(data),read_only=True,data_only=False,keep_links=False)
    result={}; errors=[]
    try:
        for name,headers in SHEETS.items():
            if name not in book: continue
            ws=book[name]
            if ws.max_row and ws.max_row>10001: raise ValueError('Nejvýše 10 000 řádků na list.')
            rows=iter(ws.iter_rows())
            head=next(rows,())
            if tuple(c.value for c in head)!=headers:
                errors.append(name+': neplatná hlavička'); continue
            result[name]=[]
            for n,row in enumerate(rows,2):
                if n>10001: raise ValueError('Nejvýše 10 000 řádků na list.')
                if all(c.value is None for c in row): continue
                if len(row)!=len(headers) or any(c.data_type=='f' or (isinstance(c.value,str) and c.value.lstrip().startswith(('=','+','@'))) for c in row):
                    errors.append(f'{name}, řádek {n}: vzorec nebo neplatný počet sloupců.'); continue
                values=[str(c.value).strip() if c.value is not None else '' for c in row]
                if any(len(v)>500 for v in values): errors.append(f'{name}, řádek {n}: příliš dlouhý údaj.'); continue
                result[name].append((n,dict(zip(headers,values))))
    finally: book.close()
    if not result: errors.append('Sešit neobsahuje podporované importní listy.')
    return result,errors


def apply(c,parsed,user):
    import extensions as ex
    import ledger
    from fifo import replay
    for sheet,table,cols in [('Karty','items',('code','name','unit')),('Partneři','partners',('name','kind')),('Umístění','locations',('warehouse','rack','shelf'))]:
        for n,r in parsed.get(sheet,[]):
            if not all(r[k] for k in cols): raise ValueError(f'{sheet}, řádek {n}: vyplňte všechna pole.')
            if table=='items' and c.execute('SELECT 1 FROM profiles WHERE barcode=?',(r['code'],)).fetchone():
                raise ValueError('Kód je přiřazený čtečce u jiné karty.')
            c.execute(f'INSERT INTO {table}({",".join(cols)}) VALUES({",".join("?" for _ in cols)})',[r[k] for k in cols])
    def item(code):
        r=c.execute('SELECT id FROM items WHERE code=?',(code,)).fetchone()
        if not r: raise ValueError('Neznámý kód materiálu: '+code)
        ledger.active_item(c,r[0]); return r[0]
    for n,r in parsed.get('Počáteční zásoby',[]):
        day=ex.check_day(c,r['day']); did=ex.doc(c,'P',day,user)
        ex.line(c,did,item(r['item']),int(r['location']),scaled(r['quantity']),scaled(r['price'],True))
    groups=defaultdict(list)
    for n,r in parsed.get('Pohyby',[]):
        if not r['number']: raise ValueError(f'Pohyby, řádek {n}: vyplňte seskupovací číslo dokladu.')
        groups[r['number']].append(r)
    for group,rows in groups.items():
        first=rows[0]; kind=first['kind']; day=ex.check_day(c,first['day'])
        if any(r['kind']!=kind or r['day']!=day or r['partner']!=first['partner'] for r in rows):
            raise ValueError('Řádky jednoho dokladu musí mít shodný typ, datum a partnera: '+group)
        if kind=='T':
            ledger.transfer(c,day,user,[(item(r['item']),int(r['location']),int(r['target']),scaled(r['quantity'])) for r in rows])
        elif kind in ('P','V'):
            partner=c.execute('SELECT id FROM partners WHERE name=? AND kind=?',(first['partner'],'D' if kind=='P' else 'O')).fetchone()
            if not partner: raise ValueError('Neznámý partner: '+first['partner'])
            did=ex.doc(c,kind,day,user); c.execute('UPDATE docs SET partner=? WHERE id=?',(partner[0],did))
            for r in rows: ex.line(c,did,item(r['item']),int(r['location']),scaled(r['quantity']),scaled(r['price'] or '0',True) if kind=='P' else 0)
        else: raise ValueError('Typ pohybu musí být P, V nebo T.')
    inventories=defaultdict(list)
    for n,r in parsed.get('Inventura',[]):
        inventories[(r['warehouse'],r['day'],int(r['year']) if r['year'] else None)].append((item(r['item']),int(r['location']),scaled(r['quantity'],True),scaled(r['price'],True) if r['price'] else None))
    for (warehouse,day,year),rows in inventories.items(): ledger.inventory(c,day,warehouse,year,user,rows)
    replay(c)
    ledger.audit(c,user,'Potvrzení importu Excel')


def preview(c,data,user):
    import sqlite3
    parsed,errors=parse(data)
    if not errors:
        c.execute('SAVEPOINT excel_preview')
        try: apply(c,parsed,user)
        except (ValueError,sqlite3.Error,OverflowError) as e: errors.append(str(e))
        finally:
            c.execute('ROLLBACK TO excel_preview'); c.execute('RELEASE excel_preview')
    return parsed,errors


def export(c,template=False):
    from openpyxl import Workbook
    from openpyxl.cell import WriteOnlyCell
    from fifo import replay
    book=Workbook(write_only=True)
    def add(name,headers,rows):
        sheet_number=1; ws=book.create_sheet(name); ws.freeze_panes='A2'; ws.append(headers); count=1
        for row in rows:
            if count>=1_048_576:
                sheet_number+=1; suffix=' '+str(sheet_number); ws=book.create_sheet(name[:31-len(suffix)]+suffix); ws.freeze_panes='A2'; ws.append(headers); count=1
            cells=[]
            for v in row:
                value=str(v) if isinstance(v,Decimal) else v; cell=WriteOnlyCell(ws,value=value)
                if isinstance(value,str):cell.data_type='s'
                cells.append(cell)
            ws.append(cells); count+=1
    for name,headers in SHEETS.items():
        rows=[]
        if not template:
            query={'Karty':'SELECT code,name,unit FROM items','Partneři':'SELECT name,kind FROM partners','Umístění':'SELECT warehouse,rack,shelf FROM locations'}.get(name)
            if query: rows=c.execute(query)
        add(name,list(headers),rows)
    if not template:
        stock,costs=replay(c); locs=dict(c.execute('SELECT id,warehouse FROM locations')); totals=defaultdict(lambda:[0,0]); layers={}; audit={}; replay(c,layers=layers,audit=audit)
        add('Zásoby po umístění',['item','location','quantity'],[(i,l,Decimal(q)/1000) for (i,l),(q,v) in stock.items()])
        for (i,l),(q,v) in stock.items(): totals[(i,locs[l])][0]+=q; totals[(i,locs[l])][1]+=v
        add('Hodnota skladů',['item','warehouse','quantity','value'],[(i,w,Decimal(q)/1000,Decimal(v)/1000000) for (i,w),(q,v) in totals.items()])
        add('Historie',['number','kind','day','partner','item','location','quantity','price','fifo_value'],((r['num'],r['kind'],r['day'],r['partner'],r['code'],r['location'],Decimal(r['qty'])/1000,Decimal(r['price'])/1000,Decimal(costs[r['id']])/1000000) for r in c.execute('SELECT d.num,d.kind,d.day,p.name partner,i.code,l.* FROM lines l JOIN docs d ON d.id=l.doc JOIN partners p ON p.id=d.partner JOIN items i ON i.id=l.item ORDER BY d.day,d.id,l.id')))
        add('FIFO vrstvy',['item','warehouse','origin_day','origin_doc','origin_line','quantity','price'],[(i,w,*origin,Decimal(q)/1000,Decimal(price)/1000) for (i,w),parts in layers.items() for origin,price,q in parts])
        add('FIFO audit',['line','origin_day','origin_doc','origin_line','quantity','price'],((line,*origin,Decimal(q)/1000,Decimal(price)/1000) for line,parts in audit.items() for origin,price,q in parts))
        add('Protokoly',['number','kind','day','warehouse','year','reason'],c.execute('SELECT num,kind,day,warehouse,year,reason FROM operations ORDER BY day,id'))
        add('Inventurní soupisy',['operation','item','location','counted','previous','price'],c.execute('SELECT * FROM counts'))
        add('Minima',['item','warehouse','quantity'],[(r[0],r[1],Decimal(r[2])/1000) for r in c.execute('SELECT * FROM minimums')])
        add('Umístění ID',['id','warehouse','rack','shelf'],c.execute('SELECT * FROM locations'))
        add('Uzávěrkové stavy',['operation','item','warehouse','quantity','value'],c.execute('SELECT * FROM closing_stock'))
        add('Uzávěrkové vrstvy',['operation','item','warehouse','origin_day','origin_doc','origin_line','quantity','price'],c.execute('SELECT * FROM closing_layers'))
        add('Opravné vazby',['source_doc','new_doc','reason'],c.execute('SELECT * FROM corrections'))
        add('Audit operací',['id','actor','action','created'],c.execute('SELECT * FROM admin_audit ORDER BY id'))
    output=io.BytesIO(); book.save(output); return output.getvalue()
