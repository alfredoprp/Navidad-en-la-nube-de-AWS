# Auditoría de Santa Cloud · MEGATHLON 2026

**Corte del 14 de diciembre de 2026, 16:12 de Ecuador.** Revisión de `827c480` en main y del despliegue de Ohio. Se aplicaron los requisitos facilitados por el equipo. El repositorio no contiene una rúbrica oficial aparte que permita calcular una calificación.

## Seguimiento de las correcciones

El código de la revisión posterior pasó los seis controles de auditoría y las once pruebas unitarias en local. Queda pendiente desplegarlo y repetir la verificación en un entorno AWS autorizado. Los resultados de la auditoría inicial se conservan abajo.

| Caso | Corrección | Comprobación local |
|---|---|---|
| A1 | Los cambios tardíos recalculan las ventanas que terminan hasta 59 segundos después. | Seis cambios en orden inverso generan un aviso. Reenviar el lote no lo duplica. |
| A2 | Cada aviso incluye la última versión del Stream por ID. Heal comprueba la versión y la imagen antes de escribir. | Una edición posterior sobrevive al reintento. Un fallo parcial puede repetirse sin reescribir los registros ya recuperados. |
| A3 | El CRUD verifica el hash antes de editar y condiciona la escritura a la imagen leída. | El cambio de estado devuelve 409 si el regalo estaba alterado. |

## Resultados de la auditoría inicial

**Dictamen inicial.** La demostración principal tiene evidencia en AWS y la referencia está íntegra. Hay tres casos reproducibles que impiden afirmar cumplimiento total bajo reintentos, eventos fuera de orden y ediciones simultáneas al incidente. Mantener AutoHeal desactivado para la demostración manual y pausar las ediciones mientras se investiga el daño.

## Evidencia comprobada en esta revisión

- Consultas de lectura a la aplicación desplegada. Diez páginas de 100 solicitudes, 1.000 IDs distintos, sin atributos adicionales salvo los previstos. El panel devolvió 1.000 sanos, 0 alterados, 0 eliminados y 0 sin referencia. NAV-0002 conserva creación, eliminación y restauración. Seis entradas del panel representan distintos conteos de las dos ráfagas, no seis ataques independientes.
- Se ordenaron las filas por ID y las claves alfabéticamente. Se comparó el SHA-256 del arreglo JSON compacto de los diez campos más el hash individual, omitiendo origen. La lectura de la API y el CSV procesado localmente dieron `4f274dcde9e5180334d0394afb939fa6cda9b63c526c8394024ebd950f0bd064`. La huella del archivo CSV sin transformar fue `c933c813992e9cc4650756a34d67a44e8c46532d553ff44b80ff8cd0eb3f09a8`.
- Consola AWS. PITR activado con 35 días, respaldo Navidad-Antes-Del-Grinch disponible, AutoHeal desactivado y una suscripción de correo SNS confirmada. La recepción de un correo manual fue confirmada previamente por el equipo. Falta comprobar el correo generado por una ráfaga real después de confirmar la suscripción.
- SAM CLI 1.175.0 validó con lint y compiló las seis funciones de la plantilla. La función Heal es condicional. Las seis pruebas Python, la sintaxis JavaScript, el panel simulado y los tres ensayos locales de recuperación terminaron correctamente.
- No se modificaron datos, permisos ni recursos de AWS. Los ensayos de sabotaje en AWS citados abajo son evidencias anteriores. Esta revisión no ejecutó despliegue, restauración PITR, eliminación del stack ni una prueba de carga.

## Revisión por requisito

