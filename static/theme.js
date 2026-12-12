const button=document.getElementById('theme');
function apply(mode){document.documentElement.dataset.theme=mode; button.textContent=mode==='dark'?'☀ Denní režim':'◐ Noční režim'; button.setAttribute('aria-pressed',String(mode==='dark'));}
apply(localStorage.getItem('sklad-theme')||'light');
button.addEventListener('click',()=>{const mode=document.documentElement.dataset.theme==='dark'?'light':'dark';localStorage.setItem('sklad-theme',mode);apply(mode);});
