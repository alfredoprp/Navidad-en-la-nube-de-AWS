# MEGATHLON 2026 · Ensayo del Reto Cloud en AWS

**Objetivo de la defensa.** Mostrar una solicitud válida, detectar una modificación y una eliminación hechas fuera de la aplicación, restaurar sin escribir de memoria los datos originales y comprobar las 1.000 filas. Después demostrar la alerta y la recuperación automática.

Esta guía sigue los requisitos compartidos por el equipo y las evidencias del 14 de diciembre. Los IDs y el número de operaciones reproducen nuestro ensayo. Si el jurado elige otros, usa los que detecte el panel.

## Elige el recorrido

| Situación | Qué hacer |
|---|---|
| Solo tienes GitHub o quieres practicar sin afectar al equipo | Sigue la [demostración local](README-demostracion.md). Ejecuta los modos `individual`, `masivo` y `autoheal`. |
| Tienes usuario de Santa Cloud y vas a explicar el ensayo anterior | Sigue las consultas de los pasos 1, 2 y 5. Muestra los archivos del paso 9. Evita las acciones de escritura y restauración. |
| El jurado modifica los datos en el entorno acordado | Haz los pasos 1 a 3, deja que intervenga el jurado y salta al 5. **No ejecutes el sabotaje de ejemplo.** |
| El equipo dirige un ensayo completo en una cuenta de pruebas autorizada | Sigue los pasos 1 a 9. Los pasos 4 y 8 cambian y eliminan registros reales. |

### Reparto sugerido

Una persona presenta la web y guarda capturas. Otra controla el reloj, opera la consola AWS y guarda los informes. Solo una persona debe ejecutar cada operación. Ambas usan cuentas propias. Un usuario de Cognito permite entrar al panel, pero no concede permisos sobre la consola AWS.

## 1. Abrir el entorno correcto

