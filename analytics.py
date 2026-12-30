from collections import defaultdict
from fifo import replay

def report(c,start,end,warehouse='',item=0,detail_limit=None,collect=None, stock_out=None):
    stock,costs=replay(c,end)
    if stock_out is not None: stock_out.update(stock)
    rows=[]; months=defaultdict(lambda:[0,0]); top=defaultdict(lambda:[0,0,set()])
    tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    cancellations=dict(c.execute('SELECT in_line,source_line FROM returned_issues')) if 'returned_issues' in tables else {}
    receipt_cancellations={r[0] for r in c.execute('SELECT out_line FROM returned_receipts')} if 'returned_receipts' in tables else set()
    originals={r[0]:(r[1],r[2]) for r in c.execute('SELECT s.in_line,d.id,p.name FROM returned_issues s JOIN lines l ON l.id=s.source_line JOIN docs d ON d.id=l.doc JOIN partners p ON p.id=d.partner')} if 'returned_issues' in tables else {}
    receipt_originals={r[0]:(r[1],r[2]) for r in c.execute('SELECT s.out_line,d.id,p.name FROM returned_receipts s JOIN lines l ON l.id=s.source_line JOIN docs d ON d.id=l.doc JOIN partners p ON p.id=d.partner')} if 'returned_receipts' in tables else {}
    fields=('doc','num','day','kind','id','item','qty','price','name','unit','warehouse','partner','typ')
    for r in c.execute('''SELECT d.id doc,d.num,d.day,d.kind,l.id,l.item,l.qty,l.price,i.name,i.unit,o.warehouse,p.name partner, CASE WHEN t.out_line IS NOT NULL OR t2.in_line IS NOT NULL THEN 'Převod' WHEN EXISTS(SELECT 1 FROM inventories n WHERE n.doc=d.id) THEN 'Inventura' ELSE d.kind END typ FROM lines l JOIN docs d ON d.id=l.doc JOIN items i ON i.id=l.item JOIN locations o ON o.id=l.location JOIN partners p ON p.id=d.partner LEFT JOIN transfers t ON t.out_line=l.id LEFT JOIN transfers t2 ON t2.in_line=l.id WHERE d.day BETWEEN ? AND ? ORDER BY d.day,d.id,l.id''',(start,end)):
        if warehouse and r['warehouse']!=warehouse or item and r['item']!=item: continue
        value=dict(zip(fields,r)); value['value']=costs[r[4]]
        if r['id'] in cancellations:
            value.update(typ='V',qty=-r['qty'],value=-costs[r['id']],cancel_of=originals[r['id']][0],partner=originals[r['id']][1])
        if r['id'] in receipt_cancellations and r['typ']!='Převod': value.update(typ='P',qty=-r['qty'],value=-costs[r['id']],partner=receipt_originals[r['id']][1])
        if detail_limit is None or len(rows)<detail_limit: rows.append(value)
        if collect: collect(value)
        if value['typ'] in ('P','V'): months[value['day'][:7]][value['typ']=='V']+=value['value']
        if value['typ']=='V':
            k=(value['item'],value['name'],value['unit']); a=top[k]; a[0]+=value['qty']; a[1]+=value['value']
            if value.get('cancel_of'): a[2].discard(value['cancel_of'])
            else: a[2].add(value['doc'])
    return rows,months,{k:v for k,v in top.items() if v[0] or v[1] or v[2]}


def extended(c,start,end,warehouse='',item=0,group='month',idle_days=180,complete=False):
    from datetime import date
    buckets=defaultdict(lambda:[0,0]); partners=defaultdict(lambda:[0,0,0]); prices=[]; row_count=0; price_count=0
    import calendar
    stock={}; changes=defaultdict(int)
    def collect(r):
        nonlocal row_count,price_count
        row_count+=1
        # Apply the physical direction even for transfers, inventory and reversals.
        amount=abs(r['value'])
        changes[r['day']]+=amount if r['kind']=='P' else -amount
        if r['typ'] not in ('P','V'): return
        k=r['day'] if group=='day' else r['day'][:4] if group=='year' else r['day'][:7]
        buckets[k][r['typ']=='V']+=r['value']
        p=partners[(r['partner'],r['typ'])]; p[0]+=r['qty']; p[1]+=r['value']; p[2]+=1
        if r['typ']=='P' and r['qty']>0:
            price_count+=1
            if complete or len(prices)<1000: prices.append((r['day'],r['item'],r['name'],r['price'],r['unit'],r['partner']))
    rows,months,top=report(c,start,end,warehouse,item,detail_limit=200,collect=collect,stock_out=stock)
    locs=dict(c.execute('SELECT id,warehouse FROM locations')); totals=defaultdict(lambda:[0,0])
    for (i,l),(q,v) in stock.items():
        w=locs[l]
        if (warehouse and w!=warehouse) or (item and i!=item): continue
        totals[(i,w)][0]+=q; totals[(i,w)][1]+=v
    minimums={(r[0],r[1]):r[2] for r in c.execute('SELECT item,warehouse,quantity FROM minimums')}
    details={r['id']:r for r in c.execute('SELECT * FROM items')}
    recommendations=[]; idle=[]
    last={(r['item'],r['warehouse']):r['day'] for r in c.execute('SELECT l.item,o.warehouse,MAX(d.day) day FROM lines l JOIN docs d ON d.id=l.doc JOIN locations o ON o.id=l.location WHERE d.day<=? GROUP BY l.item,o.warehouse',(end,))}
    for k in sorted(set(totals)|set(minimums)):
        i,w=k
        if (warehouse and w!=warehouse) or (item and i!=item): continue
        q,v=totals[k]; minimum=minimums.get(k,0)
        if q<minimum: recommendations.append((i,details[i]['name'],w,q,minimum,minimum-q,details[i]['unit']))
        if q and (date.fromisoformat(end)-date.fromisoformat(last.get(k,end))).days>=idle_days:
            idle.append((i,details[i]['name'],w,q,v,last.get(k,end),details[i]['unit']))
    ranked=sorted(top.items(),key=lambda x:x[1][1],reverse=True); positive=sum(max(v[1],0) for k,v in ranked); cumulative=0; abc=[]
    for k,v in ranked:
        category='A' if cumulative*100<positive*80 else 'B' if cumulative*100<positive*95 else 'C'
        cumulative+=max(v[1],0)
        abc.append((k[0],k[1],v[1],category))
    # Walk back from the final FIFO valuation instead of replaying the entire
    # ledger for every chart point. Filters always include whole warehouses.
    periods=defaultdict(int)
    for day,delta in changes.items():
        d=date.fromisoformat(day)
        if group=='year': d=date(d.year,12,31)
        elif group!='day': d=date(d.year,d.month,calendar.monthrange(d.year,d.month)[1])
        periods[min(d.isoformat(),end)]+=delta
    periods.setdefault(end,0)
    balance=sum(value for qty,value in totals.values())
    values=[]
    for day in sorted(periods,reverse=True):
        values.append((day,balance))
        balance-=periods[day]
    values.reverse()
    return dict(rows=rows,row_count=row_count,price_count=price_count,months=months,top=top,buckets=buckets,partners=partners,prices=prices,recommendations=recommendations,idle=idle,abc=abc,values=values)
