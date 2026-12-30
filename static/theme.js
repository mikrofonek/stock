const button=document.getElementById('theme');
function apply(mode) {
    const dark = mode === 'dark';
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    button.textContent = dark ? '☾ Noční režim' : '☀ Denní režim';
    button.title = dark ? 'Přepnout na denní režim' : 'Přepnout na noční režim';
    button.setAttribute('aria-label', button.textContent + '. ' + button.title);
}
apply(localStorage.getItem('sklad-theme')||'light');
button.addEventListener('click',()=>{const mode=document.documentElement.dataset.theme==='dark'?'light':'dark';localStorage.setItem('sklad-theme',mode);apply(mode);});

const clockNode=document.getElementById('clock');
if(clockNode){
    const tick=()=>{
        const now=new Date();
        document.getElementById('today').textContent=now.toLocaleDateString('cs-CZ');
        clockNode.textContent=now.toLocaleTimeString('cs-CZ',{hour:'2-digit',minute:'2-digit',second:'2-digit'});
    };
    tick();
    setInterval(tick,1000);
}
const hints={
    '/receipt':'Vyberte dodavatele, materiál a umístění. Zadejte množství a jednotkovou cenu.',
    '/issue':'Vyberte odběratele a umístění, ze kterého vydáváte. Cenu určí FIFO.',
    '/transfer':'Vyberte výchozí a cílové umístění a množství k přesunu.',
    '/stock':'Zadejte díl nebo vyberte umístění a klikněte na Zobrazit.',
    '/backup':'Pro přenos na USB vyberte zdroj a exportujte šifrovaný soubor .sklad.',
    '/manual':'Otevřete příručku pro svou roli.',
    '/docs':'Před opakováním zápisu zkontrolujte poslední doklady.'
};
document.querySelectorAll('aside a').forEach(a=>{if(hints[a.pathname]) a.title=hints[a.pathname];});
document.querySelectorAll('input[name=backup],select[name=source]').forEach(el=>{
    const help=document.createElement('small');
    help.id='tip-'+el.name;
    help.textContent=el.title=el.name==='source'?'Pro dnešní stav ponechte Aktuální databáze. Pro návrat v čase vyberte konkrétní kopii.':'Vyberte soubor .sklad. Import přepíše i uživatelské účty.';
    el.setAttribute('aria-describedby',help.id);
    el.after(help);
});
