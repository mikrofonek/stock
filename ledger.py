"""Transactional document services. Caller holds BEGIN IMMEDIATE and DB_LOCK."""
from collections import defaultdict
from datetime import date
import extensions as ex
from fifo import replay


def audit(c, user, action):
    c.execute('INSERT INTO admin_audit(actor,action) VALUES(?,?)', (user, action))


def admin(c, user):
    if not c.execute("SELECT 1 FROM users u LEFT JOIN user_state s ON s.user=u.id WHERE u.id=? AND u.role='admin' AND COALESCE(s.active,1)=1", (user,)).fetchone():
        raise ValueError('Operaci smí potvrdit pouze administrátor.')


def sequence(c, kind, day):
    prefix = f'{kind}-{day[:4]}-'
    rows = c.execute('SELECT num FROM docs WHERE num LIKE ? UNION ALL SELECT num FROM operations WHERE num LIKE ?', (prefix+'%',prefix+'%'))
    n = max((int(r[0].removeprefix(prefix)) for r in rows), default=0)+1
    return prefix+f'{n:05}'


def operation(c, kind, day, user, warehouse=None, year=None, reason=''):
    return c.execute('INSERT INTO operations(num,kind,day,user,warehouse,year,reason) VALUES(?,?,?,?,?,?,?)', (sequence(c,kind,day),kind,day,user,warehouse,year,reason)).lastrowid


def attach(c, op, kind, day, user):
    did = ex.doc(c,kind,day,user)
    c.execute('INSERT INTO operation_docs VALUES(?,?)', (op,did))
    return did


def active_item(c, item):
    if not c.execute('SELECT 1 FROM items i LEFT JOIN item_state s ON s.item=i.id WHERE i.id=? AND COALESCE(s.active,1)=1',(item,)).fetchone():
        raise ValueError('Materiál neexistuje nebo je deaktivován.')


def inventory_year(day):
    d=date.fromisoformat(day)
    return d.year if d.month>=9 else d.year-1 if d.month<=2 else None


def transfer(c, day, user, rows):
    day = ex.check_day(c,day)
    if not rows:
        raise ValueError('Přidejte alespoň jednu položku.')
    op = operation(c,'T',day,user)
    # Each outbound document immediately precedes its inbound partner. This permits
    # a following line to consume the preceding transfer on the same day.
    for item, source, target, quantity in rows:
        active_item(c,item)
        if source == target or quantity <= 0:
            raise ValueError('Vyberte různá umístění a kladné množství.')
        out = ex.line(c,attach(c,op,'V',day,user),item,source,quantity)
        incoming = ex.line(c,attach(c,op,'P',day,user),item,target,quantity)
        c.execute('INSERT INTO transfers VALUES(?,?)',(out,incoming))
    replay(c)
    audit(c,user,'Potvrzení převodky '+str(op))
    return op


def inventory(c, day, warehouse, year, user, rows):
    admin(c,user)
    day = ex.check_day(c,day)
    if not c.execute('SELECT 1 FROM locations WHERE warehouse=?',(warehouse,)).fetchone():
        raise ValueError('Vyberte sklad.')
    if year is None: year=inventory_year(day)
    if year is not None:
        if not 1900 <= year <= date.today().year: raise ValueError('Neplatný rok inventury.')
        if not f'{year}-09-01' <= day <= f'{year+1}-02-{28 if (year+1)%4 else 29}':
            raise ValueError('Roční inventura musí být v období září až únor.')
    stock, _ = replay(c,day)
    locations = {r[0] for r in c.execute('SELECT id FROM locations WHERE warehouse=?',(warehouse,))}
    required = {(i,l) for (i,l),(q,_) in stock.items() if q and l in locations}
    entered = {(i,l) for i,l,q,p in rows}
    if not required <= entered or len(entered) != len(rows):
        raise ValueError('Soupis musí obsahovat všechny zásoby skladu právě jednou.')
    op = operation(c,'I',day,user,warehouse,year)
    receipt = issue = None
    adjustment_day = min(day,f'{year}-12-31') if year is not None else day
    if c.execute('SELECT 1 FROM closures WHERE year>=?',(int(adjustment_day[:4]),)).fetchone():
        raise ValueError('Inventurní rozdíl patří do již uzavřeného období.')
    for item, loc, counted, price in rows:
        if loc not in locations or counted < 0 or (price is not None and price < 0):
            raise ValueError('Neplatný inventurní řádek.')
        previous = stock.get((item,loc),(0,0))[0]
        if counted>previous and price is None: raise ValueError('U inventurního přebytku zadejte pořizovací cenu (případně výslovně 0).')
        price=0 if price is None else price
        c.execute('INSERT INTO counts VALUES(?,?,?,?,?,?)',(op,item,loc,counted,previous,price))
        delta = counted-previous
        did = None
        if delta > 0:
            active_item(c,item)
            if receipt is None:
                receipt = attach(c,op,'P',adjustment_day,user)
            did = receipt
            ex.line(c,did,item,loc,delta,price)
        elif delta < 0:
            if issue is None:
                issue = attach(c,op,'V',adjustment_day,user)
            did = issue
            ex.line(c,did,item,loc,-delta)
        c.execute('INSERT INTO inventories(day,item,location,counted,previous,doc,user) VALUES(?,?,?,?,?,?,?)',(day,item,loc,counted,previous,did,user))
    replay(c)
    audit(c,user,'Potvrzení inventury '+str(op))
    return op


