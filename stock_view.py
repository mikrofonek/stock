"""Fyzické umístění a oddělené ocenění FIFO za materiál a sklad."""
from collections import defaultdict
from datetime import date
from decimal import Decimal
from html import escape
import json
import re
import unicodedata
from urllib.parse import urlencode

from fifo import replay


def sort_options(args, cards=False):
    labels={'code':'Kód','name':'Název'}
    if not cards:
        labels.update(qty='Množství',value='Hodnota zásoby')
    options={prefix+k:v+direction for k,v in labels.items()
             for prefix,direction in [('', ' ↑'),('-', ' ↓')]}
    selected=args.get('sort','code')
    if selected not in options:
        selected='code'
    control='<label>Řazení<select name="sort">'+''.join(
        f'<option value="{k}"'+(' selected' if k==selected else '')+'>'+v+'</option>'
        for k,v in options.items())+'</select></label>'
    return selected,control


def sort_key(item,mode,qty=0,value=0):
    code=tuple((0,int(x)) if x.isdecimal() else (1,x)
               for x in re.findall(r'\d+|\D+',normalize(item['code'])))
    primary={'qty':qty,'value':value,'name':normalize(item['name'])}.get(mode.lstrip('-'),code)
    return primary,code,item['code']


def overview(c,stock,items,locs,terms,mode,fmt,money):
    # FIFO belongs to the whole warehouse. Never assign a layer to a particular shelf.
    groups={}
    for (i,l),(qty,value) in stock.items():
        if not qty or not matches(items[i],terms):
            continue
        loc=locs[l]
        row=groups.setdefault((i,loc['warehouse']),[0,0,[]])
        row[0]+=qty
        row[1]+=value
        row[2].append((loc['rack']+' / '+loc['shelf'],qty))
    ordered=sorted(groups,key=lambda k:sort_key(items[k[0]],mode,*groups[k][:2]),reverse=mode.startswith('-'))
    rows=[]
    for i,w in ordered[:15]:
        item=items[i]
        q,v,places=groups[i,w]
        last=c.execute("""SELECT l.price FROM lines l JOIN docs d ON l.doc=d.id
            JOIN locations a ON a.id=l.location WHERE l.item=? AND a.warehouse=? AND d.kind='P'
            AND d.day<=? AND NOT EXISTS(SELECT 1 FROM operation_docs o WHERE o.doc=d.id)
            AND NOT EXISTS(SELECT 1 FROM cancellations x WHERE x.source_doc=d.id)
            ORDER BY d.day DESC,d.id DESC,l.id DESC LIMIT 1""",(i,w,date.today().isoformat())).fetchone()
        location=', '.join(p+(' ('+fmt(n)+')' if len(places)>1 else '') for p,n in sorted(places))
        mean=(Decimal(v)/q/1000).quantize(Decimal('0.001'))
        rows.append([item['code'],item['name'],fmt(q)+' '+item['unit'],money(v),
                     str(mean).replace('.',',')+' Kč',fmt(last[0])+' Kč' if last else '—',w,location])
    return rows,len(groups)


def normalize(text):
    return ''.join(ch for ch in unicodedata.normalize('NFD', text.casefold())
                   if not unicodedata.combining(ch))


def compact(text):
    return re.sub(r'[\s./_-]+', '', text)


def search_terms(query):
    return [(word, compact(word)) for word in normalize(query).split()]


def matches(item, terms):
    if not terms:
        return True
    text = normalize(item['code'] + ' ' + item['name'])
    short = compact(text)
    return all(word in text or (key and key in short) for word, key in terms)


def location_select(label, key, values, current):
    options = ['<option value="">Vše</option>']
    for value in sorted(set(values), key=normalize):
        selected = ' selected' if value == current else ''
        options.append(f'<option{selected}>{escape(value)}</option>')
    return f'<label>{label}<select name="{key}">' + ''.join(options) + '</select></label>'


