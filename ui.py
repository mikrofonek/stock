"""Local, inline vector icons and dashboard navigation (presentation only)."""
ICONS={
'warehouse':'<path d="M3 21V8l9-5 9 5v13H3Z M7 21V10h10v11 M7 14h10 M7 18h10"/>',
'receipt':'<path d="m3 7 9-5 9 5-9 5-9-5v10l9 5V12 M7 4.8l9 5 M21 7v5 M18 15v7 M14.5 18.5h7"/>',
'issue':'<path d="m3 7 9-5 9 5-9 5-9-5v10l9 5V12 M7 4.8l9 5 M21 7v5 M15 18h7"/>',
'calendar':'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 2v6 M17 2v6 M3 10h18 M7 14h1 M12 14h1 M17 14h1 M7 18h1 M12 18h1"/>',
 'transfer':'<path d="M3 7h18 M3 7l5-5 M3 7l5 5 M21 17H3 M21 17l-5-5 M21 17l-5 5"/>',
'inventory':'<rect x="5" y="4" width="14" height="18" rx="2"/><rect x="9" y="2" width="6" height="4" rx="1" fill="var(--panel)"/><path d="m8 13 3 3 5-6"/>',
'chart':'<path d="M3 3v18h18 M7 17v-5 M12 17V7 M17 17V4"/>',
'items':'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7 8h10 M7 12h10 M7 16h6"/>'}
def icon(name):
    return '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'+ICONS[name]+'</svg>'
def brand():
    return '<div class="brand-mark">'+icon('warehouse')+'<div><strong>SKLAD 1.0</strong><small>Skladové hospodářství</small></div></div>'
def tiles(admin=True):
    entries=[('/receipt','Příjemka','receipt'),('/issue','Výdejka','issue'),('/stock','Stav skladu','warehouse'),('/stock?day=','Stav k datu','calendar'),('/transfer','Převodka','transfer'),('/inventory','Inventura','inventory'),('/items','Skladové karty','items'),('/analytics','Statistiky a analýzy','chart')]
    return '<div class="tiles quick-actions">'+''.join(f'<a href="{url}" class="tile-{kind}">{icon(kind)}<span>{label}</span></a>' for url,label,kind in entries)+'</div>'

from html import escape
import re

def identity(name):
    return ('<div class="identity"><strong><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="7" r="4"/><path d="M4 21v-3a8 6 0 0 1 16 0v3Z"/></svg>'
            +escape(name)+'</strong><div><span id="today"></span><time id="clock"></time></div></div>')

def navigation(user,current):
    admin=user['role']=='admin'
    groups={
        'Doklady':[('docs','Historie dokladů'),*([('orders','Objednávky')] if admin else []),
                   ('transfer','Převodky'),('receipt','Příjemky'),('issue','Výdejky')],
        'Nápověda':[('manual','Nápověda')],
        'Přehledy':[('','Přehled'),('analytics','Statistiky a analýzy'),('stock','Stav skladu k datu')],
        'Sklad':[('inventory','Inventury'),('partners','Partneři'),('items','Skladové karty'),
                 ('locations','Sklady a umístění'),('close','Uzávěrky')]
    }
    if admin:
        groups['Správa']=[('audit','Audit změn'),('excel','Import / Export'),('users','Uživatelé'),('backup','Zálohy')]
    bar=['<div class="appbar" data-user="'+str(user['id'])+'"><a href="/" class="home-mark">'+icon('warehouse')+'SKLAD 1.0</a>',
         '<button type="button" id="open-menu" aria-controls="app-menu" aria-expanded="false">☰ Menu</button>',
         '<nav id="app-menu" aria-label="Hlavní nabídka">']
    for title,links in groups.items():
        if title=='Nápověda':
            target='' if admin else ' target="_blank" rel="noopener"'
            bar.append('<a href="/manual"'+target+'>Nápověda</a>')
            continue
        bar.append('<details><summary>'+title+'</summary><div class="menu-list">')
        for path,label in links:
            active=' aria-current="page"' if current=='/'+path else ''
            symbol={'':'warehouse','docs':'calendar','stock':'chart'}.get(path,path)
            bar.append(f'<div><a href="/{path}"{active}>{icon(symbol if symbol in ICONS else "items")}{label}</a>'
                       f'<button type="button" data-pin aria-label="Připnout {label}" title="Připnout do rychlého přístupu">'
                       '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M7 3h10l-1 9 4 4H4l4-4zM12 16v6"/></svg></button></div>')
        bar.append('</div></details>')
    bar.append('</nav><details class="who"><summary>'+identity(user['name'])+'</summary>'
               '<div class="menu-list"><a href="/password">Moje heslo</a>'
               '<button type="submit" form="logout-form">Odhlásit se</button></div></details></div>')
    bar.append('<aside class="quick-rail"><h2>Rychlý přístup</h2><nav id="pinned" aria-label="Rychlý přístup"></nav>'
               '<small>Zkratky připnete špendlíkem v horní nabídce.</small>'
               '<form id="logout-form" method="post" action="/logout"><input type="hidden" name="csrf" value="'+escape(user['csrf'])+'"><button>Odhlásit se</button></form></aside>')
    return ''.join(bar)


