# Navidad en la nube de AWS · MEGATHLON 2026

**¿Es tu primera vez en el proyecto?** Sigue la [guía para revisar y probar Santa Cloud desde otra computadora](docs/README-companera.md). Incluye el acceso a GitHub y una prueba local sin cuenta de AWS.

**[Ensayo en AWS ante el jurado](docs/README-ensayo-AWS.md)** · Sigue las consultas de DynamoDB, verifica ambos sabotajes y guarda los informes antes y después de recuperar.

**[Reproducir el reto paso a paso](docs/README-demostracion.md)** · Prueba el CRUD en el navegador y repite el sabotaje, la restauración y AutoHeal con 1.000 solicitudes en memoria.

El equipo del Polo Norte administra cada solicitud de regalo como una fila. La aplicación permite buscar por ID, nombre o apellido, filtrar por país y estado, editar, eliminar y recuperar solicitudes. El historial proviene de DynamoDB Streams, por lo que también observa cambios hechos desde la consola o la CLI.

**Demostración recomendada.** Cargar el CSV, esperar 1.000 solicitudes sanas, sabotear diez registros, inspeccionar la alerta, restaurar el intervalo y acreditar el resultado con el CSV independiente. Mantener AutoHeal apagado durante la primera demostración para observar el daño.

Consulta la [auditoría del reto](docs/AUDITORIA.md) para revisar las pruebas, los límites de la recuperación y las correcciones verificadas localmente.

El [plan de mejoras](docs/README-mejoras.md) clasifica las propuestas por viabilidad, riesgo y esfuerzo, y explica cómo se publicarían en AWS.

## Defensa ante el jurado

[Presentación en PDF](docs/Santa-Cloud.pdf) · [Diapositivas en HTML](docs/defensa.html) · [Guion de cuatro minutos](docs/guion.md)

