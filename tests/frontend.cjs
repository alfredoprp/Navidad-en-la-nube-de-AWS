// Prueba sin navegador, paquetes externos ni solicitudes de red.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const source = file => fs.readFileSync(path.join(__dirname, "../frontend", file), "utf8");

class Element {
  constructor() { this.children=[]; this.value=""; }
  append(...nodes) { this.children.push(...nodes); }
  prepend(node) { this.children.unshift(node); }
  replaceChildren(...nodes) { this.children=nodes; }
  insertRow() { const row=new Element(); this.append(row); return row; }
  insertCell() { return this.insertRow(); }
  setAttribute(name,value) { this[name]=value; }
  showModal() { this.open=true; }
  close() { this.open=false; }
  reset() { this.value=""; }
}
const dom = {};
for (const [,id] of source("index.html").matchAll(/\bid="([^"]+)"/g)) dom[id]=new Element();
const calls = [];
const context = {
  document:{getElementById:id=>dom[id], createElement:()=>new Element()},
  CONFIG:{api:"https://example.invalid",region:"us-east-1",client:"local"},
  Option:Element, URLSearchParams, confirm:()=>true,
  fetch:async(url,options)=>{
    calls.push([url,options.method]);
    let data;
    if (url.includes("cognito-idp")) data={AuthenticationResult:{IdToken:"local"}};
    else if (url.includes("/solicitudes?")) data={items:[{id_solicitud:"NAV-0001"}],
      total:1,paises:[],estados:{}};
    else if (url.endsWith("/integridad")) data={sanos:1000,alterados:0,eliminados:0,sin_historial_integro:[]};
    else if (url.endsWith("/incidentes")) data=[];
    else if (url.endsWith("/historial/NAV-0001")) data=[{evento:"INSERT",integra:true}];
    else if (url.endsWith("/restaurar/NAV-0001")) data={resultado:"restaurados"};
    else throw Error(url);
    return {ok:true,json:async()=>data};
  }
};
vm.runInNewContext(source("app.js"),context);
async function trigger(node,method="onclick") {
  await node[method]({currentTarget:node,preventDefault(){}});
  assert.equal(dom.formError.textContent,"");
}
async function test() {
  await trigger(dom.login,"onsubmit");
  assert.equal(dom.rows.children.length,1,dom.notice.textContent);
  await trigger(dom.add);
  assert.equal(dom.fields.children.length,10);
  dom.cancel.onclick();
  await trigger(dom.rows.children[0].children.at(-1).children[1]);
  assert.match(dom.summary.textContent,/1000 sanos/);
  await trigger(dom.versions.children[1]);
  assert.ok(calls.some(([url,method])=>url.endsWith("/restaurar/NAV-0001")&&method==="POST"));
  console.log("Panel OK: ingreso, lista, formulario, historial, integridad y restauración simulados.");
}
test().catch(error=>{console.error(error);process.exitCode=1;});