def account_table(c,user,form,field,select):
    roles=[('worker','Skladník'),('admin','Administrátor')]
    password=field('Dočasné heslo (min. 8 znaků)','password','password').replace('<input','<input autocomplete="new-password" minlength="8"')
    def dialog(key,title,path,fields,submit='Uložit'):
        content=form(path,fields,user).replace('<form ','<form autocomplete="off" ').replace('<button>Uložit</button>',
            '<div class="dialog-actions"><button type="button" data-dismiss>Zrušit</button><button type="submit">'+submit+'</button></div>')
        return f'<dialog id="{key}" aria-labelledby="{key}-heading"><h2 id="{key}-heading">{title}</h2>{content}</dialog>'
    def trigger(key,label):
        return f'<button type="button" data-open="{key}" aria-haspopup="dialog">{label}</button>'
    chunks=['<div class="accounts"><div class="account-title"><h1>Uživatelé</h1>',trigger('new-user','＋ Nový uživatel'),'</div>',
            dialog('new-user','Nový uživatel','/users',field('Přihlašovací jméno','name')+select('Role','role',roles)+password+
                   '<small>Po prvním přihlášení si uživatel zvolí vlastní heslo.</small>'),
            '<div class="account-panel"><div class="account-tools"><input id="user-search" type="search" aria-label="Hledat uživatele" placeholder="Hledat uživatele…">',
            '<div class="account-filters"><button data-filter="all" aria-pressed="true">Všichni</button><button data-filter="1" aria-pressed="false">Aktivní</button><button data-filter="0" aria-pressed="false">Neaktivní</button></div></div>',
            '<table id="account-list"><thead><tr><th aria-sort="ascending">Přihlašovací jméno ↑</th><th>Role</th><th>Stav</th><th>Akce</th></tr></thead><tbody>']
    for uid,name,role,active,must in c.execute("""SELECT u.id,u.name,u.role,COALESCE(s.active,1),COALESCE(s.must_change,0)
            FROM users u LEFT JOIN user_state s ON s.user=u.id ORDER BY u.name COLLATE NOCASE"""):
        safe=escape(name)
        role_name=dict(roles)[role]
        state='Aktivní' if active else 'Přístup odebrán'
        own=uid==user['id']
        hidden=f'<input type="hidden" name="target" value="{uid}">'
        caption=f'{safe} · {role_name} · {state}'
        note='<small>Čeká na změnu hesla</small>' if must and active else ''
        chunks.append(f'<tr id="account-{uid}" data-name="{safe}" data-enabled="{active}" aria-label="{caption}">'
                      f'<th scope="row"><span class="initial" aria-hidden="true">{escape(name[:1].upper())}</span>{safe}'+(' (já)' if own else '')+note+
                      f'</th><td>{role_name}</td><td><span class="user-state">{state}</span></td><td><div class="account-actions">')
        edit=field('Přihlašovací jméno','name','text',name)+select('Role','role',roles,role)+f'<input type="hidden" name="active" value="{active}">'
        chunks.extend([trigger(f'edit-{uid}','Upravit'),dialog(f'edit-{uid}','Upravit účet · '+safe,'/user-state',hidden+edit)])
        if own:
            chunks.append('<a href="/password">Moje heslo</a>')
        else:
            if active:
                chunks.extend([trigger(f'pass-{uid}','Heslo'),dialog(f'pass-{uid}','Změnit heslo · '+safe,'/reset-password',
                    hidden+password+'<small>Uživatel bude odhlášen a při přihlášení si zvolí vlastní heslo.</small>')])
            action='Zakázat' if active else 'Obnovit'
            info='Uživatel bude odhlášen. Jeho doklady i účet zůstanou zachované.' if active else 'Uživatel se bude moci znovu přihlásit.'
            chunks.extend([trigger(f'state-{uid}',action),dialog(f'state-{uid}',action+' přístup · '+safe,'/user-state',
                hidden+f'<input type="hidden" name="role" value="{role}"><input type="hidden" name="active" value="{1-active}"><p>{info}</p>',action+' přístup')])
        chunks.append('</div></td></tr>')
    chunks.append('</tbody></table><p id="no-accounts" hidden>Žádný účet neodpovídá výběru. <button id="clear-users">Zrušit filtr</button></p>'
                  '<div class="account-footer"><output id="user-count"></output><a href="/audit">Audit změn →</a></div></div></div>')
    return ''.join(chunks)


def manual(source):
    def inline(value):
        return re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',
                      re.sub(r'`([^`]+)`',r'<code>\1</code>',escape(value)))
    out=['<article class="guide">']
    listing=None
    diagram=False
    for line in source.splitlines():
        line=line.strip()
        if line.startswith(chr(96)*3):
            out.append('</pre>' if diagram else '<pre>')
            diagram=not diagram
            continue
        if diagram:
            out.append(escape(line)+'\n')
            continue
        if line.startswith('|') and line.endswith('|'):
            if re.fullmatch(r'[|: -]+',line): continue
            cell='td' if listing=='table' else 'th'
            if listing!='table':
                out.append('<table>')
                listing='table'
            out.append('<tr>'+''.join(f'<{cell}>'+inline(col.strip())+f'</{cell}>' for col in line[1:-1].split('|'))+'</tr>')
            continue
        match=re.match(r'^(\d+\.|[-*]) (.*)',line)
        tag=('ol' if match[1].endswith('.') else 'ul') if match else None
        if listing!=tag:
            if listing: out.append(f'</{listing}>')
            if tag: out.append(f'<{tag}>')
            listing=tag
        if match: out.append('<li>'+inline(match[2])+'</li>')
        elif line.startswith('##'):
            level=min(6,len(line)-len(line.lstrip('#')))
            anchor=' id="export"' if line.startswith('## Export databáze') else ''
            out.append(f'<h{level}{anchor}>'+inline(line[level:].strip())+f'</h{level}>')
        elif line and not line.startswith('# '): out.append('<p>'+inline(line)+'</p>')
    if listing: out.append(f'</{listing}>')
    return ''.join(out)+'</article>'