[Abrir Santa Cloud](https://d3o0y8bfj082kg.cloudfront.net/) requiere una cuenta de operador para acceder al panel. El stack del reto está en Ohio (`us-east-2`). CloudFront sirve los cinco archivos de la interfaz nueva. La prueba completa de esa interfaz se hizo con servicios simulados.

## Santa Cloud · Centro de operaciones

![Acceso de operadores de Santa Cloud](docs/vistas/acceso.jpg)

Las vistas previas del [panel de solicitudes](docs/vistas/panel.jpg), la [auditoría](docs/vistas/auditoria.jpg) y el [diseño móvil](docs/vistas/movil.jpg) se tomaron en Chrome con respuestas locales simuladas. Las evidencias del ensayo en AWS corresponden a la versión anterior del frontend.

- Pulsa un estado para filtrar la lista. Vuelve a pulsarlo para quitar ese filtro. Los porcentajes se calculan sobre todas las solicitudes.
- En Auditoría y recuperación, usa Verificar para actualizar los conteos. Descargar informe genera un JSON con la hora de consulta, la región, la integridad y los incidentes recientes. Puede contener datos personales si hay diferencias. Revísalo antes de compartirlo.
- La cabecera muestra el valor de AutoHeal y la fecha en que se consultó CloudFormation al generar la configuración. Después de cambiar el parámetro, vuelve a generar y sincronizar el sitio. Si falta el valor se indica que está sin consultar.

## Arquitectura

```mermaid
flowchart TD
  U[Operador] --> CF[CloudFront] -->|OAC| Web[S3 privado · frontend]
  U -->|Ingreso| C[Cognito]
  U -->|JWT| API[API Gateway HTTP API]
  API --> CRUD[Lambda Crud]
  API --> R[Lambda Reports]
  API --> F[Lambda Recovery]
  CSV[CSV oficial] --> Seed[seed_data.py] --> D[(Solicitudes · PITR)]
  G[Consola o simulate_grinch.py] --> D
  CRUD --> D
  D -->|NEW_AND_OLD_IMAGES| S[Streams] --> A[Lambda Archive]
  A --> H[S3 privado · historial versionado]
  A --> B[(Auditoria)]
  A --> M[CloudWatch · métrica y alarma]
  A --> SNS[SNS] --> Email[Correo opcional]
  SNS -. AutoHeal .-> L[Lambda Heal]
  B --> R
  D --> R
  B --> F
  B --> L
  F --> D
  L --> D
  D --> V[verify_integrity.py]
  CSV --> V
```

| Servicio | Función |
|---|---|
| AWS SAM y CloudFormation | Definen el stack en [infra/template.yaml](infra/template.yaml), sus parámetros y salidas. |
| S3 y CloudFront | Distribuyen HTML, CSS y JavaScript sin compilación. El origen privado acepta lecturas de la distribución mediante OAC. Otro bucket conserva eventos con SSE-S3 y versionado. |
| Cognito y API Gateway | Solo el administrador invita operadores. El navegador mantiene el JWT en memoria. HTTP API verifica emisor y audiencia, con CORS para la distribución. |
| Lambda y IAM | Python 3.12. Un rol por función. Crud opera solicitudes, Archive procesa el Stream, Reports lee, Recovery y Heal restauran, ClearBuckets vacía S3 al eliminar el stack. |
| DynamoDB y Streams | Dos tablas PAY_PER_REQUEST. Solicitudes tiene PITR. Auditoria conserva versiones, actividad e incidentes. Solo Solicitudes alimenta el Stream. |
| SNS | Publica incidentes con IDs y conteos. Correo y recuperación automática son suscripciones opcionales. |
| CloudWatch | Registros por siete días, métrica Cambios60s y alarma por umbral. |

La región predeterminada de los scripts es `us-east-1`. El stack del reto se desplegó en `us-east-2` (Ohio). Pasar siempre la región del stack a los scripts. Los nombres fijos `Solicitudes` y `Auditoria` requieren una región donde estén disponibles. No se provisionan servidores, NAT Gateway ni capacidad fija. **El coste cero no se puede garantizar.** PITR, las restauraciones, las solicitudes, el almacenamiento y la telemetría pueden consumir créditos o generar cargos. Revisar la [tarifa de DynamoDB](https://aws.amazon.com/dynamodb/pricing/on-demand/) y la cobertura de la cuenta antes de desplegar.

## Preparación y pruebas locales

Desde la raíz en PowerShell, usar Python 3.12, Node.js para las pruebas de interfaz, AWS CLI v2 y SAM CLI. Para desplegar se necesita una sesión AWS autorizada ya configurada en el equipo. No guardar secretos en Git ni en el navegador.

```powershell
Set-Location "$HOME\Navidad-en-la-nube-de-AWS"
$env:Path = "C:\Program Files\Amazon\AWSSAMCLI\bin;C:\Program Files\Amazon\AWSCLIV2;$env:Path"
$region = "us-east-2"  # Región del stack del reto en Ohio
$stack = "navidad-2026"
$env:AWS_DEFAULT_REGION = $region
python -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install "boto3[crt]"
& $python -m unittest discover -s tests -v
node --check frontend/app.js
node tests/frontend.cjs
sam validate --lint -t infra/template.yaml --region $region
sam build -t infra/template.yaml
```

Las pruebas en [tests](tests/) simulan los clientes AWS y el DOM. El runtime de Lambda proporciona boto3. Las funciones empaquetan el directorio backend para compartir el modelo y la lógica de recuperación.

### Recorrido local en Chrome

Con el entorno Python preparado, ejecutar desde la raíz del repositorio.

```powershell
.\.venv\Scripts\python.exe tests/recorrido.py
```

Abrir [la prueba local](http://127.0.0.1:8741/) en una sola pestaña. El recorrido se ejecuta automáticamente y muestra [trece comprobaciones](evidencias/17-recorrido-local.jpg). Comprueba el alta, el rechazo de duplicados (HTTP 409 esperado), la edición, el filtrado, la eliminación y la recuperación de NAV-9001. Compara los hashes de las dos versiones y comprueba que el reintento no genere eventos adicionales.

La prueba usa los formularios del frontend y los handlers Python del proyecto. Simula la autenticación, los eventos del Stream y los servicios AWS en memoria. Cada recarga reinicia la prueba. Cerrar el servidor con Ctrl+C. Los archivos de prueba se mantienen fuera del directorio publicado en S3.

## Despliegue

Conservar la sesión de PowerShell anterior. Si falta la CLI, instalarla desde la [guía de AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html). Ejecutar solo en la cuenta del reto.

```powershell
aws --version
sam deploy --guided --stack-name $stack --region $region --capabilities CAPABILITY_IAM
```

Revisar el conjunto de cambios, permitir la creación de roles IAM y guardar la configuración local en `samconfig.toml`. El archivo [samconfig.toml.example](samconfig.toml.example) sirve de referencia. Los despliegues posteriores pueden usar `sam build -t infra/template.yaml` y `sam deploy --region $region` con la configuración guardada.

| Parámetro | Inicial | Efecto |
|---|---|---|
| Threshold | 5 | Alerta a partir del sexto MODIFY o REMOVE en 60 segundos. |
| AlertEmail | vacío | Indicar el correo que recibirá alertas y confirmar la suscripción desde el mensaje de SNS. |
| AutoHeal | false | Si se activa, suscribe Heal al tópico. Puede revertir también cambios legítimos. |
| ProtectTables | false | Protege las dos tablas contra eliminación. Desactivar antes del desmontaje. |
| RetainData | false | Conserva tablas y bucket histórico al borrar o reemplazar recursos. Puede dejar costes y nombres ocupados. |
| ObjectLock | false | Activa retención GOVERNANCE de siete días en versiones nuevas. Usar únicamente si se acepta ese plazo. |

### Publicar la interfaz e invitar a un operador

El script lee los Outputs de CloudFormation y genera `frontend/config.js` con la URL de la API, la región, el ID público del cliente Cognito y el estado de AutoHeal al consultar el stack. El resultado es específico del despliegue. Evitar incorporarlo al siguiente commit. Las demás salidas identifican la distribución, tablas, buckets y grupo de usuarios.

```powershell
$out = & $python scripts/configure_frontend.py --stack $stack --region $region | ConvertFrom-Json
if (-not $out.SiteBucket) { throw "No se obtuvieron los outputs" }
aws s3 sync frontend/ "s3://$($out.SiteBucket)/" --region $region --cache-control "max-age=60"
$email = Read-Host "Correo del operador del reto"
aws cognito-idp admin-create-user --region $region --user-pool-id $out.PoolId --username operador --user-attributes "Name=email,Value=$email" --desired-delivery-mediums EMAIL
Start-Process $out.CloudFrontUrl
```

Crear el usuario una sola vez. Ingresar con `operador` y la clave temporal que envía Cognito, después elegir una nueva. Al recargar se requiere otro inicio de sesión. Para actualizar el sitio basta repetir la generación y sincronización. La caché puede tardar un minuto. La interfaz es pública, los datos requieren autenticación. Todos los operadores tienen el mismo acceso funcional. No publicar el CSV en el bucket web.

## Guion de recuperación

### 1. Crear la referencia

```powershell
Get-FileHash data/dataset_navidad_2026.csv -Algorithm SHA256
& $python scripts/seed_data.py --region $region
& $python scripts/verify_integrity.py --region $region
$LASTEXITCODE
```

SHA-256 del archivo oficial de 80.894 bytes, preservado sin conversiones de finales de línea mediante `.gitattributes`.

```text
C933C813992E9CC4650756A34D67A44E8C46532D553FF44B80FF8CD0EB3F09A8
```

La carga valida las 1.000 filas y usa `batch_writer` para los IDs ausentes. Repetirla conserva las ediciones existentes y volvería a insertar los eliminados. **No repetir la carga durante la recuperación**. No editar mientras se carga. Esperar a que Auditoría y recuperación → Verificar muestre 1.000 sanos y cero sin referencia. La captura del Stream es asíncrona.

### 2. Sabotear sin pasar por la API

Solo en la tabla de demostración, sin otros operadores escribiendo. Guardar el valor UTC de `desde` y los IDs impresos.

```powershell
& $python scripts/simulate_grinch.py --modo ambos --cantidad 10 --semilla 2026 --region $region
& $python scripts/verify_integrity.py --region $region
$LASTEXITCODE
```

Los modos son `modificar`, `eliminar` y `ambos`. La cantidad es el total de IDs distintos. El modo combinado alterna UpdateItem sobre regalo, sin actualizar hash, y DeleteItem. En una tabla recién cargada se esperan 990 iguales, cinco modificados, cinco eliminados y código 1. Esperar los eventos antes de restaurar. Examinar las diferencias, el historial de un ID eliminado, el incidente, el correo y la métrica.

### 3. Recuperar sin reconstrucción manual

- **Individual.** Consultar el ID afectado en Auditoría y recuperación, incluso si ya no aparece en la tabla. Elegir Restaurar última íntegra o desplegar un evento íntegro y elegir Restaurar esta versión.
- **Masiva.** Introducir la hora local equivalente a `desde` y pulsar Restaurar todo desde… Una forma de calcularla en PowerShell es `([DateTimeOffset](Read-Host "desde UTC")).LocalDateTime.ToString("yyyy-MM-dd HH:mm:ss")`. Confirmar el instante UTC de la ventana. La operación busca el primer MODIFY o REMOVE ordinario de cada ID desde ese segundo y recupera la última imagen íntegra anterior. Revisar las listas restaurados, sin_cambios y fallidos. Si la API agota el tiempo, esperar y repetir el mismo intervalo.
- **Verificación.** Refrescar el panel y ejecutar de nuevo la comprobación independiente.

```powershell
& $python scripts/verify_integrity.py --region $region
$LASTEXITCODE
```

Resultado esperado, obtenido también en el [cotejo del ensayo en AWS](evidencias/07-despues.json).

```json
{"iguales":1000,"modificados":0,"eliminados":0,"sobrantes":0,"diferencias":{},"ids_eliminados":[],"ids_sobrantes":[]}
```

La salida esperada es 0. El script coteja los diez campos y el hash calculado a partir del CSV, ignorando el metadato origen. Cualquier diferencia produce código 1. Una edición legítima también puede diferir del CSV aunque pase la verificación histórica. Hacer la demostración CRUD después de recoger la evidencia o revertir esas ediciones. Los scripts aceptan `--help`, `--tabla` y `--region`.

### Protecciones de la revisión posterior a la auditoría

- Una edición de una fila con hash desactualizado devuelve HTTP 409. Consulta el historial y recupera primero la versión correcta. Si otro proceso cambia un campo leído antes de guardar, la escritura condicional también puede devolver 409.
- Archive reevalúa los cierres de ventana afectados por actividad tardía. Los mensajes de incidente incluyen `versiones`, con la marca exacta del Stream por ID.
- AutoHeal actúa solo sobre eliminaciones y modificaciones sin integridad que siguen en la versión avisada. Las ediciones íntegras se conservan. Si el aviso carece de versiones completas, se registra una advertencia para revisión manual. Una eliminación legítima también puede activar la recuperación.
- Si el historial de un lote manual incluye una restauración y luego otra edición, el ID puede quedar en `fallidos` con HTTP 207. Revisa ese ID y elige la versión adecuada en el historial. Si la tabla y el Stream aún difieren, espera a que se actualice el historial.
- Ejecuta `& $python tests/auditoria_reto.py` para comprobar los seis casos en memoria. Para actualizar AWS sigue el [despliegue](#despliegue) con AutoHeal desactivado mientras se actualizan las funciones. Comprueba los avisos nuevos antes de habilitarlo.

## Contrato HTTP

Enviar `Authorization: Bearer <JWT de Cognito>` y JSON en las escrituras. Las respuestas incluyen 201 al crear, 200 en consultas y operaciones correctas, 207 para recuperación masiva parcial, 400 para validación, 404 si falta el recurso, 409 para conflictos y 422 si no hay imagen íntegra restaurable.

| Ruta | Uso |
|---|---|
| GET /solicitudes | Parámetros pagina, limite (1–100), pais, estado y q. Los conteos globales son independientes del filtro. |
| POST /solicitudes | Los diez campos del CSV. No se admite hash proporcionado por el cliente. |
| GET, PUT, DELETE /solicitudes/{id} | Consultar, sustituir o borrar. PUT conserva el ID de la ruta. |
| GET /historial/{id} | Versiones en orden descendente con imágenes y clave S3. |
| POST /restaurar/{id} | `{}` usa la última íntegra. `{"timestamp":"..."}` admite la clave exacta del historial o un instante ISO con zona para buscar hasta ese segundo. También se acepta version. |
| POST /restaurar-masivo | Por ejemplo `{"desde":"2026-12-14T16:30:00Z"}`. Incluye el segundo inicial. |
| GET /integridad | Conteos, diferencias, eliminados e IDs sin referencia íntegra. |
| GET /incidentes | Últimos veinte cortes de actividad sobre el umbral. |

### Modelo, evidencia y límites

- La única clave de negocio es `id_solicitud`, de NAV-0001 a NAV-9999. El CSV ocupa NAV-0001 a NAV-1000. Edad de 1 a 17 y cantidad de 1 a 3 son enteros. Los demás campos se conservan como texto. La fecha sigue YYYY-MM-DD. Se admiten Pendiente, En preparacion, Listo para envio, Enviado y Entregado.
- [model.py](backend/model.py) calcula SHA-256 sobre JSON UTF-8 con claves ordenadas, separadores `,` y `:`, sin escapes ASCII obligatorios, excluyendo únicamente hash y origen. El verificador histórico recalcula el contenido actual y contrasta tanto ese resultado como el hash guardado con la última imagen válida del historial.
- Archive escribe `history/Solicitudes/{id}/{timestamp}-{evento}.json` con If-None-Match y almacena el evento en Auditoria bajo `Solicitudes#<id>` y un timestamp UTC con número de secuencia. Reintentar completa una escritura pendiente sin sobrescribir el objeto. El reloj aproximado del Stream tiene resolución de segundos. Para separar cambios del mismo segundo elegir la versión exacta.
- La recuperación usa la copia indexada en Auditoria y vuelve a comprobar su hash antes de escribir. S3 aporta una copia independiente para investigación. El versionado conserva revisiones y marcadores de borrado. Por defecto un administrador privilegiado aún podría quitar versiones. Object Lock añade retención de versiones, con excepciones para quien tenga permisos de omisión de GOVERNANCE. La función de limpieza carece de ese permiso.
- El campo `origen=restauracion` permite auditar recuperaciones sin contarlas como sabotaje. Si el estado ya coincide se omite la escritura. Una condición comprueba los campos leídos para evitar sobrescribir cambios concurrentes. Los INSERT nuevos se conservan en la restauración masiva. Las eliminaciones legítimas también aparecen en el informe de eliminados.
- SHA-256 detecta el escenario de hash desactualizado. Un atacante capaz de recalcularlo puede producir una imagen aparentemente válida. En ese caso usar una versión anterior conocida, el CSV o PITR. El Stream no ofrece atribución del usuario. Las lecturas paginadas de DynamoDB recorren las tablas, adecuadas para las mil filas del reto. Evitar escrituras simultáneas durante el cotejo. Una interrupción del procesamiento superior a la retención del Stream puede dejar huecos.

## Un paso por delante del Grinch

**Fase 1 · alerta.** Archive registra actividad con una clave por evento en Auditoria, consulta los últimos 60 segundos por tiempo del Stream y publica la métrica `Navidad2026/Cambios60s`. Si supera Threshold guarda un incidente y avisa directamente a SNS. CloudWatch evalúa el máximo de cada minuto con el mismo umbral. La carga inicial y las restauraciones quedan fuera. Una ráfaga puede producir varios cortes y correos conforme llegan lotes. SNS puede repetir entregas.

**Fase 2 · AutoHeal opcional.** Repetir el despliegue guiado con AutoHeal en true, manteniendo los demás parámetros. Repetir el sabotaje y comprobar la recuperación tras la entrega SNS. Heal limita la restauración a los IDs del incidente y al inicio de su ventana. Las bajas legítimas también cuentan, por lo que conviene apagarlo durante operaciones masivas autorizadas. El tratamiento de incidentes es asíncrono.

## Recuperación completa con PITR

Preferir la restauración por registro para daños identificables. Elegir PITR para daños generalizados, pérdida del historial operativo o dudas sobre su fiabilidad. Elegir un instante disponible después de la carga y anterior al sabotaje. La restauración crea **otra tabla**, puede tardar varios minutos y genera costes. Consultar la [guía de recuperación puntual de DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/pointintimerecovery_restores.html).

```powershell
aws dynamodb describe-continuous-backups --table-name Solicitudes --region $region
$instante = Read-Host "Instante UTC recuperable anterior al ataque (ISO 8601 con Z)"
$destino = "Solicitudes-recuperada-" + (Get-Date -Format yyyyMMddHHmmss)
aws dynamodb restore-table-to-point-in-time --source-table-name Solicitudes --target-table-name $destino --restore-date-time $instante --region $region
aws dynamodb wait table-exists --table-name $destino --region $region
& $python scripts/verify_integrity.py --tabla $destino --region $region
```

La aplicación sigue apuntando a Solicitudes. Antes de cambiar tráfico, validar la tabla nueva y planificar el cambio de referencias, IAM, PITR y Streams. Esta tabla externa queda fuera del stack. Eliminarla solo al terminar la investigación y tras confirmar su nombre.

## Desmontaje

Detener escrituras y guardar evidencias primero. Con los valores iniciales, la eliminación del stack destruye tablas, cuentas de operadores, logs y objetos del sitio e historial, incluyendo versiones. Desactivar ProtectTables previamente. Con Object Lock esperar a que terminen las retenciones o conservar los datos mediante RetainData. Los artefactos compartidos administrados por SAM y las tablas PITR externas pueden requerir revisión separada.

```powershell
sam delete --stack-name $stack --region $region
```

## Evidencias

### Prueba en AWS del 14 de diciembre de 2026

Stack `navidad-2026`, Ohio (`us-east-2`), base de código `4c70cae`. AutoHeal estaba desactivado. Antes del ensayo se confirmó que la copia `Navidad-Antes-Del-Grinch` estaba disponible. La recuperación usó el historial de la aplicación. El respaldo, PITR y el CSV quedaron como referencias independientes.

| Momento | Iguales | Modificados | Eliminados | Sobrantes |
|---|---:|---:|---:|---:|
| [Antes](evidencias/01-antes.json) | 1.000 | 0 | 0 | 0 |
| [Tras el sabotaje](evidencias/04-durante.json) | 990 | 5 | 5 | 0 |
| [Después de recuperar](evidencias/07-despues.json) | 1.000 | 0 | 0 | 0 |

1. **Sabotaje directo.** Entre las 14:20:36 y las 14:21:16 de Ecuador se ejecutaron [diez operaciones PartiQL](evidencias/02-operaciones.json) en DynamoDB, fuera de la API. Para NAV-0001 a NAV-0010 se cambió el regalo de los IDs impares a `Carbon del Grinch` sin actualizar el hash y se eliminaron los pares.
2. **Detección.** El [panel](evidencias/03-panel-ataque.jpg) registró cinco cortes de la misma ráfaga, desde el sexto cambio hasta el décimo. El [detalle](evidencias/03-panel-ataque.json) identifica los regalos alterados y los IDs ausentes.
3. **Recuperación.** Se pulsó Restaurar todo desde… con el instante `2026-12-14T19:20:32Z`. La [captura de recuperación](evidencias/05-restauracion.jpg) muestra el borrado y la reinserción de NAV-0002. El [resultado](evidencias/05-restauracion.json) contiene los diez IDs restaurados y cero fallidos. Al [repetir la operación](evidencias/06-reintento.json), los diez quedaron sin cambios.
4. **Cotejo.** En cada etapa se leyeron todas las páginas de `SELECT * FROM Solicitudes` en la consola de DynamoDB. Se convirtieron edad y cantidad a enteros y se aplicó la función `compare` de [verify_integrity.py](scripts/verify_integrity.py) a los campos y hashes frente al CSV oficial. Los informes proceden de esa comparación, sin ejecutar la CLI del verificador con credenciales locales.

### Detección y trazabilidad en AWS

- [CloudWatch](evidencias/08-cloudwatch.json) registró la transición de OK a ALARM a las 19:21:20 UTC. El máximo del primer minuto fue 6, superior al umbral de 5. La [captura del historial](evidencias/08-cloudwatch.jpg) muestra el cambio de estado.
- [Auditoria y SNS](evidencias/09-sns.json) registraron cinco publicaciones correspondientes a los conteos de 6 a 10 de la misma ráfaga. En ese ensayo la suscripción aún estaba pendiente. Después se confirmó y el equipo verificó la recepción de un mensaje manual de prueba de SNS.
- [S3](evidencias/10-historial-s3.json) conserva tres eventos para NAV-0002. El INSERT inicial, el REMOVE de las 19:20:41 UTC y el INSERT de las 19:22:08 UTC coinciden con el historial de recuperación.

### AutoHeal en AWS · 14 de diciembre de 2026

En Ohio se volvió a proporcionar a CloudFormation la plantilla original empaquetada por SAM. Al actualizar el stack con la plantilla existente ya procesada, la vista previa había mostrado cero cambios. Con la original se revisaron [cuatro altas](evidencias/11-activar.json) y se verificó la [activación](evidencias/11-activado.json) a las 14:32:33 de Ecuador.

1. Se ejecutaron [tres modificaciones y tres eliminaciones](evidencias/12-autoheal-prueba.json) directamente en DynamoDB sobre NAV-0011 a NAV-0016. El [panel](evidencias/13-panel-autoheal.json) registró el sexto cambio a las 19:33:13 UTC.
2. Sin pulsar Restaurar, el [historial de las seis solicitudes](evidencias/14-historial-autoheal.json) registró tres MODIFY y tres INSERT con origen restauracion entre las 19:33:14 y las 19:33:15 UTC. [CloudWatch Logs](evidencias/14-cloudwatch-autoheal.json) confirmó seis restaurados, cero sin cambios y cero fallidos. Los tiempos corresponden a esta prueba.
3. El [cotejo independiente con el CSV](evidencias/15-integridad-autoheal.json) confirmó 1.000 iguales y cero diferencias. Se revisó la [retirada de los cuatro recursos temporales](evidencias/16-desactivar.json). El [stack finalizó la actualización](evidencias/16-desactivado.json) a las 14:34:58 de Ecuador. AutoHeal quedó en false y Threshold en 5.

### Evidencias complementarias

| Prueba | Evidencia por incorporar |
|---|---|
| Arquitectura | Captura del stack, OAC, Stream y PITR |
| Avisos | Correo SNS si se confirma la suscripción |
| PITR opcional | Instante, tabla nueva y verificación |
