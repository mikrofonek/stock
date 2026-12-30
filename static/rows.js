'use strict';

const add=document.getElementById('add-row');
const preview=document.getElementById('preview');
const panel=document.getElementById('document-preview');
const selector='[data-part-code],[data-item-search]';
const normalize=s=>s.trim().toLocaleLowerCase('cs').normalize('NFD').replace(/\p{M}/gu,'');
const words=s=>normalize(s).split(/\s+/).filter(Boolean);
const compact=text=>text.replace(/[\s\-./_]+/g,'');
const matches=(text,terms)=>terms.every(term=>text.includes(term) ||
    (compact(term) && compact(text).includes(compact(term))));
const scanCodes=JSON.parse(document.querySelector('#scanner')?.dataset.codes||'{}');
const picker=input=>input.matches('[data-part-code]')
    ? input.closest('fieldset').querySelector('[data-part-name]')
    : input.closest('label').querySelector('select');

const results=document.createElement('div');
results.id='part-results';
results.hidden=true;
results.setAttribute('role','listbox');
results.setAttribute('aria-label','Nalezené díly');
document.body.append(results);
let active=null, highlighted=-1;
const optionText=new WeakMap();

function setupSearch(input){
    input.setAttribute('role','combobox');
    input.setAttribute('aria-autocomplete','list');
    input.setAttribute('aria-controls',results.id);
    input.setAttribute('aria-expanded','false');
}
document.querySelectorAll(selector).forEach(setupSearch);

function hideResults(){
    if(active){
        active.setAttribute('aria-expanded','false');
        active.removeAttribute('aria-activedescendant');
    }
    active=null;
    highlighted=-1;
    results.hidden=true;
    results.replaceChildren();
}

function positionResults(){
    if(!active)return;
    const rect=active.getBoundingClientRect();
    const below=window.innerHeight-rect.bottom-10;
    const above=rect.top-10;
    const up=below<190 && above>below;
    const width=Math.min(Math.max(405,rect.width),window.innerWidth-16);
    Object.assign(results.style,{
        width:width+'px',
        left:Math.max(8,Math.min(rect.left,window.innerWidth-width-8))+'px',
        maxHeight:Math.max(0,Math.min(290,up?above:below))+'px',
        top:up?'auto':(rect.bottom+3)+'px',
        bottom:up?(window.innerHeight-rect.top+3)+'px':'auto'
    });
}
window.addEventListener('resize',positionResults);
window.addEventListener('scroll',positionResults,true);

function findParts(input){
    hideResults();
    const select=picker(input);
    const query=input.value.trim();
    const terms=words(query);
    const found=[];
    let exact=null;
    for(const option of select.options){
        if(!option.value)continue;
        if(!optionText.has(option))optionText.set(option,normalize(option.textContent));
        if(matches(optionText.get(option),terms))found.push(option);
        if(option.dataset.code===query)exact=option;
        else if(query && scanCodes[option.value]===query && !exact)exact=option;
    }
    if(!exact && found.length===1 && found[0].dataset.code &&
       normalize(found[0].dataset.code)===normalize(query))exact=found[0];
    // Never submit an old selection after the user edits its search text.
    select.value=exact?.value || '';
    input.setCustomValidity(query && !exact?'Vyberte díl ze seznamu nebo vymažte hledaný text.':'');
    if(!terms.length || exact)return;
    active=input;
    input.setAttribute('aria-expanded','true');
    const status=document.createElement('div');
    status.className='part-status';
    status.setAttribute('role','status');
    status.textContent=found.length ? 'Nalezeno: '+found.length+' • vyberte díl'
        : select.options.length<=1 ? 'Zatím není co vybrat. Založte skladovou kartu.'
        : 'Nenalezen žádný díl. Zkuste kratší název nebo ověřte číslo ve skladových kartách.';
    results.append(status);
    for(const option of found){
        const row=document.createElement('div');
        row.id='part-result-'+option.index;
        row.setAttribute('role','option');
        row.setAttribute('aria-selected','false');
        row.dataset.value=option.value;
        row.textContent=option.textContent;
        results.append(row);
    }
    results.hidden=false;
    results.scrollTop=0;
    positionResults();
}

