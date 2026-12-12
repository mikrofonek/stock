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
def tiles():
    entries=[('/receipt','Příjemka','receipt'),('/issue','Výdejka','issue'),('/stock','Stav skladu','warehouse'),('/stock?day=','Stav k datu','calendar'),('/transfer','Převodka','transfer'),('/inventory','Inventura','inventory'),('/items','Skladové karty','items'),('/analytics','Statistiky a analýzy','chart')]
    return '<div class="tiles quick-actions">'+''.join(f'<a href="{url}" class="tile-{kind}">{icon(kind)}<span>{label}</span></a>' for url,label,kind in entries)+'</div>'
