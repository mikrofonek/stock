'use strict';
(()=>{
const bar=document.querySelector('.appbar');
if(!bar)return;
const byId=id=>document.getElementById(id);
const order=new Intl.Collator('cs',{numeric:true});
const groups=[...bar.querySelectorAll('details')], menu=byId('app-menu'), toggle=byId('open-menu');
function collapse(except){
    groups.forEach(group=>{if(group!==except)group.open=false});
    if(!except || !menu.contains(except)){
        menu.classList.remove('show');
        toggle.setAttribute('aria-expanded','false');
    }
}
groups.forEach(group=>group.addEventListener('toggle',()=>{if(group.open)collapse(group)}));
toggle.onclick=()=>{
    const show=!menu.classList.contains('show');
    collapse();
    menu.classList.toggle('show',show);
    toggle.setAttribute('aria-expanded',String(show));
};
document.addEventListener('click',e=>{if(!bar.contains(e.target)||e.target.closest('a'))collapse()});
document.addEventListener('keydown',e=>{
    if(e.key!=='Escape')return;
    const group=groups.find(g=>g.open);
    if(menu.classList.contains('show'))toggle.focus();
    else if(group)group.querySelector('summary').focus();
    collapse();
});
const links=[...menu.querySelectorAll('.menu-list a')].sort((a,b)=>order.compare(a.textContent,b.textContent));
const key='sklad.pins.'+bar.dataset.user;
let pins=new Set(['/docs','/','/receipt','/items','/stock','/issue']);
try{
    const stored=JSON.parse(localStorage.getItem(key));
    if(Array.isArray(stored))pins=new Set(stored);
}catch{}
function displayPins(){
    const rail=byId('pinned');
    rail.replaceChildren();
    for(const link of links){
        const selected=pins.has(link.pathname), button=link.nextElementSibling;
        if(selected)rail.append(link.cloneNode(true));
        button.setAttribute('aria-pressed',String(selected));
        button.title=(selected?'Odepnout ':'Připnout ')+link.textContent;
        button.setAttribute('aria-label',button.title);
    }
}
for(const link of links)link.nextElementSibling.onclick=()=>{
    const path=link.pathname;
    if(pins.has(path))pins.delete(path);else pins.add(path);
    displayPins();
    try{localStorage.setItem(key,JSON.stringify([...pins]))}
    catch{document.querySelector('.quick-rail small').textContent='Prohlížeč neumožňuje uložit zkratky.'}
};
displayPins();
const table=byId('account-list');
if(!table)return;
const rows=[...table.tBodies[0].rows].sort((a,b)=>order.compare(a.dataset.name,b.dataset.name));
table.tBodies[0].append(...rows);
const fold=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
const search=byId('user-search'),filters=document.querySelectorAll('.account-filters button');
let state='all';
function refresh(){
    const term=fold(search.value.trim());
    let count=0;
    for(const row of rows){
        row.hidden=!(state==='all'||state===row.dataset.enabled)||!fold(row.dataset.name).includes(term);
        if(!row.hidden)count++;
    }
    byId('user-count').textContent='Zobrazeno '+count+' z '+rows.length;
    byId('no-accounts').hidden=count>0;
    filters.forEach(b=>b.setAttribute('aria-pressed',String(state===b.dataset.filter)));
}
filters.forEach(b=>b.onclick=()=>{state=b.dataset.filter;refresh()});
byId('clear-users').onclick=()=>{search.value='';state='all';refresh();search.focus()};
search.oninput=refresh;
refresh();
document.querySelectorAll('.accounts [data-open]').forEach(button=>{
    const dialog=byId(button.dataset.open);
    button.onclick=()=>dialog.showModal();
    dialog.querySelector('[data-dismiss]').onclick=()=>dialog.close();
    dialog.onclose=()=>dialog.querySelector('form').reset();
});
})();
(()=>{
const sessionForm=document.querySelector('aside form[action="/logout"]');
if(!sessionForm)return;
let idle,lastActivity=Date.now();
const reset=()=>{
    if(Date.now()-lastActivity>240000 && Date.now()-lastActivity<3600000){
        lastActivity=Date.now();
        fetch('/active',{method:'POST',body:new URLSearchParams(new FormData(sessionForm))}).then(r=>{
            if(r.status!==204)location.replace('/');
        }).catch(()=>{});
    }
    clearTimeout(idle);
    idle=setTimeout(()=>{
        document.body.hidden=true;
        sessionForm.submit();
    },3600000);
};
reset();
for(const name of ['keydown','pointerdown','wheel','input'])document.addEventListener(name,reset,{passive:true});
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload();});

