# Santa Cloud · Cómo reproducir el reto paso a paso

El Polo Norte recibe solicitudes de regalos. Cada solicitud conserva su ID, la persona, el regalo y el estado de entrega. El reto consiste en descubrir qué cambió cuando alguien altera o borra solicitudes directamente en DynamoDB, recuperarlas y demostrar que coinciden con el archivo original.

**Si es tu primera vez, sigue los pasos 1 a 5.** Puedes hacer todos los ejercicios locales sin credenciales, sin desplegar y sin cambiar la tabla del equipo. El paso 6 describe el ensayo en AWS para quien administra el entorno.

| Quiero… | Dónde hacerlo | Resultado |
|---|---|---|
| Ver el trabajo publicado | Paso 1, navegador | Consultar el panel y el historial real |
| Preparar mi copia | Paso 2, PowerShell | Ejecutar once pruebas de Python |
| Crear, buscar, editar y borrar | Paso 3, navegador local | Practicar con datos temporales |
| Reproducir el sabotaje | Paso 4, terminal local | Recuperar los mismos IDs de las evidencias |
| Explicarlo al jurado | Paso 5, informes y capturas | Acreditar cada resultado |
| Hacer otro ensayo en AWS | Paso 6, entorno autorizado | Generar evidencias nuevas |

## 1. Recorrer la aplicación publicada

