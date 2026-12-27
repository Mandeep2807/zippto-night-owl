const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'../dashboard.html'),'utf8');
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const elements={};function element(id){if(!elements[id])elements[id]={value:id==='scity'?'Bengaluru':id==='demand'||id==='fee'?'0':'All',innerHTML:'',textContent:'',className:'',dataset:{},selectedOptions:[{text:'All'}],add(){},addEventListener(){},classList:{add(){},remove(){}}};return elements[id]}
const context={document:{getElementById:element,querySelectorAll(){return []}},Option:function(text,value){this.text=text;this.value=value},console};
vm.createContext(context);vm.runInContext(script,context);
assert(elements.kpis.innerHTML.includes('1,73,726'));
element('band').value='Night';vm.runInContext('render()',context);assert(elements.kpis.innerHTML.includes('29,343'));assert(elements.kpis.innerHTML.includes('-21.5'));assert(elements.kpis.innerHTML.includes('85.72%'));
element('city').value='Hyderabad';vm.runInContext('render()',context);assert(elements.kpis.innerHTML.includes('5,061'));assert(elements.kpis.innerHTML.includes('-52.1'));
element('ask').value='Which city is worst?';vm.runInContext('ask()',context);assert(elements.askanswer.textContent.includes('Hyderabad'));
element('scity').value='Hyderabad';element('fee').value='60';vm.runInContext('scenario()',context);assert(elements.scenario.className.includes('good'));
console.log('PASS dashboard render, selectors, exact repeat, scenario, question router');
