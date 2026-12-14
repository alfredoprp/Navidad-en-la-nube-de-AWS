// Este archivo solo se sirve con tests/recorrido.py. Usar exclusivamente datos de prueba.
(async () => {
  if (location.origin !== "http://127.0.0.1:8741" || CONFIG.api !== "/api") return;
  const results = document.createElement("section");
  results.id = "prueba";
  results.className = "card space wrap";
  results.setAttribute("role","status");
  document.body.prepend(results);
  const title = document.createElement("h2");
  title.textContent = "Prueba local en curso";
  results.append(title);
  const find = selector => document.querySelector(selector);
  const testId = "NAV-9001";
  const check = (ok,message) => {
    if (!ok) throw Error(message);
    const line = document.createElement("div");
    line.textContent = "✓ " + message;
    results.append(line);
  };
  async function run(target) {
    const node=find(target);
    if (!node || node.disabled) throw Error("Control no disponible " + target);
    if (node instanceof HTMLFormElement) node.requestSubmit();
    else node.click();
    for (let i=0; i<200 && node.busy; i++) await new Promise(resolve=>setTimeout(resolve,25));
    if (node.busy) throw Error("Tiempo agotado en " + target);
  }
  const input = key => find('#fields [name="'+key+'"]');
  const rowAction = name => '#rows button[aria-label="'+name+' '+testId+'"]';
  const history = () => [...document.querySelectorAll("#versions pre")].map(p=>JSON.parse(p.textContent));
  const integrity = () => JSON.parse(find("#diff").textContent);
  const confirmOriginal=window.confirm;
  try {
    find("#user").value="operador-local";
    find("#password").value="demo-local";
    await run("#login");
    check(!find("#workspace").hidden && find("#empty").hidden===false,"Acceso simulado y tabla vacía");
    await run("#add");
    const fields={id_solicitud:testId,nombre:"Prueba",apellido:"Navideña",edad:8,pais:"Ecuador",
      ciudad:"Quito",regalo:"Libro",cantidad:1,fecha_solicitud:"2026-12-14",estado_entrega:"Pendiente"};
    for(const [key,value] of Object.entries(fields)) input(key).value=value;
    input("cantidad").value=4;
    check(!find("#edit").checkValidity(),"Cantidad fuera de rango bloqueada");
    input("cantidad").value=1;
    await run("#edit");
    check(find("#rows").textContent.includes(testId),"Alta de NAV-9001");
    await run("#add");
    for(const [key,value] of Object.entries(fields)) input(key).value=value;
    await run("#edit");
    check(find("#editor").open && find("#formError").textContent.includes("Conflicto"),"Duplicado rechazado");
    await run("#cancel");
    await run(rowAction("Editar"));
    check(input("id_solicitud").readOnly,"ID protegido durante la edición");
    input("estado_entrega").value="Enviado";
    input("regalo").value="Rompecabezas";
    await run("#edit");
    find("#term").value="navideña";
    find("#state").value="Enviado";
    find("#country").value="Ecuador";
    await run("#filters");
    check(find("#rows").textContent.includes("Rompecabezas"),"Edición y filtros combinados");
    window.confirm=()=>true;
    await run(rowAction("Eliminar"));
    check(!find("#rows").children.length,"Eliminación desde la tabla");
    await run("#auditTab");
    check(integrity().ids_eliminados.includes(testId),"Eliminación detectada por auditoría");
    find("#lookupId").value=testId;
    await run("#lookup");
    const versions=history();
    check(versions.map(v=>v.evento).join()==="REMOVE,MODIFY,INSERT" &&
      versions[1].hash!==versions[2].hash,"Historial completo y actualización del hash");
    await run("#versions > button");
    check(integrity().sanos===1 && integrity().eliminados===0,"Restauración de la última versión íntegra");
    await run("#lookup");
    const latest=history()[0];
    check(latest.origen==="restauracion" && latest.hash===versions[1].hash,"Hash restaurado igual al de la edición");
    find("#versions details:last-child").open=true;
    await run("#versions details:last-child button");
    await run("#lookup");
    const first=history()[0];
    check(first.hash===versions[2].hash && first.nueva.regalo==="Libro" &&
      first.nueva.estado_entrega==="Pendiente","Recuperación de la primera versión por timestamp");
    await run("#versions > button");
    await run("#lookup");
    check(history().length===5,"Reintento sin escrituras duplicadas");
    title.textContent="Prueba local superada · Santa Cloud";
  } catch(error) {
    title.textContent="Prueba incompleta · "+error.message;
    console.error(error);
  } finally {
    window.confirm=confirmOriginal;
  }
})();