Abre [Santa Cloud](https://d3o0y8bfj082kg.cloudfront.net/) desde cualquier equipo. Ya está desplegada. Para entrar necesitas una cuenta de operador de Cognito, distinta de tu cuenta de GitHub. Si recibiste una invitación, usa el usuario asignado y la contraseña temporal, después elige tu contraseña. Si solo tienes GitHub, continúa con el paso 2.

1. Pulsa **Ingresar → Solicitudes**. Con el conjunto original verás 1.000 solicitudes, 20 por página y 50 páginas.
2. Busca `NAV-0002` y pulsa **Buscar**. Comprueba el resultado. Pulsa **Limpiar**, prueba un país y un estado y avanza con **Siguiente**. Las tarjetas superiores cuentan toda la tabla, aunque filtres la lista.
3. En **Auditoría y recuperación**, pulsa **Verificar**. Con la tabla recuperada deben aparecer **1.000 sanos, 0 alterados, 0 eliminados y 0 sin referencia**.
4. En el campo ID escribe `NAV-0002` y pulsa **Consultar**. Abre los eventos del ensayo. Se muestran del más reciente al más antiguo. En orden cronológico hubo creación, eliminación y restauración. Compara con la [captura original](../evidencias/05-restauracion.jpg).
5. Pulsa **Descargar informe**. El JSON contiene la hora de consulta, la región, la integridad y los incidentes. Guárdalo junto a las evidencias de la sesión y pulsa **Salir** al terminar.

Los operadores pueden escribir en la tabla compartida. Para este recorrido basta con consultar. Si creas una solicitud allí y después la borras, el historial seguirá mostrando esa baja.

## 2. Preparar una copia local en Windows

Si todavía no tienes el repositorio, sigue los [pasos de invitación, instalación y clonación](README-companera.md). Necesitas Git, Python 3.12 y un navegador. Puedes usar la terminal de VS Code. Si ya lo clonaste y no tienes cambios pendientes, ejecuta `git pull --ff-only origin main` desde la carpeta del proyecto.

Abre PowerShell en la carpeta que contiene `README.md`, `tests` y `data`. Crea el entorno solo la primera vez.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install boto3
```

En cada terminal nueva define la variable y ejecuta las pruebas.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m unittest discover -s tests -v
Get-FileHash .\data\dataset_navidad_2026.csv -Algorithm SHA256
```

Espera **11 pruebas y OK**. La huella del archivo oficial debe ser `C933C813992E9CC4650756A34D67A44E8C46532D553FF44B80FF8CD0EB3F09A8`. Si difiere, revisa tu copia antes de comparar resultados. Evita guardar el CSV desde una hoja de cálculo.

## 3. Practicar el CRUD en el navegador

```powershell
& $python tests/recorrido.py
```

Abre [la aplicación local](http://127.0.0.1:8741/) en una sola pestaña. El navegador inicia sesión de forma simulada y ejecuta 13 comprobaciones con `NAV-9001`. Busca **Prueba local superada · Santa Cloud**. Compara con [esta captura](../evidencias/17-recorrido-local.jpg). La tabla local empieza vacía. Los datos se reinician al recargar.

Para probar tú misma, espera a que termine el recorrido automático y vuelve a **Solicitudes → Limpiar → + Nueva solicitud**. Usa este ejemplo ficticio, distinto del usado por la prueba.

| Campo | Valor |
|---|---|
| ID | NAV-9002 |
| Nombre y apellido | Prueba / Polar |
| Edad | 8 |
| País y ciudad | Ecuador / Quito |
| Regalo y cantidad | Libro / 1 |
| Fecha | 14 de diciembre de 2026 |
| Estado | Pendiente |

1. **Crear.** Prueba cantidad 4. El formulario debe impedir guardar. Vuelve a 1 y pulsa **Guardar**.
2. **Leer.** Busca `NAV-9002` y comprueba que figura un libro. Si hay filtros previos, pulsa **Limpiar**.
3. **Actualizar.** Pulsa **Editar**, cambia el regalo a Rompecabezas y el estado a Enviado. Guarda y busca por apellido Polar, país Ecuador y estado Enviado.
4. **Eliminar.** Pulsa **Eliminar** en la fila de `NAV-9002` y confirma. El ID desaparece de la lista. En **Auditoría y recuperación** debe aparecer entre los eliminados.
5. **Recuperar.** Consulta `NAV-9002` y pulsa **Restaurar última íntegra**. Confirma y vuelve a buscarlo. Debe aparecer Rompecabezas, Enviado.
6. **Volver a la primera versión.** Consulta otra vez el historial, abre **Creación** y pulsa **Restaurar esta versión**. Confirma. Limpia el filtro Enviado para encontrar Libro, Pendiente.

Cierra el servidor con **Ctrl+C**. La edición normal recalcula el hash y se considera válida. El siguiente ejercicio cambia el regalo conservando el hash anterior para reproducir el sabotaje.

## 4. Reproducir al Grinch con las 1.000 filas

Ejecuta cada comando desde la raíz, en la misma terminal. Cada ejecución de [demo_reto.py](../tests/demo_reto.py) parte de una copia nueva del CSV en memoria. Usa la lógica del backend y simula DynamoDB, Streams, S3, métricas y SNS. Los avisos salen en la terminal. No se envían correos y el resultado no se refleja en la página de AWS.

### A. Recuperar una solicitud a la vez

```powershell
& $python tests/demo_reto.py individual
```

Entre `NAV-0001` y `NAV-0010`, los impares reciben `Carbon del Grinch` y los pares desaparecen. El programa consulta la integridad y usa la recuperación individual para cada ID. El historial conserva el regalo anterior incluso si ya no existe la fila.

### B. Recuperar las diez desde el inicio del incidente

```powershell
& $python tests/demo_reto.py masivo
```

El mismo daño se revierte en una operación por intervalo. Observa los dos resultados de **Lote**. El primero muestra 10 restaurados y 0 fallidos. El segundo muestra 0 restaurados y 10 sin cambios. Repetir la operación no duplicó escrituras.

### C. Detectar la ráfaga y activar AutoHeal en memoria

```powershell
& $python tests/demo_reto.py autoheal
$LASTEXITCODE
```

Se modifican los tres IDs impares y se eliminan los tres pares entre `NAV-0011` y `NAV-0016`. El umbral es cinco cambios en 60 segundos. La prueba confirma que el quinto aún no dispara SNS y el sexto sí. Entrega el aviso simulado a la función AutoHeal y repite el mensaje para verificar que no se duplique la recuperación. El parámetro del stack real permanece intacto.

| Etapa | Iguales al CSV | Modificados | Eliminados | Sobrantes |
|---|---:|---:|---:|---:|
| Inicio | 1.000 | 0 | 0 | 0 |
| Sabotaje A o B | 990 | 5 | 5 | 0 |
| Sabotaje C | 994 | 3 | 3 | 0 |
| Tras cada recuperación y reintento | 1.000 | 0 | 0 | 0 |

Cada comando debe terminar con código 0. Los mensajes de incidente forman parte del ejercicio. Una excepción o un código distinto de cero indica que la prueba no completó sus comprobaciones.

## 5. Explicar y demostrar el resultado

**¿Cómo se detecta una escritura directa?** DynamoDB Streams conserva las imágenes anterior y nueva. La función de archivo registra cada evento en S3 y en Auditoria. El panel recalcula SHA-256 y lo compara con la última versión íntegra. Un ID ausente con historial se marca como eliminado.

**¿Cómo sabemos que se recuperó el original?** El verificador compara los diez campos y el hash con el CSV independiente. Ignora el metadato de restauración. Una edición legítima puede tener un hash válido y diferir del CSV. Por eso mostramos las dos comprobaciones.

| Mostrar al jurado | Qué buscar |
|---|---|
| [Antes](../evidencias/01-antes.json), [operaciones](../evidencias/02-operaciones.json) y [durante](../evidencias/04-durante.json) | 1.000 coincidencias iniciales y diez IDs afectados directamente en AWS |
| [Panel](../evidencias/03-panel-ataque.jpg) e [historial S3](../evidencias/10-historial-s3.json) | Diferencias por campo y rastro de NAV-0002 |
| [Resultado](../evidencias/05-restauracion.json), [reintento](../evidencias/06-reintento.json) y [cotejo final](../evidencias/07-despues.json) | Diez recuperaciones, diez sin cambios al repetir y cero diferencias finales |
| [CloudWatch](../evidencias/08-cloudwatch.jpg) y [SNS](../evidencias/09-sns.json) | Alarma y publicaciones al superar el umbral |
| [Segundo ensayo](../evidencias/12-autoheal-prueba.json), [logs](../evidencias/14-cloudwatch-autoheal.json) y [cotejo](../evidencias/15-integridad-autoheal.json) | Seis registros recuperados mediante AutoHeal |

La suscripción de correo se confirmó después del primer ensayo. El equipo recibió un mensaje manual de prueba independiente. Para una exposición sin conexión usa el [PDF](Santa-Cloud.pdf) y el [guion](guion.md). Oculta correos, datos personales y credenciales en las capturas.

## 6. Repetir el ensayo en AWS con autorización del equipo

**Este apartado sí modifica datos reales.** Usa un entorno de demostración autorizado, con su propio historial y sin otros operadores escribiendo. Verifica que el panel y la terminal apuntan al mismo entorno. La cuenta del reto usa Ohio, `us-east-2`. Si solo tienes acceso a GitHub, los pasos anteriores bastan para practicar.

1. **Preparar.** El responsable del entorno puede seguir el [despliegue](../README.md#despliegue) si necesita un entorno nuevo. Para uno existente basta con la sesión AWS autorizada, AWS CLI y el entorno Python. Si se usa `aws login`, instala la dependencia con `& $python -m pip install "boto3[crt]"`. Comprueba la identidad, la región y la tabla antes de escribir.

```powershell
$region = "us-east-2"
$tabla = "Solicitudes"
aws sts get-caller-identity --region $region
aws dynamodb describe-table --table-name $tabla --region $region --query "Table.TableArn"
& $python scripts/verify_integrity.py --tabla $tabla --region $region
$LASTEXITCODE
```

2. **Establecer la referencia.** Si es una tabla nueva y vacía, sigue la [carga inicial](../README.md#1-crear-la-referencia). Antes del sabotaje exige 1.000 iguales, código 0, 1.000 sanos en el panel y cero sin referencia. Confirma que tienes un respaldo y AutoHeal desactivado para observar el daño. Si ya hay diferencias, investígalas antes de continuar.
3. **Simular.** En el entorno de demostración ejecuta el bloque siguiente una sola vez. Anota el valor UTC de `desde` y los diez IDs impresos. La semilla elige otros IDs que el ensayo original hecho con PartiQL. Usa los que aparezcan en tu terminal.

```powershell
& $python scripts/simulate_grinch.py --tabla $tabla --region $region --modo ambos --cantidad 10 --semilla 2026
& $python scripts/verify_integrity.py --tabla $tabla --region $region
$LASTEXITCODE
```

4. **Documentar el daño.** El código 1 es esperado durante el ataque si el informe contiene 990 iguales, 5 modificados y 5 eliminados. El modo `modificar` únicamente cambia regalos y `eliminar` únicamente borra. Si quieres probarlos por separado, recupera la referencia antes de cada nueva ejecución. Espera a que el Stream procese los cambios. Pulsa **Verificar → Descargar informe** y consulta un ID alterado y uno eliminado.
5. **Examinar alertas.** Revisa los incidentes del panel, la métrica `Cambios60s` del espacio `Navidad2026`, la alarma de CloudWatch y el correo de SNS. Una ráfaga puede causar varios avisos. La recepción de un mensaje de prueba manual solo acredita el canal de correo.
6. **Recuperar.** Para probar un ID usa **Consultar → Restaurar última íntegra**. Para reproducir el lote completo directamente, omite la restauración individual. Convierte el `desde` de tu propia prueba a la hora local del navegador en la misma computadora.

```powershell
$desde = Read-Host "Pega el instante UTC que imprimió el simulador"
([DateTimeOffset]::Parse($desde)).LocalDateTime.ToString("yyyy-MM-dd HH:mm:ss")
```

7. Introduce el resultado en **Desde (hora local)**. Pulsa **Restaurar todo desde…** y comprueba el instante UTC antes de confirmar. Si es incorrecto, cancela. Revisa `fallidos`, espera la actualización del historial y repite con el mismo instante para comprobar que no hay nuevas escrituras. **No vuelvas a cargar el CSV para recuperar datos.**
8. **Acreditar.** Repite el verificador del paso 1. Guarda la salida con 1.000 iguales, cero diferencias y código 0. Descarga el informe final del panel. Si faltan eventos, revisa la ejecución de Archive y espera a que termine antes de interpretar los resultados.
9. **Opcional.** Para el segundo ensayo sigue las [instrucciones de AutoHeal](../README.md#un-paso-por-delante-del-grinch). Espera una ventana sin actividad de al menos 60 segundos, activa AutoHeal en el entorno de prueba y repite el paso 3 con `--cantidad 6`. Deja que actúe la recuperación automática. Comprueba los logs y el CSV, y devuelve el parámetro a su valor inicial. Para daños generalizados consulta [PITR](../README.md#recuperación-completa-con-pitr), que genera otra tabla y puede tener coste.