def render(c, args, table, fmt, money, path_name="/stock"):
    day = date.fromisoformat(args.get('day') or date.today().isoformat()).isoformat()
    query = args.get('q', '').strip()
    terms = search_terms(query)
    keys = ('warehouse', 'rack', 'shelf')
    filters = tuple(args.get(k, '') for k in keys)
    items = {r['id']:r for r in c.execute("SELECT i.id,i.code,i.name,i.unit,COALESCE(p.category,'') category FROM items i LEFT JOIN profiles p ON i.id=p.item")}
    category=args.get('category','')
    category_control=location_select('Kategorie','category',(it['category'] for it in items.values() if it['category']),category)
    locations = {lid: (w,r,s) for lid,w,r,s in c.execute('SELECT id,warehouse,rack,shelf FROM locations')}
    paths = list(locations.values())
    controls = ''.join(location_select(label, key, (p[n] for p in paths), filters[n])
                       for n,(label,key) in enumerate(zip(('Sklad','Regál','Police'), keys)))
    reset = '/stock?' + urlencode({'day':day})
    mode,sorter=sort_options(args)
    body = f"""<h1>Stav skladu k datu</h1>
    <form id="stock-filter" action="/stock" method="get" data-paths="{escape(json.dumps(paths,ensure_ascii=False))}">
    <label>Datum<input type="date" name="day" required value="{day}"></label>
    <label class="stock-query">Číslo dílu nebo název<input type="search" name="q" value="{escape(query)}" placeholder="Např. FIL-01 nebo olejový filtr"></label>
    {category_control}{controls}{sorter}<button>Zobrazit</button><a href="{reset}">Zrušit filtr</a></form>"""

    stock,_ = replay(c,day,collect_costs=False)
    found = {i for i,it in items.items() if matches(it,terms) and (not category or it['category']==category)}
    physical = []
    quantities = defaultdict(int)
    units = defaultdict(int)
    values = defaultdict(int)
    included = set()
    for (i,l),(qty,value) in stock.items():
        if not qty or i not in found:
            continue
        path = locations[l]
        # All shelves contribute to a warehouse's value, even with a shelf filter.
        values[i,path[0]] += value
        if any(f and f != actual for f,actual in zip(filters,path)):
            continue
        included.add((i,path[0]))
        quantities[i] += qty
        units[items[i]['unit']] += qty
        physical.append((i,path,qty))

    if not physical:
        return body + '<p role="status">Nalezeno druhů: 0. Žádné zásoby neodpovídají výběru. Změňte datum nebo zrušte filtr.</p>'

    partial = any(filters[1:])
    label = 'Hodnota vybraných dílů v celých skladech bez DPH' if partial else 'Hodnota bez DPH'
    amount = money(sum(values[k] for k in included))
    counts = ' · '.join('<span>'+fmt(q)+' '+escape(unit)+'</span>' for unit,q in sorted(units.items()))
    body += f"""<div class="stock-summary"><section>Počet druhů<strong>{len(quantities)}</strong></section>
    <section>Množství celkem<strong>{counts}</strong></section>
    <section>{label}<strong>{amount}</strong></section></div>"""
    if partial:
        body += '<p>Filtr regálu nebo police omezuje množství. Cena FIFO zahrnuje i ostatní police stejného dílu v nalezených skladech.</p>'

    totals=defaultdict(int)
    for i,w in included:
        totals[i]+=values[i,w]
    def order(i):
        return sort_key(items[i],mode,quantities[i],totals[i])

    def quantity(i,q):
        return fmt(q)+' '+items[i]['unit']

    ordered=sorted(quantities,key=order,reverse=mode.startswith('-'))
    rank={i:n for n,i in enumerate(ordered)}
    places=sorted(physical,key=lambda r:(rank[r[0]],r[1]))
    stores=sorted(included,key=lambda k:(rank[k[0]],k[1]))
    selection={'day':day,'q':query,'category':category,**dict(zip(keys,filters))}
    if mode!='code': selection['sort']=mode
    url=escape(urlencode(selection))
    if path_name!='/stock':
        from stock_export import export
        by_item=[(items[i]['code'],items[i]['name'],Decimal(quantities[i])/1000,items[i]['unit']) for i in ordered]
        by_place=[(items[i]['code'],items[i]['name'],*path,Decimal(q)/1000,items[i]['unit']) for i,path,q in places]
        by_store=[(items[i]['code'],items[i]['name'],w,Decimal(values[i,w])/1000000) for i,w in stores]
        return export(path_name,selection,by_item,by_place,by_store,units,label,amount,fmt,money)
    body+=f'<p class="stock-exports"><a href="/stock.xlsx?{url}">Export Excel</a><a href="/stock.pdf?{url}">Export PDF</a> Pouze zobrazený výběr</p>'
    by_location=defaultdict(list)
    for i,path,q in places:
        by_location[i].append((path,q))
    rows=[]
    for n,i in enumerate(ordered,1):
        locations_text=[]
        for path,q in by_location[i]:
            location=' / '.join(path)
            if len(by_location[i])>1:
                location+=' · '+quantity(i,q)
            locations_text.append(escape(location))
        # FIFO value is in millionths of CZK and quantity in thousandths of a unit.
        price=total='—'
        if not partial:
            average=Decimal(totals[i])/(1000*quantities[i])
            price=f'{average:,.3f}'.replace(',',' ').replace('.',',')
            total=money(totals[i])
        rows.append(f'<tr><td>{n}</td><td>{escape(items[i]["code"])}</td>'
                    f'<th scope="row">{escape(items[i]["name"])}</th><td>{"<br>".join(locations_text)}</td>'
                    f'<td>{escape(quantity(i,quantities[i]))}</td><td>{price}</td><td>{total}</td></tr>')
    note=('Ceny za celý sklad najdete pod tabulkou.' if partial else
          'Kč / MJ je průměrná cena zásoby. Celkem je hodnota FIFO bez DPH.')
    body+=f'<div class="stock-heading"><h2 id="stock-lines">Položky skladu</h2><span>{note}</span></div>'
    body+='<div class="stock-sheet" tabindex="0" role="region" aria-labelledby="stock-lines"><table aria-labelledby="stock-lines"><thead><tr>'
    body+=''.join(f'<th scope="col">{label}</th>' for label in ('#','Kód dílu','Materiál','Umístění','Množství','Kč / MJ','Celkem Kč'))
    body+='</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'
    body+='<details class="stock-values"'+(' open' if partial else '')+'><summary>Hodnota za celý sklad podle dílu</summary>'
    body+=table(['Číslo dílu','Materiál','Sklad','Hodnota bez DPH'],[
        (items[i]['code'],items[i]['name'],w,money(values[i,w])) for i,w in stores])+'</details>'
    return body