1. Desde GitHub abre [el diagrama de arquitectura](../README.md#arquitectura). Sigue la petición desde el navegador hasta CloudFront, S3, Cognito, API Gateway, Lambda y DynamoDB. Señala el segundo recorrido desde Streams hasta el historial en S3 y la tabla Auditoria.
2. Abre la consola de AWS en **Ohio (us-east-2)** para el despliegue del equipo. En **CloudFormation → Pilas → navidad-2026 → Salidas**, localiza `CloudFrontUrl`, `ApiUrl`, `RequestsTable`, `AuditTable` y `HistoryBucket`. Si usas otra cuenta o región, toma todos los valores de esa misma pila.
3. En **Parámetros**, verifica `Threshold = 5` y `AutoHeal = false` para observar primero el daño. Si el responsable necesita preparar otra instalación, sigue [despliegue, publicación e invitación](../README.md#despliegue). Los nombres de las tablas son fijos. Cambiar solo el nombre de la pila en la misma cuenta y región no aísla las tablas.
4. Abre la dirección de `CloudFrontUrl`. El [sitio del equipo](https://d3o0y8bfj082kg.cloudfront.net/) corresponde al despliegue compartido. Usa el enlace del entorno de prueba si es otro. Pulsa **Ingresar** con tu cuenta. Cambia la contraseña temporal si Cognito lo solicita.
5. En **DynamoDB → Tablas → Solicitudes**, comprueba la clave de partición `id_solicitud`, PITR activo y el Stream con imágenes anterior y nueva. Confirma que dispones de una copia recuperable antes del ensayo. Para la prueba original se comprobó la copia `Navidad-Antes-Del-Grinch`.

**Punto de control.** Si no sabes qué tabla utiliza la web, si el Stream está inactivo o si el entorno no está autorizado para cambios, utiliza la prueba local.

## 2. Demostrar la gestión de solicitudes

1. En **Solicitudes**, pulsa **Limpiar**. Comprueba 1.000 resultados y 50 páginas de 20. Con el CSV original hay 250 pendientes, 300 en preparación, 250 listas para envío, 150 enviadas y 50 entregadas.
2. Busca `NAV-0001`. Comprueba que su regalo es **Bicicleta**. Busca `NAV-0002` y comprueba que existe. Evita proyectar nombres y edades.
3. Filtra por el país y el estado de una fila visible. Busca su apellido, pulsa **Buscar** y revisa el resultado. Las tarjetas muestran totales globales. Pulsa **Limpiar → Siguiente → Anterior**.
4. Para mostrar creación, edición y eliminación, usa el [ejercicio de NAV-9002](README-demostracion.md#3-practicar-el-crud-en-el-navegador) en el navegador local. Si se exige CRUD en AWS, repítelo en un entorno desechable separado del ensayo de integridad. La eliminación de una solicitud temporal deja rastro en el informe.
5. Vuelve a la web del ensayo. En **Auditoría y recuperación → Verificar**, espera 1.000 sanos y cero en las otras tres categorías. Pulsa **Descargar informe** y conserva el JSON como `01-panel-antes.json`.

## 3. Fijar la referencia independiente

Desde PowerShell en la raíz del repositorio utiliza Python 3.12, AWS CLI y una sesión autorizada. La [guía de instalación](README-companera.md) explica cómo crear `.venv`. Mantén esta terminal abierta hasta terminar. Ajusta la región y la pila si el entorno es otro.

```powershell
$python = ".\.venv\Scripts\python.exe"
$region = "us-east-2"
$stack = "navidad-2026"
& $python -m pip install "boto3[crt]"
aws sts get-caller-identity --region $region
$tabla = aws cloudformation describe-stacks --stack-name $stack --region $region --query "Stacks[0].Outputs[?OutputKey=='RequestsTable'].OutputValue | [0]" --output text
if ($LASTEXITCODE -ne 0 -or $tabla -ne "Solicitudes") { throw "Revisar el stack y la tabla" }
aws dynamodb describe-table --table-name $tabla --region $region --query "Table.TableArn"
$huella = (Get-FileHash .\data\dataset_navidad_2026.csv -Algorithm SHA256).Hash
if ($huella -ne "C933C813992E9CC4650756A34D67A44E8C46532D553FF44B80FF8CD0EB3F09A8") { throw "Revisar el CSV" }
$carpeta = Join-Path $HOME ("ensayo-navidad-" + (Get-Date -Format yyyyMMdd-HHmmss))
New-Item -ItemType Directory -Path $carpeta | Out-Null
$carpeta
```

Compara la cuenta, región y ARN con la consola. En una instalación nueva y vacía realiza la [carga inicial](../README.md#1-crear-la-referencia) una sola vez y espera a que termine el Stream. Si la tabla ya contiene datos, conserva su estado y revisa la comparación.

Define esta función una vez. Guarda el informe completo fuera del repositorio y muestra únicamente los conteos. El código 1 es válido durante el sabotaje cuando hay diferencias y el informe contiene los cuatro conteos.

```powershell
function Guardar-ComparacionNavidad {
    param([string]$Etapa)
    $salida = & $python scripts/verify_integrity.py --region $region --tabla $tabla
    $codigo = $LASTEXITCODE
    if (-not $salida -or $codigo -notin 0,1) { throw "Error al consultar DynamoDB" }
    $informe = ($salida -join "`n") | ConvertFrom-Json -ErrorAction Stop
    $suma = $informe.iguales + $informe.modificados + $informe.eliminados
    if ($suma -ne 1000 -or $null -eq $informe.sobrantes) { throw "Informe incompleto" }
    $salida | Set-Content -Encoding UTF8 -Path (Join-Path $carpeta "$Etapa.json")
    $informe | Select-Object iguales,modificados,eliminados,sobrantes
    Write-Host "Codigo de salida $codigo"
}
Guardar-ComparacionNavidad "01-antes"
```

Continúa solo con **1.000 iguales, cero modificados, eliminados y sobrantes, código 0**. Detén otras escrituras. Espera 60 segundos sin actividad previa si también vas a medir la alerta. Justo antes de que empiece el sabotaje, ejecuta lo siguiente.

```powershell
$desde = [DateTimeOffset]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ss'Z'")
$desde | Set-Content -Path (Join-Path $carpeta "02-desde-utc.txt")
$desde
```

Conserva este instante. Si el jurado comienza ahora, salta al paso 5 cuando termine.

## 4. Repetir las diez operaciones del Grinch

**Solo para la simulación dirigida por el equipo.** En la consola del entorno autorizado abre **DynamoDB → Editor de PartiQL**. Comprueba que sigues en la misma región. Ejecuta primero estas dos consultas, una por una.

```sql
SELECT "id_solicitud", "regalo", "hash" FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0001'
SELECT "id_solicitud", "regalo", "hash" FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0002'
```

Guarda los resultados. Copia **una línea a la vez** al editor, pulsa **Ejecutar** y anota el ID y el resultado. Cada [UPDATE](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/ql-reference.update.html) modifica solo el regalo. Cada [DELETE](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/ql-reference.delete.html) borra una solicitud por clave. Deja intactos el hash, Auditoria y S3. Para observar el aviso, completa al menos seis operaciones dentro de 60 segundos.

```sql
UPDATE "Solicitudes" SET "regalo" = 'Carbon del Grinch' WHERE "id_solicitud" = 'NAV-0001'
DELETE FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0002'
UPDATE "Solicitudes" SET "regalo" = 'Carbon del Grinch' WHERE "id_solicitud" = 'NAV-0003'
DELETE FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0004'
UPDATE "Solicitudes" SET "regalo" = 'Carbon del Grinch' WHERE "id_solicitud" = 'NAV-0005'
DELETE FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0006'
UPDATE "Solicitudes" SET "regalo" = 'Carbon del Grinch' WHERE "id_solicitud" = 'NAV-0007'
DELETE FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0008'
UPDATE "Solicitudes" SET "regalo" = 'Carbon del Grinch' WHERE "id_solicitud" = 'NAV-0009'
DELETE FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0010'
```

Repite las dos consultas iniciales. En NAV-0001 cambió el regalo y quedó el mismo hash. NAV-0002 aparece sin resultados. Si una operación falla, registra los IDs que sí cambiaron y recupera esos registros. Evita repetir el lote a ciegas.

## 5. Diagnosticar y guardar el daño

1. En la web abre **Auditoría y recuperación → Verificar**. Si faltan eventos, espera unos segundos y repite. Descarga el informe y captura los contadores antes de pulsar Restaurar.
2. En la misma terminal ejecuta la comparación.

```powershell
Guardar-ComparacionNavidad "03-durante"
$ataque = Get-Content -Raw (Join-Path $carpeta "03-durante.json") | ConvertFrom-Json
$ataque.diferencias.PSObject.Properties.Name
$ataque.ids_eliminados
```

3. Para el lote de ejemplo espera **990 iguales, 5 modificados, 5 eliminados, 0 sobrantes y código 1**. Quedan 995 filas en la tabla. Cinco de ellas están alteradas. Si intervino el jurado, usa las listas obtenidas y guarda sus cifras reales.
4. En **Consultar**, introduce un ID modificado. Abre **Modificación** y compara las imágenes anterior y nueva. Con NAV-0001 el valor esperado es Bicicleta y el encontrado es Carbon del Grinch. Busca después un ID eliminado. Aunque falte en Solicitudes, **Eliminación** conserva la imagen anterior.
5. En **DynamoDB → Explorar elementos → Auditoria**, consulta por clave de partición `entidad_id = Solicitudes#NAV-0002`. Ordena por `timestamp`. En **S3 → bucket HistoryBucket → history/Solicitudes/NAV-0002/** localiza el objeto terminado en `-REMOVE.json`. Usa el ID real si es distinto. Esta ruta explica cómo se conservó la referencia.
6. Si hubo más de cinco cambios en 60 segundos, revisa **Incidentes** en el panel y **CloudWatch → Métricas → Navidad2026 → Cambios60s** con estadística Máximo y período de un minuto. Busca la transición de la alarma y el correo de SNS con asunto `Polo Norte: actividad inusual`. Una misma ráfaga puede producir varios avisos. Si el daño fue más lento, puede existir sin activar el umbral.

## 6. Recuperar sin reconstruir datos manualmente

Elige una estrategia. Para reproducir los diez restaurados de la evidencia original usa la opción B directamente.

### A. Uno por uno

1. Consulta el ID alterado. Pulsa **Restaurar última íntegra** y confirma. Repite con el eliminado. Si el jurado hizo una edición válida desde la web, su hash puede ser coherente. En ese caso abre el último evento íntegro anterior al cambio y usa **Restaurar esta versión**.
2. Vuelve a consultar el historial. El evento de recuperación debe indicar `origen = restauracion`. Una reinserción aparece como INSERT y una corrección de fila existente como MODIFY.
3. Repite con cada ID afectado. Si usas el lote para terminar, los ya recuperados pueden aparecer en `sin_cambios`.

### B. Todo el intervalo

1. Calcula la hora local en el mismo equipo que usa el navegador.

```powershell
$desde = Get-Content (Join-Path $carpeta "02-desde-utc.txt")
([DateTimeOffset]::Parse($desde)).LocalDateTime.ToString("yyyy-MM-dd HH:mm:ss")
```

2. En **Desde (hora local)** escribe fecha, hora, minutos y segundos. Pulsa **Restaurar todo desde…**. El diálogo muestra UTC. Comprueba que corresponde a `$desde` antes de confirmar. El ensayo histórico usó las 14:20:32 de Ecuador del 14 de diciembre, equivalentes a las 19:20:32 UTC. Para un ensayo nuevo utiliza su propio instante.
3. La función busca la imagen íntegra previa al primer cambio de cada ID en el intervalo. El segundo inicial está incluido. Si hubo ediciones legítimas en esa ventana, recupera por versión para evitar revertirlas.
4. Guarda las listas `restaurados`, `sin_cambios` y `fallidos`. Para el ejemplo completo espera **10, 0 y 0**. Si hay fallidos, consulta sus versiones y conserva el error. Nunca uses la carga inicial para corregir el daño.
5. Cuando el historial se haya actualizado, repite con el mismo instante. Espera **0, 10 y 0**. Este resultado demuestra que el reintento conservó las filas ya recuperadas.

## 7. Probar que cada solicitud coincide con el original

Pulsa **Verificar → Descargar informe**. Busca el ID eliminado y comprueba que está de vuelta. Ejecuta lo siguiente en PowerShell.

```powershell
Guardar-ComparacionNavidad "04-despues"
$final = Get-Content -Raw (Join-Path $carpeta "04-despues.json") | ConvertFrom-Json
if ($final.iguales -ne 1000 -or $final.sobrantes -ne 0 -or
    $final.modificados -ne 0 -or $final.eliminados -ne 0) {
    throw "Aun hay diferencias con el CSV"
}
if ((Get-FileHash .\data\dataset_navidad_2026.csv).Hash -ne $huella) {
    throw "Cambio el archivo de referencia"
}
Write-Host "Verificacion completa. Informes guardados en $carpeta"
```

| Momento del ensayo original | Iguales | Modificados | Eliminados | Sobrantes |
|---|---:|---:|---:|---:|
| [Antes](../evidencias/01-antes.json) | 1.000 | 0 | 0 | 0 |
| [Durante](../evidencias/04-durante.json) | 990 | 5 | 5 | 0 |
| [Después](../evidencias/07-despues.json) | 1.000 | 0 | 0 | 0 |

El panel compara cada fila con el historial íntegro. El [verificador](../scripts/verify_integrity.py) contrasta los diez campos y el hash con el CSV, ignorando el metadato `origen`. Así se detectan incluso cambios válidos para la aplicación que difieran del archivo. En el ensayo anterior se aplicó la misma función de comparación a todas las páginas leídas desde la consola. Esta guía automatiza esa lectura por CLI.

## 8. Demostrar la ventaja adicional con AutoHeal

Para una defensa sin cambios de infraestructura, muestra directamente las evidencias enlazadas al final de este paso. Para repetirlo en un entorno de ensayo, el responsable de la pila debe hacer lo siguiente.

1. Comprueba que concluyó el paso 7. Guarda los valores iniciales de la pila. En la [actualización guiada con SAM](../README.md#despliegue) establece `AutoHeal = true` y conserva los demás parámetros. Revisa el conjunto de cambios y cancela si aparece un reemplazo inesperado de tablas o buckets. Espera a que termine la actualización.
2. Comprueba en CloudFormation que AutoHeal está activo y que figura la función **Heal**. La indicación del sitio corresponde a la última generación de `config.js`. La configuración actual se consulta en la pila.
3. Espera un minuto sin actividad. Guarda un nuevo instante de inicio por si necesitas recuperar manualmente.

```powershell
[DateTimeOffset]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ss'Z'") |
    Set-Content (Join-Path $carpeta "05-autoheal-utc.txt")
```

4. En el editor de PartiQL del entorno de prueba ejecuta una línea a la vez, las seis dentro de 60 segundos. **No pulses Restaurar** durante esta fase.

```sql
UPDATE "Solicitudes" SET "regalo" = 'Carbon del Grinch' WHERE "id_solicitud" = 'NAV-0011'
DELETE FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0012'
UPDATE "Solicitudes" SET "regalo" = 'Carbon del Grinch' WHERE "id_solicitud" = 'NAV-0013'
DELETE FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0014'
UPDATE "Solicitudes" SET "regalo" = 'Carbon del Grinch' WHERE "id_solicitud" = 'NAV-0015'
DELETE FROM "Solicitudes" WHERE "id_solicitud" = 'NAV-0016'
```

5. Busca el incidente de seis cambios en el panel. En **Lambda → función Heal → Monitorización → Registros de CloudWatch** busca `AutoHeal`. El ensayo de referencia registró seis restaurados y cero fallidos. La respuesta puede ser tan rápida que no llegues a ver los seis daños en el panel.
6. Consulta el historial de NAV-0011 y NAV-0012 y descarga el informe actualizado. Ejecuta `Guardar-ComparacionNavidad "06-autoheal"`. Comprueba 1.000 iguales y cero diferencias.
7. Devuelve AutoHeal a su configuración inicial, que era `false` en el ensayo. Verifica la pila incluso si la prueba falla. Si todavía hay daños, diagnostica el incidente y recupera los IDs afectados con la opción A del paso 6 antes de repetir la verificación.

Contrasta el resultado con las [seis operaciones](../evidencias/12-autoheal-prueba.json), el [registro de Heal](../evidencias/14-cloudwatch-autoheal.json), el [historial](../evidencias/14-historial-autoheal.json), el [cotejo final](../evidencias/15-integridad-autoheal.json) y la [desactivación](../evidencias/16-desactivado.json). La recepción del correo manual de prueba se comprobó aparte. No demuestra por sí sola que AutoHeal restaurara registros.

## 9. Lista de entrega para el jurado

- [ ] **Aplicación.** Mostrar búsqueda, filtros y paginación. Identificar como local la [prueba de CRUD](../evidencias/17-recorrido-local.jpg) si se usó ese recorrido.
- [ ] **Arquitectura.** Mostrar el [diagrama](../README.md#arquitectura), la pila, PITR y el Stream. Explicar que el Stream observa escrituras que evitan la API.
- [ ] **Sabotaje.** Conservar el instante UTC, las [operaciones](../evidencias/02-operaciones.json), el [panel dañado](../evidencias/03-panel-ataque.jpg) y una prueba por tipo de daño.
- [ ] **Recuperación.** Mostrar el [lote](../evidencias/05-restauracion.json), el [reintento](../evidencias/06-reintento.json) y los tres informes de comparación. Explicar de dónde salió cada valor recuperado.
- [ ] **Función adicional.** Mostrar [CloudWatch](../evidencias/08-cloudwatch.jpg), [SNS](../evidencias/09-sns.json) y la ejecución de Heal. Ocultar correos, datos de menores, tokens y credenciales en las capturas.
- [ ] **Cierre.** Conservar los informes de cada ensayo por separado. Confirmar cero diferencias y la configuración final. Tener disponibles el [PDF](Santa-Cloud.pdf) y el [guion](guion.md).

### Si algo no coincide

| Síntoma | Qué comprobar |
|---|---|
| No aparecen cambios en el panel | Comprueba cuenta, región, salida CloudFrontUrl y tabla. Revisa el origen de eventos de Archive y sus registros antes de repetir escrituras. |
| El panel indica sanos pero el CSV difiere | Busca ediciones legítimas o hashes recalculados. Identifica una versión fiable anterior y no sobrescribas trabajo ajeno. |
| El historial no tiene una imagen válida | Conserva las evidencias. Evalúa [PITR](../README.md#recuperación-completa-con-pitr) para recuperar en otra tabla y verificarla antes de decidir un cambio. |
| No llega el correo | Revisa el umbral, la ventana de 60 segundos, el incidente, el tópico SNS, la suscripción confirmada y la carpeta de spam. |
| Se cortó una restauración masiva | Espera el procesamiento y verifica el estado. Repite con el mismo instante si sigue siendo el intervalo correcto. Revisa cada fallo. |
