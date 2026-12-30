"""FIFO podle skladu, fyzická množství podle umístění. Ceny v celočíselných jednotkách."""
from collections import defaultdict
import heapq

def replay(c, until='9999-12-31', audit=None, layers=None, audit_docs=None, *, collect_costs=True):
    pools=defaultdict(list); physical=defaultdict(int); costs={}; moved={}
    loc=dict(c.execute('SELECT id,warehouse FROM locations'))
    links={r[1]:r[0] for r in c.execute('SELECT out_line,in_line FROM transfers')}
    reverse={v:k for k,v in links.items()}
    tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    issue_returns=dict(c.execute('SELECT in_line,source_line FROM returned_issues')) if 'returned_issues' in tables else {}
    receipt_returns=dict(c.execute('SELECT out_line,source_line FROM returned_receipts')) if 'returned_receipts' in tables else {}
    needed=set(issue_returns.values())|set(receipt_returns.values())
    history={}
    def consume(pool,q):
        parts=[]
        while q:
            if not pool: raise ValueError('Nedostatek zásob FIFO.')
            origin,price,available=heapq.heappop(pool); take=min(q,available); q-=take
            parts.append((origin,price,take))
            if available>take: heapq.heappush(pool,(origin,price,available-take))
        return parts
    def consume_original(pool,parts):
        demand=defaultdict(int)
        for origin,price,q in parts: demand[(origin,price)]+=q
        remaining=[]; taken=[]
        for origin,price,q in pool:
            take=min(q,demand[(origin,price)])
            demand[(origin,price)]-=take
            if take: taken.append((origin,price,take))
            if q>take: remaining.append((origin,price,q-take))
        if any(demand.values()):
            raise ValueError('Původní FIFO vrstvy již byly spotřebovány. Nejprve vyřešte navazující pohyby.')
        pool[:]=remaining; heapq.heapify(pool)
        return taken
    for doc,kind,day,lid,item,location,q,price in c.execute('SELECT d.id,d.kind,d.day,l.id lid,l.item,l.location,l.qty,l.price FROM docs d JOIN lines l ON l.doc=d.id WHERE d.day<=? ORDER BY d.day,d.id,l.id',(until,)):
        k=(item,location); pool=pools[(item,loc[location])]
        if kind=='P':
            parts=history[issue_returns[lid]] if lid in issue_returns else moved[links[lid]] if lid in links else [((day,doc,lid),price,q)]
            if sum(x[2] for x in parts)!=q: raise ValueError('Nesouhlasí množství převodu.')
            for part in parts: heapq.heappush(pool,part)
            physical[k]+=q
        else:
            if physical[k]<q: raise ValueError('Nedostatek zásob k datu '+day+' (doklad '+str(doc)+').')
            physical[k]-=q
            parts=consume_original(pool,history[receipt_returns[lid]]) if lid in receipt_returns else consume(pool,q)
            if sum(x[2] for x in parts)!=q: raise ValueError('Nesouhlasí množství storna.')
            if lid in reverse: moved[lid]=parts
        if collect_costs: costs[lid]=sum(price*qty for _,price,qty in parts)
        if audit is not None and (audit_docs is None or doc in audit_docs):
            audit[lid]=parts
        if lid in needed: history[lid]=parts
    if layers is not None:
        layers.update({k:sorted(v) for k,v in pools.items() if v})
    # Rozpad hodnoty na umístění je pouze prezentační alokace, nikoli fyzická identita vrstvy.
    stock={}
    for k,q in sorted(physical.items()):
        parts=consume(pools[(k[0],loc[k[1]])],q)
        stock[k]=(q,sum(p*n for _,p,n in parts))
    if any(pools.values()): raise ValueError('Nesouhlasí fyzický a finanční stav.')
    return stock,costs
