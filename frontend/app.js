"use strict";
const $ = id => document.getElementById(id);
const states = ["Pendiente","En preparacion","Listo para envio","Enviado","Entregado"];
const labels = {id_solicitud:"ID",nombre:"Nombre",apellido:"Apellido",edad:"Edad",pais:"País",
  ciudad:"Ciudad",regalo:"Regalo",cantidad:"Cantidad",fecha_solicitud:"Fecha",estado_entrega:"Estado"};
let token, session, page = 1, editing;
const json = value => JSON.stringify(value,null,2);
function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}
function action(fn) {
  return async e => {
    e.preventDefault();
    const control = e.currentTarget;
    control.disabled = true;
    $("notice").textContent = $("formError").textContent = "";
    try { await fn(); }
    catch (err) { $($("editor").open ? "formError":"notice").textContent = err.message; }
    finally { if (!["next","prev"].includes(control.id)) control.disabled = false; }
  };
}
function button(label,fn) {
  const node = element("button",label);
  node.onclick = action(fn);
  return node;
}
async function api(path,method="GET",data) {
  const response = await fetch(CONFIG.api+path, {method,headers:{
    Authorization:"Bearer "+token,"Content-Type":"application/json"},body:JSON.stringify(data)});
  if (response.status === 401) throw Error("Sesión vencida. Recarga e ingresa de nuevo.");
  const result = await response.json();
  if (!response.ok) throw Error(result.error || result.message || "Error de la API");
  return result;
}
$("login").onsubmit = action(async () => {
  if (!CONFIG.api) throw Error("Genera config.js con los outputs del stack.");
  const username = $("user").value;
  const step = session ? "RespondToAuthChallenge" : "InitiateAuth";
  const body = session ? {ChallengeName:"NEW_PASSWORD_REQUIRED",Session:session,
    ChallengeResponses:{USERNAME:username,NEW_PASSWORD:$("newPass").value}} :
    {AuthFlow:"USER_PASSWORD_AUTH",AuthParameters:{USERNAME:username,PASSWORD:$("password").value}};
  const response = await fetch("https://cognito-idp."+CONFIG.region+".amazonaws.com/",{
    method:"POST", headers:{"Content-Type":"application/x-amz-json-1.1",
      "X-Amz-Target":"AWSCognitoIdentityProviderService."+step},
    body:JSON.stringify({...body,ClientId:CONFIG.client})});
  const auth = await response.json();
  if (auth.ChallengeName === "NEW_PASSWORD_REQUIRED") {
    session = auth.Session;
    $("challenge").hidden = false;
    $("newPass").required = true;
    return;
  }
  if (!auth.AuthenticationResult) throw Error(auth.message || "Acceso denegado");
  token = auth.AuthenticationResult.IdToken;
  $("login").reset();
  $("login").hidden = true;
  $("logout").hidden = $("workspace").hidden = false;
  await tab(false);
});
$("logout").onclick = () => location.reload();
function options(node,values,label) {
  const prior = node.value;
  node.replaceChildren(...values.map(v=>new Option(v,v)));
  if (label) node.prepend(new Option(label,""));
  if (values.includes(prior)) node.value = prior;
  else node.selectedIndex = 0;
}
options($("state"),states,"Todos los estados");
async function list() {
  const params = new URLSearchParams({pagina:page,q:$("term").value,pais:$("country").value,
    estado:$("state").value});
  const res = await api("/solicitudes?"+params);
  const last = Math.max(1,Math.ceil(res.total/20));
  if (page>last) {page=last; return list();}
  options($("country"),res.paises,"Todos los países");
  $("counts").replaceChildren(...states.map(s=>{
    const card = element("div",s);
    card.append(element("strong",res.estados[s]||0));
    return card;
  }));
  $("rows").replaceChildren();
  for (const r of res.items) {
    const id = r.id_solicitud, row = $("rows").insertRow();
    for (const value of [id,r.nombre+" "+r.apellido,r.edad,r.ciudad+", "+r.pais,
      r.cantidad+" × "+r.regalo,r.fecha_solicitud,r.estado_entrega]) row.insertCell().textContent=value;
    row.insertCell().append(button("Editar",()=>edit(r)),button("Historial",async()=>{
      $("lookupId").value=id; await tab(true); await historyForId();
    }),button("Eliminar",async()=>{
      if (confirm("¿Eliminar "+id+"?")) {await api("/solicitudes/"+id,"DELETE"); await list();}
    }));
  }
  $("prev").disabled=page===1;
  $("next").disabled=page===last;
  $("page").textContent=res.total+" resultados · "+page+" / "+last;
}
$("prev").onclick=action(()=>{page--;return list();});
$("next").onclick=action(()=>{page++;return list();});
$("filters").onsubmit=action(()=>{page=1;return list();});
function edit(row) {
  editing=!!row;
  $("fields").replaceChildren();
  for (const [key,title] of Object.entries(labels)) {
    const label=element("label",title);
    const input=document.createElement(key==="estado_entrega"?"select":"input");
    input.name=key;
    input.required=true;
    if (key==="estado_entrega") options(input,states);
    else if (key==="fecha_solicitud") input.type="date";
    else if (["edad","cantidad"].includes(key)) {
      input.type="number";input.min=1;input.max=key==="edad"?17:3;
    } else input.maxLength=120;
    if (key==="id_solicitud") {input.pattern="NAV-[0-9]{4}";input.readOnly=editing;}
    if (row) input.value=row[key]??"";
    label.append(input);
    $("fields").append(label);
  }
  $("editor").showModal();
}
$("add").onclick=action(()=>edit());
$("cancel").onclick=()=>$("editor").close();
$("edit").onsubmit=action(async()=>{
  const data=Object.fromEntries(new FormData($("edit")));
  data.edad=Number(data.edad);data.cantidad=Number(data.cantidad);
  await api("/solicitudes"+(editing?"/"+data.id_solicitud:""),editing?"PUT":"POST",data);
  $("editor").close();
  await list();
});
async function check() {
  const r=await api("/integridad");
  $("summary").textContent=r.sanos+" sanos · "+r.alterados+" alterados · "+r.eliminados+
    " eliminados · "+r.sin_historial_integro.length+" sin referencia";
  $("diff").textContent=json(r);
  const incidents=await api("/incidentes");
  $("incidents").replaceChildren(...incidents.map(i=>element("p",i.fecha+" · "+i.total+" cambios en 60 s")));
  if (!incidents.length) $("incidents").textContent="Sin incidentes registrados";
}
async function historyForId() {
  const key=$("lookupId").value;
  const events=await api("/historial/"+key);
  const box=$("versions");
  box.replaceChildren(element("p",key+" · "+events.length+" eventos"));
  const restore=async timestamp=>{
    if (confirm("¿Restaurar "+key+"?")) {
      const res=await api("/restaurar/"+key,"POST",{timestamp});
      $("notice").textContent=key+" · "+res.resultado+". El historial puede tardar unos segundos.";
      await check();
    }
  };
  if (events.length) box.append(button("Restaurar última íntegra",()=>restore()));
  for (const event of events) {
    const details=element("details","");
    details.append(element("summary",event.fecha+" · "+event.evento+" · "+event.origen));
    if (event.integra) details.append(button("Restaurar esta versión",()=>restore(event.timestamp)));
    details.append(element("pre",json(event)));
    box.append(details);
  }
}
$("bulk").onclick=action(async()=>{
  if (!$("since").value) throw Error("Selecciona una fecha y hora local.");
  const desde=new Date($("since").value).toISOString();
  if (!confirm("¿Revertir los cambios desde "+desde+"?")) return;
  $("result").textContent=json(await api("/restaurar-masivo","POST",{desde}));
  await check();
});
async function tab(audit) {
  $("listing").hidden=audit;$("audit").hidden=!audit;
  $("listTab").setAttribute("aria-pressed",String(!audit));
  $("auditTab").setAttribute("aria-pressed",String(audit));
  await (audit?check():list());
}
$("lookup").onsubmit=action(historyForId);
$("check").onclick=action(check);
$("listTab").onclick=action(()=>tab(false));
$("auditTab").onclick=action(()=>tab(true));
