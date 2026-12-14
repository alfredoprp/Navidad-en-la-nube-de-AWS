"use strict";
const $ = id => document.getElementById(id);
const states = ["Pendiente","En preparacion","Listo para envio","Enviado","Entregado"];
const labels = {id_solicitud:"ID",nombre:"Nombre",apellido:"Apellido",edad:"Edad",pais:"País",
  ciudad:"Ciudad",regalo:"Regalo",cantidad:"Cantidad",fecha_solicitud:"Fecha",estado_entrega:"Estado"};
let token, session, page = 1, editing, report, listRun = 0, checkRun = 0, lookupRun = 0;
const displayStates = ["Pendiente","En preparación","Listo para envío","Enviado","Entregado"];
const display = state => displayStates[states.indexOf(state)] || state;
const local = date => date ? new Date(date).toLocaleString("es-EC",{
  day:"2-digit",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit",second:"2-digit"
}) : "";
function success(message) {
  $("notice").setAttribute("data-ok","true");
  $("notice").textContent=message;
}
function autoHealStatus() {
  if (typeof CONFIG.autoHeal !== "boolean") return "AutoHeal · configuración sin consultar";
  return "AutoHeal "+(CONFIG.autoHeal?"activo":"inactivo")+" al "+local(CONFIG.checkedAt);
}
function metric(label,value,tone) {
  const box=element("div",label);
  box.className="stat";
  box.setAttribute("data-tone",tone);
  box.append(element("strong",value));
  return box;
}
function iconButton(label,id,name,fn) {
  const node=button("",fn);
  node.title=label+" "+id;
  node.setAttribute("aria-label",node.title);
  // Solo se insertan los identificadores de iconos definidos en este archivo.
  node.innerHTML='<svg aria-hidden="true"><use href="#'+name+'Icon"/></svg>';
  return node;
}
const json = value => JSON.stringify(value,null,2);
function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}
let noticeTimer;
function action(fn) {
  return async e => {
    e.preventDefault();
    const control = e.currentTarget;
    if (control.busy) return;
    control.busy = true;
    const trigger=e.submitter || control;
    trigger.disabled = true;
    trigger.setAttribute("aria-busy","true");
    clearTimeout(noticeTimer);
    $("notice").setAttribute("data-ok","false");
    $("loginError").textContent="";
    $("notice").textContent = $("formError").textContent = "";
    try { await fn(); }
    catch (err) {
      const area=$("editor").open ? "formError" : token ? "notice" : "loginError";
      $(area).textContent=err.message;
    } finally {
      if ($("notice").textContent) noticeTimer=setTimeout(()=>{$("notice").textContent="";},9000);
      control.busy=false;
      trigger.setAttribute("aria-busy","false");
      if (!["next","prev"].includes(control.id)) trigger.disabled=false;
    }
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
    $("newPass").focus();
    return;
  }
  if (!auth.AuthenticationResult) {
    const error=auth.__type?.split("#").pop();
    if (error==="NotAuthorizedException" || error==="UserNotFoundException")
      throw Error("Revisa tu usuario y contraseña.");
    throw Error(auth.message || "Acceso denegado");
  }
  token = auth.AuthenticationResult.IdToken;
  session=undefined;
  $("login").reset();
  $("welcome").hidden = true;
  $("logout").hidden = $("workspace").hidden = false;
  await tab(false);
});
$("notice").onclick=()=>{$("notice").textContent="";};
$("logout").onclick = () => location.reload();
function options(node,values,label) {
  const prior = node.value;
  node.replaceChildren(...values.map(v=>new Option(display(v),v)));
  if (label) node.prepend(new Option(label,""));
  if (values.includes(prior)) node.value = prior;
  else node.selectedIndex = 0;
}
options($("state"),states,"Todos los estados");
async function list() {
  const run=++listRun;
  const params = new URLSearchParams({pagina:page,q:$("term").value,pais:$("country").value,
    estado:$("state").value});
  const res = await api("/solicitudes?"+params);
  if (run!==listRun) return;
  const last = Math.max(1,Math.ceil(res.total/20));
  if (page>last) {page=last; return list();}
  options($("country"),res.paises,"Todos los países");
  const total=Object.values(res.estados).reduce((a,b)=>a+b,0);
  if (!$("listing").hidden) $("context").textContent=total+" solicitudes en "+res.paises.length+" países · Distribución por estado";
  $("total").textContent="("+res.total+")";
  $("empty").hidden=res.total>0;
  $("counts").replaceChildren(...states.map((state,i)=>{
    const count=res.estados[state]||0;
    const card=button("",()=>{
      $("state").value=$("state").value===state ? "" : state;
      page=1;
      return list();
    });
    card.setAttribute("aria-pressed",String(state===$("state").value));
    card.setAttribute("data-tone",i);
    const meter=element("meter","");
    meter.max=total||1;
    meter.value=count;
    meter.setAttribute("aria-hidden","true");
    card.append(element("span",display(state)),
      element("em",Math.round(100*count/(total||1))+" %"),element("strong",count),meter);
    return card;
  }));
  $("rows").replaceChildren();
  for (const r of res.items) {
    const id = r.id_solicitud, row = $("rows").insertRow();
    for (const value of [id,r.nombre+" "+r.apellido,r.edad,r.ciudad+", "+r.pais,
      r.cantidad+" × "+r.regalo,r.fecha_solicitud]) row.insertCell().textContent=value;
    const pill=element("span",display(r.estado_entrega)||"Sin estado");
    pill.className="pill";
    pill.setAttribute("data-tone",states.indexOf(r.estado_entrega));
    row.insertCell().append(pill);
    row.insertCell().append(iconButton("Editar",id,"edit",()=>edit(r)),iconButton("Historial",id,"time",async()=>{
      $("lookupId").value=id; await tab(true); await historyForId();
    }),iconButton("Eliminar",id,"delete",async()=>{
      if (confirm("¿Eliminar "+id+"?")) {await api("/solicitudes/"+id,"DELETE"); await list(); success(id+" eliminada.");}
    }));
  }
  $("prev").disabled=page===1;
  $("next").disabled=page===last;
  $("page").textContent=res.total+(res.total===1?" resultado":" resultados")+" · "+page+" / "+last;
}
$("prev").onclick=action(()=>{page--;return list();});
$("next").onclick=action(()=>{page++;return list();});
$("filters").onsubmit=action(()=>{page=1;return list();});
$("reset").onclick=action(()=>{
  $("term").value=$("country").value=$("state").value="";
  page=1;return list();
});
function edit(row) {
  editing=!!row;
  $("editTitle").textContent=editing?"Editar "+row.id_solicitud:"Nueva solicitud";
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
  success(data.id_solicitud+(editing?" actualizada.":" creada."));
});
async function check() {
  const run=++checkRun;
  $("export").disabled=true;
  $("summary").textContent="Verificando la tabla y el historial…";
  $("diff").textContent="";
  $("health").replaceChildren();
  $("incidents").replaceChildren();
  const r=await api("/integridad").catch(err=>{
    $("summary").textContent="No se pudo verificar la integridad.";
    throw err;
  });
  if (run!==checkRun) return;
  $("health").replaceChildren(metric("Sanos",r.sanos,4),metric("Alterados",r.alterados,0),
    metric("Eliminados",r.eliminados,5),metric("Sin referencia",r.sin_historial_integro.length,1));
  const consulted=new Date().toISOString();
  $("summary").textContent="Última verificación · "+local(consulted);
  $("diff").textContent=json(r);
  $("incidents").textContent="Consultando incidentes…";
  const incidents=await api("/incidentes").catch(err=>{
    $("incidents").textContent="No se pudieron consultar los incidentes.";
    throw err;
  });
  if (run!==checkRun) return;
  report={consulta:consulted,region:CONFIG.region,integridad:r,incidentes:incidents};
  $("export").disabled=false;
  $("incidents").replaceChildren(...incidents.map(i=>{
    const item=element("div","");
    item.className="incident";
    item.append(element("strong",i.total+" cambios"),element("time",local(i.fecha)));
    return item;
  }));
  if (!incidents.length) $("incidents").textContent="Sin incidentes registrados";
}
$("export").onclick=action(()=>{
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([json(report)],{type:"application/json"}));
  link.download="santa-cloud-"+report.consulta.replace(/[:.]/g,"-")+".json";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
});
async function historyForId() {
  const run=++lookupRun;
  $("versions").replaceChildren();
  const key=$("lookupId").value;
  const events=await api("/historial/"+key);
  if (run!==lookupRun) return;
  const box=$("versions");
  box.replaceChildren(element("p",key+" · "+events.length+(events.length===1?" evento":" eventos")));
  const restore=async timestamp=>{
    if (confirm("¿Restaurar "+key+"?")) {
      const res=await api("/restaurar/"+key,"POST",{timestamp});
      success(key+" · "+res.resultado+". El historial puede tardar unos segundos.");
      await check();
    }
  };
  if (events.length) box.append(button("Restaurar última íntegra",()=>restore()));
  for (const event of events) {
    const details=element("details","");
    const restored=event.origen==="restauracion";
    const removed=event.evento==="REMOVE";
    const title=restored?"Restauración":removed?"Eliminación":event.evento==="INSERT"?"Creación":"Modificación";
    details.setAttribute("data-tone",restored?4:removed||!event.integra?5:1);
    const summary=element("summary",title+(removed?"":event.integra?" · Íntegra":" · Alterada"));
    summary.append(element("time",local(event.fecha)));
    details.append(summary);
    if (event.integra) details.append(button("Restaurar esta versión",()=>restore(event.timestamp)));
    details.append(element("pre",json(event)));
    box.append(details);
  }
}
$("bulk").onclick=action(async()=>{
  if (!$("since").value) throw Error("Selecciona una fecha y hora local.");
  const desde=new Date($("since").value).toISOString();
  if (!confirm("¿Revertir los cambios desde "+desde+"?")) return;
  $("result").textContent="";
  const result=await api("/restaurar-masivo","POST",{desde});
  $("result").textContent=json(result);
  if (result.fallidos.length) $("notice").textContent="Revisa los IDs que no se pudieron restaurar.";
  else success("Restaurados: "+result.restaurados.length+" · Sin cambios: "+result.sin_cambios.length);
  await check();
});
async function tab(audit) {
  $("heading").textContent=audit?"Auditoría y recuperación":"Centro de operaciones";
  $("context").textContent=audit?autoHealStatus():"Consultando solicitudes…";
  $("listing").hidden=audit;$("audit").hidden=!audit;
  $("listTab").setAttribute("aria-pressed",String(!audit));
  $("auditTab").setAttribute("aria-pressed",String(audit));
  await (audit?check():list());
}
$("lookup").onsubmit=action(historyForId);
$("check").onclick=action(check);
$("listTab").onclick=action(()=>tab(false));
$("auditTab").onclick=action(()=>tab(true));
