"""Offline desktop shortcuts, stock groups and safe draft duplication."""
from collections import defaultdict
from datetime import date,timedelta
from html import escape as h
from urllib.parse import urlencode


def duplicate(c,source,kind,fmt):
    doc=c.execute("""SELECT * FROM docs WHERE id=? AND kind=? AND partner IS NOT NULL
                     AND id NOT IN (SELECT doc FROM operation_docs)""",(source,kind)).fetchone()
    if not doc:
        raise ValueError('Tento doklad nelze duplikovat.')
    rows=list(c.execute("""SELECT l.*,COALESCE(s.active,1) enabled FROM lines l
            LEFT JOIN item_state s ON s.item=l.item WHERE l.doc=? ORDER BY l.id""",(source,)))
    if not rows:
        raise ValueError('Doklad neobsahuje žádné položky.')
    draft={'partner':doc['partner'],'day':date.today().isoformat()}
    for n,r in enumerate(rows):
        if not r['enabled']:
            raise ValueError('Doklad obsahuje neaktivní díl.')
        draft.update({f'item{n}':r['item'],f'loc{n}':r['location'],f'qty{n}':fmt(r['qty'])})
        if kind=='P': draft[f'price{n}']=fmt(r['price'])
    return draft,doc['num']


def quick_items(c,user):
    rows=c.execute("""SELECT i.id,i.code,i.name,f.user IS NOT NULL favourite FROM items i
        LEFT JOIN favourites f ON i.id=f.item AND f.user=?
        LEFT JOIN item_state s ON i.id=s.item
        LEFT JOIN (SELECT item,MAX(l.id) latest FROM lines l JOIN docs d ON l.doc=d.id
          WHERE d.user=? AND d.partner IS NOT NULL GROUP BY item ORDER BY latest DESC LIMIT 6) r ON i.id=r.item
        WHERE COALESCE(s.active,1)=1 AND (f.user IS NOT NULL OR r.item IS NOT NULL)
        ORDER BY favourite DESC,r.latest DESC,i.code""",(user,user))
    buttons=''.join(f'<button type="button" data-quick="{i}" title="{h(name)}">{("★ " if fav else "")+h(code)}</button>' for i,code,name,fav in rows)
    return '<div class="quick-parts">Oblíbené a poslední díly '+buttons+'</div>' if buttons else ''


def groups(c,stock,items,locations):
    total=defaultdict(int)
    local=defaultdict(int)
    for (item,loc),(q,_) in stock.items():
        local[item,locations[loc]['warehouse']]+=q
        total[item]+=q
    inactive={r[0] for r in c.execute('SELECT item FROM item_state WHERE active=0')}
    low={i for i,w,q in c.execute('SELECT item,warehouse,quantity FROM minimums WHERE quantity>0') if local[i,w]<q}
    cutoff=(date.today()-timedelta(days=180)).isoformat()
    recent={r[0] for r in c.execute('SELECT DISTINCT l.item FROM docs d JOIN lines l ON l.doc=d.id WHERE d.day>? AND d.day<=?',(cutoff,date.today().isoformat()))}
    result={k:set() for k in LABELS}
    for i in items.keys()-inactive:
        status='empty' if not total[i] else 'low' if i in low else 'ok'
        result[status].add(i)
        if total[i] and i not in recent: result['idle'].add(i)
    return result


LABELS={'ok':'Dostatečná zásoba','low':'Pod minimem','empty':'Vyprodáno','idle':'Bez pohybu 180 dní'}


def tiles(c,stock,items,locations):
    status=groups(c,stock,items,locations)
    return '<div class="status-tiles">'+''.join(f'<a class="level-{key}" href="/items?status={key}">{label}<strong>{len(status[key])}</strong></a>' for key,label in LABELS.items())+'</div>'


def cards(c,args,user,table):
    from fifo import replay
    from stock_view import sort_key,sort_options
    rows=list(c.execute("""SELECT i.*,COALESCE(p.category,'') category,COALESCE(p.subcategory,'') subcategory,
        COALESCE(p.machine,'') machine,COALESCE(p.alias,'') alias,COALESCE(p.barcode,'') barcode,
        f.user IS NOT NULL fav FROM items i LEFT JOIN profiles p ON p.item=i.id
        LEFT JOIN favourites f ON f.item=i.id AND f.user=? ORDER BY i.name,i.id""",(user,)))
    status=args.get('status','')
    title=''
    mode,sorter=sort_options(args,cards=True)
    rows.sort(key=lambda r:sort_key(r,mode),reverse=mode.startswith('-'))
    controls='<form action="/items" method="get">'+sorter
    allowed=None
    if status in LABELS:
        locs={r['id']:r for r in c.execute('SELECT id,warehouse FROM locations')}
        allowed=groups(c,replay(c,date.today().isoformat(),collect_costs=False)[0],{r['id']:r for r in rows},locs)[status]
        title='<h2>'+LABELS[status]+'</h2>'
        controls+=f'<input type="hidden" name="status" value="{status}">'
    for key,label in [('category','Kategorie'),('subcategory','Podkategorie'),('machine','Typ stroje')]:
        values=sorted({r[key] for r in rows if r[key]})
        controls+=f'<label>{label}<select name="{key}"><option value="">Vše</option>'
        for value in values:
            sel=' selected' if value==args.get(key) else ''
            controls+=f'<option{sel}>{h(value)}</option>'
        controls+='</select></label>'
    checked=' checked' if args.get('fav') else ''
    controls+=f'<label><input type="checkbox" name="fav" value="1"{checked}> Jen oblíbené</label><button>Filtrovat</button><a href="/items">Zrušit filtr</a></form>'
    rows=[r for r in rows if (allowed is None or r['id'] in allowed) and (not checked or r['fav'])
          and all(not args.get(k) or args[k]==r[k] for k in ('category','subcategory','machine'))]
    links='<h2>Detail materiálu</h2><ul id="card-links">'+''.join(
        f'<li data-more="{h(r["barcode"]+" "+r["alias"])}"><a href="/item?id={r["id"]}">{h(r["code"]+" – "+r["name"])}</a></li>' for r in rows)+'</ul>'
    body=title+controls+'<label>Hledat ve skladových kartách<input id="card-search" type="search" placeholder="Číslo, název nebo čárový kód…"></label><p id="card-result" role="status"></p>'
    body+=table(['Číslo dílu','Název','MJ','Kategorie','Stroj'],[(r['code'],r['name'],r['unit'],r['category'],r['machine']) for r in rows])
    return body+links