def cancel(c, doc, day, reason, user):
    admin(c,user)
    day = ex.check_day(c,day)
    if not reason.strip():
        raise ValueError('Vyplňte důvod storna.')
    original = c.execute('SELECT * FROM docs WHERE id=?',(doc,)).fetchone()
    if not original or day < original['day']:
        raise ValueError('Storno nemůže předcházet původnímu dokladu.')
    group = c.execute('SELECT o.* FROM operations o JOIN operation_docs d ON d.operation=o.id WHERE d.doc=?',(doc,)).fetchone()
    if group and group['kind'] != 'T':
        raise ValueError('Inventuru, uzávěrku ani storno nelze stornovat jako běžný doklad.')
    sources = [r[0] for r in c.execute('SELECT doc FROM operation_docs WHERE operation=? ORDER BY doc',(group['id'],))] if group else [doc]
    if any(c.execute('SELECT 1 FROM cancellations WHERE source_doc=?',(d,)).fetchone() for d in sources):
        raise ValueError('Doklad je již stornován.')
    op = operation(c,'S',day,user,reason=reason.strip())
    if group:
        # Reverse a complete transfer, preserving the transferred origin layers.
        pairs = list(c.execute('SELECT t.out_line,t.in_line FROM transfers t JOIN lines l ON l.id=t.out_line JOIN operation_docs d ON d.doc=l.doc WHERE d.operation=? ORDER BY t.out_line DESC',(group['id'],)))
        for out_id, in_id in pairs:
            out = c.execute('SELECT * FROM lines WHERE id=?',(out_id,)).fetchone()
            inc = c.execute('SELECT * FROM lines WHERE id=?',(in_id,)).fetchone()
            a = ex.line(c,attach(c,op,'V',day,user),inc['item'],inc['location'],inc['qty'])
            b = ex.line(c,attach(c,op,'P',day,user),out['item'],out['location'],out['qty'])
            c.execute('INSERT INTO returned_receipts VALUES(?,?)',(a,in_id))
            c.execute('INSERT INTO transfers VALUES(?,?)',(a,b))
    else:
        did = attach(c,op,'V' if original['kind']=='P' else 'P',day,user)
        for row in c.execute('SELECT * FROM lines WHERE doc=? ORDER BY id',(doc,)).fetchall():
            lid = ex.line(c,did,row['item'],row['location'],row['qty'],row['price'])
            table = 'returned_receipts' if original['kind']=='P' else 'returned_issues'
            c.execute(f'INSERT INTO {table} VALUES(?,?)',(lid,row['id']))
    for source in sources:
        c.execute('INSERT INTO cancellations VALUES(?,?)',(op,source))
    replay(c)
    audit(c,user,'Storno '+str(op)+': '+reason.strip())
    return op


def close(c, year, user, backup):
    admin(c,user)
    if not 1900 <= year < date.today().year:
        raise ValueError('Uzavřít lze pouze minulý rok.')
    if c.execute('SELECT 1 FROM closures WHERE year>=?',(year,)).fetchone():
        raise ValueError('Období je již uzavřeno a nelze je znovu otevřít.')
    warehouses = {r[0] for r in c.execute('SELECT DISTINCT warehouse FROM locations')}
    counted = {r[0] for r in c.execute("SELECT DISTINCT warehouse FROM operations WHERE kind='I' AND year=?",(year,))}
    if not warehouses <= counted:
        raise ValueError('Chybí potvrzená inventura skladů: '+', '.join(sorted(warehouses-counted)))
    if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or c.execute('PRAGMA foreign_key_check').fetchone():
        raise ValueError('Porušená integrita databáze.')
    # Replay the full history as well, including movements since the inventory.
    replay(c)
    backup()
    day = f'{year}-12-31'
    layers = {}
    stock, _ = replay(c,day,layers=layers)
    op = operation(c,'U',day,user,year=year)
    locs = dict(c.execute('SELECT id,warehouse FROM locations'))
    totals = defaultdict(lambda:[0,0])
    for (item,loc),(q,v) in stock.items():
        totals[(item,locs[loc])][0]+=q
        totals[(item,locs[loc])][1]+=v
    c.executemany('INSERT INTO closing_stock VALUES(?,?,?,?,?)',[(op,item,w,q,v) for (item,w),(q,v) in totals.items()])
    for (item,w),parts in layers.items():
        c.executemany('INSERT INTO closing_layers VALUES(?,?,?,?,?,?,?,?)',[(op,item,w,*origin,q,price) for origin,price,q in parts])
    c.execute('INSERT INTO closures VALUES(?,?,?)',(year,date.today().isoformat(),user))
    audit(c,user,'Uzávěrka '+str(year))
    return op