function choose(row){
    const select=picker(active);
    select.value=row.dataset.value;
    select.dispatchEvent(new Event('input',{bubbles:true}));
    select.dispatchEvent(new Event('change',{bubbles:true}));
}
results.addEventListener('mousedown',e=>e.preventDefault());
results.addEventListener('click',e=>{
    const row=e.target.closest('[role=option]');
    if(active && row)choose(row);
});
document.addEventListener('focusout',e=>{if(e.target===active)hideResults();});
document.addEventListener('focusin',e=>{
    if(e.target.matches(selector) && e.target.validity.customError)findParts(e.target);
});
document.addEventListener('input',e=>{
    if(e.target.matches(selector))findParts(e.target);
});
document.addEventListener('change',e=>{
    if(!e.target.matches('select[name^=item]'))return;
    const select=e.target;
    const input=select.matches('[data-part-name]')
        ? select.closest('fieldset').querySelector('[data-part-code]')
        : select.closest('label').querySelector('[data-item-search]');
    if(!input)return;
    input.value=select.selectedOptions[0]?.dataset.code || '';
    input.setCustomValidity('');
    hideResults();
});
document.addEventListener('keydown',e=>{
    if(!e.target.matches(selector) || e.isComposing)return;
    if(e.key==='Escape' && active){e.preventDefault();hideResults();return;}
    if(e.key==='Enter'){
        e.preventDefault();
        if(active){
            const options=results.querySelectorAll('[role=option]');
            if(highlighted>=0)choose(options[highlighted]);
            else if(options.length===1)choose(options[0]);
        }
        return;
    }
    if(!['ArrowDown','ArrowUp'].includes(e.key))return;
    if(!active && e.target.value.trim())findParts(e.target);
    if(!active)return;
    e.preventDefault();
    const options=results.querySelectorAll('[role=option]');
    if(!options.length)return;
    if(highlighted>=0)options[highlighted].setAttribute('aria-selected','false');
    highlighted=e.key==='ArrowDown'?Math.min(options.length-1,highlighted+1):Math.max(0,highlighted-1);
    const row=options[highlighted];
    row.setAttribute('aria-selected','true');
    active.setAttribute('aria-activedescendant',row.id);
    row.scrollIntoView({block:'nearest'});
});

const cards=document.getElementById('card-search');
if(cards){
    const links=document.querySelectorAll('#card-links li');
    const rows=document.querySelectorAll('main table:first-of-type tbody tr');
    cards.addEventListener('input',()=>{
        const terms=words(cards.value);
        let count=0;
        links.forEach((link,i)=>{
            const show=matches(normalize(link.textContent+' '+(link.dataset.more||'')),terms);
            link.hidden=rows[i].hidden=!show;
            if(show)count++;
        });
        document.getElementById('card-result').textContent=!terms.length?'':count?'Nalezeno: '+count:'Žádná karta neodpovídá. Zkuste kratší text.';
    });
}