def low_stock(c, stock, items, locations, fmt, table):
    by_store = defaultdict(int)
    for (item,location),(qty,_) in stock.items():
        by_store[item,locations[location]['warehouse']] += qty
    alerts=[]
    for item,warehouse,minimum in c.execute('SELECT item,warehouse,quantity FROM minimums WHERE quantity>0 ORDER BY warehouse,item'):
        qty=by_store[item,warehouse]
        if qty < minimum:
            it=items[item]
            amounts=[fmt(n)+' '+it['unit'] for n in (qty,minimum,minimum-qty)]
            alerts.append([it['code'],it['name'],warehouse,*amounts])
    if not alerts:
        return ''
    return (f'<section class="low-stock"><h2>Pod minimem · {len(alerts)}</h2>'+
            table(['Kód','Materiál','Sklad','Zbývá','Minimum','Chybí'],alerts)+'</section>')


def availability(c, args):
    day=date.fromisoformat(args['day']).isoformat()
    item=int(args['item'])
    row=c.execute('SELECT unit FROM items WHERE id=?',(item,)).fetchone()
    if not row:
        raise ValueError('Materiál neexistuje.')
    # Physical quantities already include both transfer legs and reversals.
    totals=c.execute("""SELECT l.location,SUM(CASE WHEN d.kind='P' THEN l.qty ELSE -l.qty END)
        FROM lines l JOIN docs d ON l.doc=d.id WHERE l.item=? AND d.day<=? GROUP BY l.location""",(item,day))
    return {'unit':row[0], 'locations':{str(loc):str(qty) for loc,qty in totals}}

