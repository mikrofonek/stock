'use strict';
const add=document.getElementById('add-row');
if(add){add.addEventListener('click',()=>{const fields=add.form.querySelectorAll('fieldset');const i=fields.length;const source=Array.from(fields).reverse().find(x=>x.querySelector('select[name^=item]'));if(!source)return;const row=source.cloneNode(true);row.querySelector('legend').textContent='Položka '+(i+1);row.querySelectorAll('[name]').forEach(el=>{el.name=el.name.replace(/\d+$/,String(i));el.value='';});add.before(row);});}

document.addEventListener('input',event=>{if(!event.target.matches('[data-item-search]'))return;const query=event.target.value.toLocaleLowerCase('cs');const select=event.target.parentElement.querySelector('select');for(const option of select.options)option.hidden=!!option.value&&!option.textContent.toLocaleLowerCase('cs').includes(query);});