function addRow(){
    const fields=add.form.querySelectorAll('fieldset');
    const source=Array.from(fields).reverse().find(x=>x.querySelector('select[name^=item]'));
    if(!source)return;
    const row=source.cloneNode(true);
    row.querySelector('legend').textContent='Položka '+(fields.length+1);
    if(row.querySelector('.row-index')){
        row.querySelector('.row-index').textContent=fields.length+1;
        row.querySelector('.remove-line').setAttribute('aria-label','Odebrat položku '+(fields.length+1));
        const total=row.querySelector('.row-total');
        if(total)total.textContent='—';
    }
    row.querySelectorAll('input,select').forEach(el=>{
        if(el.type==='checkbox'){
            el.checked=false;
            el.name=el.name.replace(/\d+$/,String(fields.length));
            return;
        }
        delete el.dataset.auto;
        if(el.name)el.name=el.name.replace(/\d+$/,String(fields.length));
        el.value='';
        el.removeAttribute('aria-invalid');
        el.removeAttribute('aria-activedescendant');
    });
    row.querySelectorAll(selector).forEach(setupSearch);
    row.querySelector('.row-error')?.remove();
    row.querySelector('.available')?.remove();
    row.classList.remove('surplus','deficit');
    if(row.querySelector('.difference'))row.querySelector('.difference').textContent='';
    if(add.form.matches('[action="/receipt"],[action="/issue"]'))source.after(row);
    else add.before(row);
    return row;
}
if(add)add.addEventListener('click',()=>{
    const row=addRow();
    row?.querySelector(selector)?.focus();
});
const ten=document.getElementById('add-ten');
if(ten){
    const form=ten.form;
    const counter=document.getElementById('receipt-count');
    const totalField=document.getElementById('receipt-total');
    const scaled=s=>{
        const m=/^(\d{1,13})(?:[,.](\d{1,3}))?$/.exec(s.trim());
        return m?BigInt(m[1])*1000n+BigInt((m[2]||'').padEnd(3,'0')):null;
    };
    const money=n=>{
        const k=n/10000n,rem=n%10000n;
        const cents=k+BigInt(rem>5000n || (rem===5000n && k%2n===1n));
        return (cents/100n).toLocaleString('cs-CZ')+','+String(cents%100n).padStart(2,'0');
    };
    const update=()=>{
        let total=0n,count=0;
        const rows=form.querySelectorAll('fieldset');
        for(const row of rows){
            const part=row.querySelector('[data-part-name]').value;
            if(part)count++;
            if(!totalField)continue;
            const q=scaled(row.querySelector('[name^=qty]').value);
            const price=scaled(row.querySelector('[name^=price]').value);
            const value=part && q>0n && price!==null?q*price:null;
            row.querySelector('.row-total').textContent=value===null?'—':money(value);
            total+=value??0n;
        }
        counter.textContent='Vybráno '+count+' / '+rows.length;
        if(totalField)totalField.textContent='Celkem bez DPH '+money(total)+' Kč';
    };
    form.addEventListener('click',e=>{
        const btn=e.target.closest('.remove-line');
        if(!btn)return;
        const row=btn.closest('fieldset');
        const index=Array.from(form.querySelectorAll('fieldset')).indexOf(row);
        if(form.querySelectorAll('fieldset').length===1)addRow();
        row.remove();
        const rows=form.querySelectorAll('fieldset');
        rows.forEach((r,i)=>{
            r.querySelector('legend').textContent='Položka '+(i+1);
            r.querySelector('.row-index').textContent=i+1;
            r.querySelector('.remove-line').setAttribute('aria-label','Odebrat položku '+(i+1));
            r.querySelectorAll('[name]').forEach(x=>x.name=x.name.replace(/\d+$/,String(i)));
        });
        form.dispatchEvent(new Event('input',{bubbles:true}));
        rows[Math.min(index,rows.length-1)].querySelector(selector).focus();
    });
    document.addEventListener('keydown',e=>{
        if(e.key!=='Enter'||e.isComposing||e.target.form!==form)return;
        const row=e.target.closest('fieldset');
        if(!row||!e.target.matches('input,select'))return;
        e.preventDefault();
        const [code,part,loc,qty,price]=row.querySelectorAll('input,select');
        if(e.target===code&&!part.value)return;
        let next;
        if(e.target===(price||qty)){
            next=(row.nextElementSibling||addRow()).querySelector(selector);
            update();
        }else if(e.target===qty)next=price;
        else next=loc.value||e.target===loc?qty:loc;
        next.focus();
        if(next.tagName==='INPUT')next.select();
    });
    ten.addEventListener('click',()=>{
        const first=addRow();
        for(let i=1;i<10;i++)addRow();
        first?.querySelector(selector)?.focus();
        update();
    });
    add.addEventListener('click',update);
    form.addEventListener('change',update);
    form.addEventListener('input',()=>queueMicrotask(update));
    queueMicrotask(update);
}

