'use strict';
const source=document.getElementById('chart-data');
if(source){
  const data=JSON.parse(source.dataset.values);
  const color=getComputedStyle(document.documentElement).getPropertyValue('--text');
  Chart.defaults.color=color;
  new Chart(document.getElementById('flow-chart'),{type:'bar',data:{labels:data.flows.map(x=>x[0]),datasets:[{label:'Příjem CZK',data:data.flows.map(x=>Number(x[1][0])),backgroundColor:'#23835a'},{label:'Výdej CZK',data:data.flows.map(x=>Number(x[1][1])),backgroundColor:'#a46b2b'}]},options:{animation:false,scales:{y:{beginAtZero:true}}}});
  new Chart(document.getElementById('value-chart'),{type:'line',data:{labels:data.values.map(x=>x[0]),datasets:[{label:'Hodnota FIFO CZK',data:data.values.map(x=>Number(x[1])),borderColor:'#245b86'}]},options:{animation:false}});
  for(const button of document.querySelectorAll('[data-chart-export]'))button.addEventListener('click',()=>{const link=document.createElement('a');link.download=button.dataset.chartExport+'.png';link.href=document.getElementById(button.dataset.chartExport).toDataURL('image/png');link.click();});
}

const warehouses=document.getElementById('warehouse-data');
if(warehouses){const values=JSON.parse(warehouses.dataset.values);Chart.defaults.color=getComputedStyle(document.documentElement).getPropertyValue('--text');new Chart(document.getElementById('warehouse-chart'),{type:'doughnut',data:{labels:values.map(x=>x[0]),datasets:[{data:values.map(x=>Number(x[1])),backgroundColor:['#245b86','#23835a','#a46b2b','#586c86','#a85886']}]},options:{animation:false,aspectRatio:3}});}