| Área | Resultado y alcance | Prueba o límite |
|---|---|---|
| Dataset y modelo plano | Verificado | [CSV](../data/dataset_navidad_2026.csv) ASCII, 1.000 claves únicas NAV-0001 a NAV-1000, diez campos completos, fechas, rangos y estados válidos. [Modelo](../backend/model.py) con hash canónico. |
| CRUD, filtros, paginación y autenticación | Parcial en AWS | Lecturas reales y pruebas locales de altas, ediciones, bajas, validación e historial. Falta registrar el CRUD completo en la interfaz nueva contra una pila de prueba aislada. [Recorrido](../tests/recorrido.js). |
| Infraestructura | Cumple en plantilla | [SAM](../infra/template.yaml) define Python 3.12, HTTP API, Cognito, CORS limitado a CloudFront, S3 privado con OAC, HTTPS, tablas bajo demanda, Streams con ambas imágenes y salidas. Región de ejemplo us-east-1 y despliegue en us-east-2. No se comprobó deriva completa de recursos. |
| Permisos | Revisado en código | Un rol por función con recursos acotados y métrica restringida al espacio Navidad2026. No se hizo una certificación de permisos efectivos. Todos los operadores web tienen facultad de escritura y recuperación. |
| Historial y respaldo | Cumple para el escenario probado | [Stream](../backend/stream/app.py), [historial S3](../evidencias/10-historial-s3.json) y Auditoria. Claves deterministas y escritura condicional. S3 versionado, cifrado y bloqueo público en plantilla. Object Lock es opcional. El versionado solo no impide que un administrador borre versiones. |
| Modificación y eliminación fuera de la API | Demostrado en AWS | [Operaciones](../evidencias/02-operaciones.json) y [comparación](../evidencias/04-durante.json). 990 iguales, 5 modificados, 5 eliminados, 0 sobrantes. A3 limita la detección si alguien edita después. |
| Recuperación individual y por versión | Probada en local | Se rechazó la versión inválida, se recuperó una eliminación y se volvió a una versión anterior. [Pruebas](../tests/test_app.py). Falta una evidencia individual de la interfaz nueva en AWS. |
| Restauración masiva y reintentos | Demostrada con límites | [Diez recuperados](../evidencias/05-restauracion.json), [diez sin cambios al repetir](../evidencias/06-reintento.json) y [1.000 iguales](../evidencias/07-despues.json). Un reintento con nuevas escrituras requiere protección adicional. |
| Alertas y respuesta automática | Demostradas con límites | [Alarma](../evidencias/08-cloudwatch.json), [publicaciones](../evidencias/09-sns.json), [seis recuperaciones](../evidencias/14-cloudwatch-autoheal.json) y [cotejo](../evidencias/15-integridad-autoheal.json). A1 y A2 se detectaron en la revisión inicial. |
| Costes y eliminación | Pendiente de verificación operativa | Sin servidores dedicados en la plantilla. [PITR y los respaldos pueden consumir créditos](https://aws.amazon.com/dynamodb/pricing/). No se revisó facturación. Retención, protección y Object Lock desactivados por defecto. [Limpieza](../backend/cleanup/app.py) probada con simulación. Probar sam delete solo en una pila desechable y revisar copias manuales fuera del stack. |
| Entrega y defensa | Disponible | [README](../README.md), [ensayo](README-ensayo-AWS.md), [guion](guion.md) y [presentación](Santa-Cloud.pdf). La diapositiva de SNS describe el estado durante la primera prueba. Aclarar que el correo se confirmó después. |

## Casos reproducidos antes de las correcciones

### A1 · Alta · Una ráfaga puede quedar sin aviso

Seis IDs distintos, seis cambios en cinco segundos, un registro por lote. Al recibir segundos 0, 1, 2, 3, 4, 5 se publicó un aviso. En orden 5, 4, 3, 2, 1, 0 se publicaron cero. Los límites de 59 y 60 segundos sí pasaron. [DynamoDB Streams](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Streams.html) conserva el orden por elemento. No se puede asumir ese orden entre IDs.

[alerts.py](../backend/alerts.py) solo calcula ventanas que terminan en las marcas del lote entrante. Al llegar tarde un evento, reevaluar los cierres posteriores ya registrados dentro de los siguientes 59 segundos, con deduplicación por incidente. Comprobar que ambas permutaciones alerten y que repetir un lote no duplique el aviso. Hasta entonces verificar la integridad aunque SNS no avise.

### A2 · Alta · Una entrega repetida puede deshacer trabajo legítimo

Se restauraron seis registros, se editó un regalo por la API y se volvió a entregar el mismo aviso a [Heal](../backend/heal/app.py). La edición desapareció. El [lote](../backend/restore.py) vuelve al estado anterior a la ventana sin reconocer operaciones ya completadas. La condición de escritura protege durante la operación, pero no preserva una edición que ya existía cuando comenzó el reintento.

Guardar el identificador de incidente y el resultado por ID. Condicionar la recuperación a la versión dañada observada, reintentar solo fallidos y marcar conflictos posteriores para revisión. Aplicar el mismo criterio a intervalos manuales. Hasta corregirlo, evitar repetir una recuperación antigua después de reanudar ediciones.

### A3 · Alta · Cambiar el estado puede legitimar el regalo alterado

En memoria se modificó el regalo sin actualizar el hash. El panel detectó la alteración. Después se guardó un cambio de estado desde los valores alterados. [CRUD](../backend/crud/app.py) recalculó el hash del formulario completo y el siguiente informe indicó una fila sana mientras el CSV seguía indicando una diferencia.

Validar el registro almacenado antes de editar, rechazar una base alterada con 409 y comprobar la versión leída al guardar. Mostrar un acceso directo al historial. Mientras tanto, consultar el CSV y elegir una versión íntegra anterior al sabotaje si ya se guardó el dato incorrecto. Un hash sin clave tampoco autentica al autor.

## Reproducir la revisión local

Desde la raíz, con el [entorno de Python preparado](README-companera.md), ejecutar en PowerShell. La última prueba es un diagnóstico independiente que devuelve 1 si persisten hallazgos.

```powershell
sam validate --lint -t infra/template.yaml --region us-east-2
sam build -t infra/template.yaml --build-dir .aws-sam/revision/build
$python = ".\.venv\Scripts\python.exe"
& $python -m unittest discover -s tests -v
node --check frontend/app.js
node tests/frontend.cjs
& $python tests/demo_reto.py individual
& $python tests/demo_reto.py masivo
& $python tests/demo_reto.py autoheal
& $python tests/auditoria_reto.py
$LASTEXITCODE
```

El [diagnóstico](../tests/auditoria_reto.py) dio tres controles correctos y tres por revisar. Usa los manejadores del proyecto con recursos simulados. Estos resultados no prueban que los fallos hayan ocurrido durante los ensayos reales.

## Qué añadir después

1. **Antes de otra demostración.** Confirmar la rotación de la contraseña expuesta por autocompletado. Usar cuentas individuales. Probar los tres arreglos y guardar el resultado. No borrar evidencias ni repetir un ataque en la tabla compartida.
2. **Vista previa de recuperación.** Antes de confirmar, mostrar ID, versión objetivo, diferencias por campo y conflictos con cambios posteriores. Permitir excluir IDs y exportar el resultado. Es la mejora más útil para explicar al jurado qué se recuperará.
3. **Trazabilidad.** Separar observadores y operadores en el autorizador de la API. Registrar la identidad del operador para escrituras de la aplicación y asociar cada recuperación al incidente. El Stream por sí solo no identifica al operador.
4. **Fiabilidad.** Sustituir el recurso DynamoDB compartido entre ocho hilos en restore.py por recursos independientes por hilo siguiendo la [guía de Boto3](https://docs.aws.amazon.com/boto3/latest/guide/resources.html). Ensayar lotes mayores y medir duración. Añadir indicadores de retraso y errores de Archive para distinguir un historial atrasado de uno sano.
5. **Cierre de pruebas.** En una pila aislada, acreditar CRUD, restauración por versión, entrega de SNS desde un incidente real y eliminación del stack. Revisar consumo y créditos. Un ensayo de PITR crea otra tabla y debe planificarse por separado.