const doc=document.querySelector('form[action="/receipt"],form[action="/issue"],form[action="/transfer"]');
if(doc){
    let target=doc.querySelector('fieldset');
    doc.addEventListener('focusin',e=>{target=e.target.closest('fieldset')||target;});
    for(const button of document.querySelectorAll('[data-quick]')){
        button.addEventListener('click',()=>{
            const row=target.querySelector('[data-part-name]').value?
                [...doc.querySelectorAll('fieldset')].find(x=>!x.querySelector('[data-part-name]').value):target;
            if(!row){target.querySelector('[data-part-code]').focus();return;}
            const part=row.querySelector('[data-part-name]');
            part.value=button.dataset.quick;
            part.dispatchEvent(new Event('input',{bubbles:true}));
            part.dispatchEvent(new Event('change',{bubbles:true}));
            row.querySelector('input[name^=qty]').focus();
        });
    }
    const selected=new WeakMap();
    async function suggest(row){
        const part=row.querySelector('select[name^=item]');
        const place=row.querySelector('select[name^=loc]');
        const day=doc.elements.day.value;
        const key=part.value+'/'+day;
        if(selected.get(row)===key)return;
        selected.set(row,key);
        if(place.dataset.auto){place.value='';delete place.dataset.auto;}
        if(!part.value || !day || place.value)return;
        try{
            const res=await fetch('/availability?'+new URLSearchParams({day,item:part.value}));
            if(!res.ok)return;
            const data=await res.json();
            const positive=Object.keys(data.locations).filter(id=>BigInt(data.locations[id])>0n);
            if(selected.get(row)!==key || place.value)return;
            if(positive.length===1 || (!positive.length && place.options.length===2)){
                place.value=positive[0]||place.options[1].value;
                place.dataset.auto='1';
                place.dispatchEvent(new Event('input',{bubbles:true}));
            }
        }catch{/* Leave the manual location selector available. */}
    }
    function changed(e){
        if(e.target.matches('select[name^=loc]') && e.isTrusted)delete e.target.dataset.auto;
        if(e.target.name==='day')doc.querySelectorAll('fieldset').forEach(suggest);
        if(e.target.matches('[data-part-code],[data-item-search],select[name^=item]'))suggest(e.target.closest('fieldset'));
    }
    document.addEventListener('input',changed);
    document.addEventListener('change',changed);
    doc.querySelectorAll('fieldset').forEach(suggest);
}

const count=document.querySelector('form[action="/inventory"]');
if(!count)return;
const rack=document.querySelector('#count-0'), shelf=document.querySelector('#count-1');
const dispute=document.querySelector('#count-disputed');
const status=document.querySelector('#count-status');
const pdf=document.querySelector('#count-pdf');
function display(){
    const url=new URL(pdf.href);
    url.searchParams.set('rack',rack.value);
    url.searchParams.set('shelf',shelf.value);
    pdf.href=url;
    for(const row of count.querySelectorAll('fieldset')){
        const again=row.querySelector('[name^=again]').checked;
        row.hidden=!!((rack.value && row.dataset.rack && row.dataset.rack!==rack.value) ||
            (shelf.value && row.dataset.shelf && row.dataset.shelf!==shelf.value) || (dispute.checked && !again));
        const raw=row.querySelector('[name^=qty]').value.trim().replace(',','.');
        const label=row.querySelector('.difference');
        row.classList.remove('surplus','deficit');
        label.textContent='';
        if(!/^\d+(?:[.]\d{1,3})?$/.test(raw))continue;
        const [whole,fraction='']=raw.split('.');
        const diff=BigInt(whole+fraction.padEnd(3,'0'))-BigInt(row.dataset.expected);
        const digits=(diff<0n?-diff:diff).toString().padStart(4,'0');
        const qty=digits.slice(0,-3)+','+digits.slice(-3);
        if(diff)row.classList.add(diff>0n?'surplus':'deficit');
        label.textContent=diff===0n?'Souhlasí':(diff>0n?'Přebytek ':'Manko ')+qty;
    }
}
document.querySelector('#count-filter').addEventListener('change',display);
let timer,dirty=false,saving=false,failed=false;
async function save(){
    clearTimeout(timer);
    if(saving || failed)return;
    saving=true;
    dirty=false;
    status.textContent='Ukládám…';
    try{
        const response=await fetch('/save-count',{method:'POST',body:new URLSearchParams(new FormData(count))});
        const data=await response.json();
        if(!response.ok)throw Error(data.error||'Uložení se nezdařilo.');
        count.elements.revision.value=data.revision;
        status.textContent='Uloženo · '+new Date().toLocaleTimeString('cs-CZ');
    }catch(error){
        failed=true;
        status.textContent='Neuloženo. '+error.message;
        status.classList.add('error');
    }finally{
        saving=false;
        if(dirty && !failed)save();
    }
}
count.addEventListener('input',e=>{
    if(e.target.name==='confirm')return;
    display();
    dirty=true;
    clearTimeout(timer);
    timer=setTimeout(save,650);
});
document.querySelector('#save-count').addEventListener('click',()=>{failed=false;status.classList.remove('error');save();});
count.addEventListener('submit',e=>{
    if(saving || failed || !count.elements.confirm || rack.value || shelf.value || dispute.checked){
        e.preventDefault();
        if(!failed)status.textContent=saving?'Vyčkejte na uložení.':'Před potvrzením zobrazte celý sklad.';
    }else {dirty=false;clearTimeout(timer);}
});
window.addEventListener('beforeunload',event=>{
    if(saving || failed || dirty){event.preventDefault();event.returnValue=true;}
});
display();
})();