function checkRows(form){
    form.querySelectorAll('.row-error').forEach(el=>el.remove());
    let filled=0;
    const rows=form.querySelectorAll('fieldset');
    for(const row of rows){
        const part=row.querySelector('select[name^=item]');
        if(!part)continue;
        const input=row.querySelector(selector);
        const loc=row.querySelector('[name^=loc]');
        const target=row.querySelector('[name^=target]');
        const qty=row.querySelector('[name^=qty]');
        const price=row.querySelector('[name^=price]');
        const invalid=(el,message)=>{
            const warning=document.createElement('div');
            warning.className='row-error';
            warning.setAttribute('role','alert');
            warning.textContent=row.querySelector('legend').textContent+' – '+message;
            row.append(warning);
            el.setAttribute('aria-invalid','true');
            el.focus();
            row.scrollIntoView({block:'center'});
            return false;
        };
        if(![input,part,loc,target,qty,price].some(el=>el?.value.trim()))continue;
        if(!part.value)return invalid(input,'Vyberte díl podle čísla nebo názvu.');
        if(!loc.value)return invalid(loc,'Vyberte umístění dílu.');
        if(target && (!target.value || target.value===loc.value))
            return invalid(target,'Vyberte jiné cílové umístění.');
        const valid=s=>/^\d+(?:[.,]\d{1,3})?$/.test(s.trim());
        if(!valid(qty.value) || !/[1-9]/.test(qty.value))
            return invalid(qty,'Zadejte kladné množství, nejvýše na tři desetinná místa.');
        if(price && !valid(price.value))
            return invalid(price,'Zadejte cenu za jednotku bez DPH, třeba 120,50. Nula je povolená.');
        filled++;
    }
    if(!filled){
        const first=rows[0].querySelector(selector);
        first.focus();
        const warning=document.createElement('div');
        warning.className='row-error';
        warning.setAttribute('role','alert');
        warning.textContent='Vyberte alespoň jeden díl podle čísla nebo názvu.';
        rows[0].append(warning);
        return false;
    }
    return true;
}

if(preview || (add && !add.form.matches('[action="/inventory"]'))){
    const form=(preview || add).form;
    form.addEventListener('input',()=>{
        form.querySelectorAll('.row-error').forEach(el=>el.remove());
        form.querySelectorAll('[aria-invalid]').forEach(el=>el.removeAttribute('aria-invalid'));
    });
    form.addEventListener('submit',e=>{if(!checkRows(form))e.preventDefault();});
}

if(preview){
    const form=preview.form;
    if(panel.dataset.retry){
        const draft=JSON.parse(panel.dataset.retry);
        // Only restore submitted form controls. Never overwrite CSRF or document links.
        let count=form.querySelectorAll('fieldset').length;
        while(add && Object.hasOwn(draft,'item'+count)){
            addRow();
            count++;
        }
        for(const [name,value] of Object.entries(draft)){
            const field=form.elements.namedItem(name);
            if(!field)continue;
            field.value=value;
            if(field.matches('[data-part-name]'))field.dispatchEvent(new Event('change',{bubbles:true}));
        }
    }
    let revision=0;
    form.addEventListener('input',()=>{
        revision++;
        panel.hidden=true;
    });
    preview.addEventListener('click',async ()=>{
        if(!form.reportValidity() || !checkRows(form))return;
        const current=++revision;
        preview.disabled=true;
        panel.hidden=false;
        panel.textContent='Počítám ceny…';
        try {
            const response=await fetch(form.action+'-preview',{
                method:'POST',body:new URLSearchParams(new FormData(form))
            });
            const body=await response.text();
            if(current!==revision)return;
            if(response.headers.get('X-Sklad-Preview')==='1') panel.innerHTML=body;
            else panel.textContent=response.status===400 ? body : 'Náhled není dostupný. Zkontrolujte přihlášení.';
            panel.scrollIntoView({block:'nearest'});
        } catch {
            panel.textContent='Náhled se nepodařilo načíst. Doklad nebyl uložen.';
        } finally {
            preview.disabled=false;
        }
    });
}

const stockFilter=document.getElementById('stock-filter');
if(stockFilter){
    const paths=JSON.parse(stockFilter.dataset.paths);
    const [warehouse,rack,shelf]=['warehouse','rack','shelf'].map(k=>stockFilter.elements.namedItem(k));
    function limitChoices(select,values){
        for(const option of select.options){
            option.hidden=option.disabled=!!option.value && !values.has(option.value);
        }
        if(!values.has(select.value))select.value='';
    }
    function syncLocations(){
        const available=paths.filter(p=>!warehouse.value || p[0]===warehouse.value);
        limitChoices(rack,new Set(available.map(p=>p[1])));
        limitChoices(shelf,new Set(available.filter(p=>!rack.value || p[1]===rack.value).map(p=>p[2])));
    }
    warehouse.addEventListener('change',syncLocations);
    rack.addEventListener('change',syncLocations);
    syncLocations();
}

const issueForm=document.querySelector('form[action="/issue"]');
if(issueForm){
    let generation=0;
    const formatQty=n=>{
        const digits=(n<0n?-n:n).toString().padStart(4,'0');
        const fraction=digits.slice(-3).replace(/0+$/,'');
        return (n<0n?'-':'')+digits.slice(0,-3)+(fraction?','+fraction:'');
    };
    const readQty=value=>{
        const [whole,fraction='']=value.trim().replace(',','.').split('.');
        return /^\d+(?:[.,]\d{1,3})?$/.test(value.trim())?BigInt(whole+fraction.padEnd(3,'0')):0n;
    };
    let current=new Map();
    function refresh(force=false){
        const day=issueForm.elements.day.value;
        const token=++generation;
        const selected=new Map();
        const previous=new Map();
        for(const row of issueForm.querySelectorAll('fieldset')){
            const item=row.querySelector('[data-part-name]').value;
            const loc=row.querySelector('select[name^=loc]').value;
            let info=row.querySelector('.available');
            if(!info){
                info=document.createElement('p');
                info.className='available';
                info.setAttribute('role','status');
                row.querySelector('.remove-line').before(info);
            }
            info.hidden=!day || !item;
            info.classList.remove('shortage');
            if(info.hidden){info.textContent='';continue;}
            const key=day+'/'+item;
            let pending=selected.get(key) || (!force && current.get(key));
            if(!pending){
                info.textContent='Zjišťuji dostupnost…';
                pending=fetch('/availability?'+new URLSearchParams({day,item}))
                    .then(r=>r.ok?r.json():Promise.reject()).catch(()=>null);
            }
            selected.set(key,pending);
            const place=key+'/'+loc;
            const used=previous.get(place)||0n;
            const qty=readQty(row.querySelector('input[name^=qty]').value);
            if(loc)previous.set(place,used+qty);
            pending.then(data=>{
                if(token!==generation)return;
                if(!data){info.textContent='Dostupnost se nepodařilo načíst. Obnovte stránku.';return;}
                const total=Object.values(data.locations).reduce((a,v)=>a+BigInt(v),0n);
                const local=BigInt(data.locations[loc]||'0');
                const remaining=local-used;
                const unit=data.unit;
                info.textContent=loc?'Na místě: '+formatQty(local)+' '+unit+' · ':'Vyberte umístění. ';
                info.textContent+='Celkem: '+formatQty(total)+' '+unit;
                if(used)info.textContent+=' · Po předchozích řádcích: '+formatQty(remaining)+' '+unit;
                if(loc && qty>remaining){
                    info.classList.add('shortage');
                    info.textContent+=' · Chybí '+formatQty(qty-remaining)+' '+unit;
                }
            });
        }
        current=selected;
    }
    document.addEventListener('input',e=>{
        if(e.target===issueForm || e.target.form===issueForm)refresh();
    });
    issueForm.addEventListener('change',e=>refresh(e.target.matches('select[name^=loc]')));
    window.addEventListener('focus',()=>refresh(true));
    refresh();
}
