# Santa Cloud · Mejoras posibles y riesgo para la entrega

**Recomendación para el equipo.** Conservar el despliegue actual mientras se prepara la defensa. Primero actualizar las evidencias y ensayar los tres fallos de la [auditoría](AUDITORIA.md) en local. Si hay tiempo para una corrección, empezar por A3. Si se busca una mejora visible de bajo riesgo, mostrar las diferencias que ya devuelve la API.

**Actualización.** A1, A2 y A3 ya se corrigieron y probaron en local. La tabla conserva la valoración inicial de las propuestas. Para que los cambios funcionen en AWS falta publicar el backend.

## 1. Qué conviene hacer y cuándo

La viabilidad estima qué tan fácil sería introducir y revertir un cambio **antes de la entrega**. El beneficio mide su aporte al reto. El riesgo estima el daño si falla. El esfuerzo es relativo al código actual. Son valoraciones técnicas, sin equivalencia con la nota del jurado.

- **5/5** se puede hacer sin cambiar la aplicación publicada.
- **4/5** cambio acotado, fácil de probar y retirar.
- **3/5** requiere probar el comportamiento del backend o la integración en AWS.
- **2/5** afecta escrituras automáticas, permisos o varios componentes.
- **1/5** conviene posponerlo por el alcance del cambio.

| Mejora | Viabilidad | Beneficio | Riesgo | Esfuerzo | Decisión sugerida |
|---|---:|---|---|---|---|
| Actualizar evidencias, explicar la confirmación posterior de SNS y ensayar la defensa | 5/5 | Alto | Bajo | Bajo | Hacer primero, sin volver a sabotear |
| Mostrar en una tabla los cambios que ya informa Integridad | 4/5 | Alto | Bajo | Bajo | Primera mejora visual |
| Panel de incidentes con fecha, conteos y última verificación | 4/5 | Medio | Bajo | Bajo | Solo lectura, reutilizar los datos actuales |
| Informe imprimible desde el navegador para guardar en PDF | 4/5 | Medio | Bajo | Bajo | Opcional, ocultar datos personales |
| A3 · Impedir que una edición valide un registro dañado | 3/5 | Muy alto | Medio | Medio | Primera corrección funcional |
| A1 · Detectar ráfagas aunque lleguen eventos desordenados | 3/5 | Alto | Medio | Medio | Segunda corrección, probar avisos duplicados |
| Separar el acceso a DynamoDB por hilo en la recuperación masiva | 3/5 | Alto | Medio | Medio | Probar lotes y fallos parciales |
| Alertas de retraso y errores de la función Archive | 3/5 | Alto | Medio | Medio | Revisar consumo y avisos antes de activar |
| A2 · Proteger ediciones posteriores frente a reintentos de AutoHeal | 2/5 | Muy alto | Alto | Alto | Prioritario antes de dejar AutoHeal encendido |
| Vista previa de restauración con selección de IDs y control de conflictos | 2/5 | Alto | Alto | Alto | Después de A2, con pruebas aisladas |
| Registrar qué operador realizó cada acción de la API | 2/5 | Medio | Medio | Alto | Diseñar cómo vincular petición y evento |
| Roles de administrador, operador y observador | 2/5 | Alto | Alto | Alto | Probar permisos por ruta y conservar acceso administrativo |
| Despliegue automático a AWS tras cada cambio en main | 1/5 | Medio | Alto | Alto | Posponer. Empezar con pruebas automáticas sin publicar |

**Cómo interpretar la tabla.** A2 tiene baja viabilidad inmediata y beneficio muy alto. Conviene mantener AutoHeal desactivado durante el ensayo manual hasta resolverlo. Aunque esté apagado, repetir una restauración masiva antigua puede revertir ediciones recientes.

## 2. Medidas inmediatas para no perder trabajo

1. **Antes del ensayo**, confirmar que cada integrante usa su propia cuenta. Cambiar la contraseña del operador que se expuso por autocompletado si sigue vigente. Evitar compartir contraseñas, sesiones o capturas del formulario.
2. **Durante un incidente**, pausar ediciones y guardar el informe. Revisar la integridad incluso si no llegó un correo. Si una fila aparece alterada, consultar su historial antes de guardarla.
3. **Al recuperar**, comprobar la hora UTC y los IDs implicados. Si alguien ya retomó su trabajo, revisar las versiones individualmente antes de repetir un lote. Evitar recargar el CSV para corregir el daño.
4. **Al cerrar**, comparar la tabla con el CSV y conservar el resultado. Para el conjunto original se esperan 1.000 iguales, cero modificados, eliminados y sobrantes. En una tabla con cambios legítimos, comparar también con la referencia acordada al iniciar la prueba.

## 3. Cómo saber si una corrección funciona

| Caso | Cambio propuesto | Prueba que debe pasar |
|---|---|---|
| [A3 · CRUD](../backend/crud/app.py) | Recalcular el hash de la fila almacenada antes de aceptar el formulario. Condicionar la escritura a la versión leída y comunicar el conflicto en la web. | Alterar el regalo en memoria y después editar solo el estado. La API rechaza la operación o preserva la detección. Una edición legítima de una fila íntegra sigue funcionando. |
| [A1 · Detección](../backend/alerts.py) | Reevaluar las ventanas afectadas por eventos tardíos y evitar avisos repetidos del mismo incidente. | Seis cambios en cinco segundos generan alerta tanto en orden ascendente como descendente. El segundo 59 entra en la ventana y el 60 queda fuera. Repetir el lote no duplica el aviso. |
| [A2 · AutoHeal](../backend/heal/app.py) y [restauración](../backend/restore.py) | Identificar el incidente y la versión afectada por ID. Guardar el resultado y reintentar solo fallidos. Pedir revisión si detecta una edición posterior. | Recuperar seis solicitudes, editar una legítimamente y volver a entregar el aviso. La edición debe conservarse. Probar además un fallo parcial, un reintento manual y un aviso simultáneo. |

### Mejora visual de menor riesgo

En **Auditoría y recuperación**, presentar los campos `diferencias` e `ids_eliminados` de `GET /integridad`. Ejemplo basado en el [ensayo registrado](../evidencias/04-durante.json).

| Solicitud | Campo | Última referencia íntegra | Estado actual |
|---|---|---|---|
| NAV-0001 | Regalo | Bicicleta | Carbon del Grinch |
| NAV-0002 | Registro | Existe historial | Eliminado |

La tabla debe limitarse a mostrar datos y ofrecer **Consultar historial**. Evitar afirmar qué valor se restaurará desde una fecha determinada. Una vista previa exacta necesita calcular la versión objetivo para ese intervalo y comprobar de nuevo que siga vigente al confirmar.

En el panel de incidentes, distinguir los conteos sucesivos de una misma ráfaga. Los valores 6, 7, 8, 9 y 10 de la primera prueba describen cinco avisos del mismo episodio. Si falla la consulta, mostrar que el estado está pendiente de verificar.

## 4. Cómo se reflejarían los cambios en AWS

El repositorio actual no contiene un flujo de GitHub Actions que publique en AWS. **Un push comparte el código en GitHub.** Para actualizar la web o las funciones hay un paso de publicación separado. El entorno del equipo es la pila `navidad-2026` en `us-east-2` (Ohio).

| Archivos modificados | Cómo llegan a su destino | Cómo comprobarlos | Cómo volver atrás |
|---|---|---|---|
| README, docs, evidencias o tests | Commit y push a GitHub. Sin despliegue. | Abrir el documento o ejecutar las pruebas. | Corregir con otro commit. |
| HTML, CSS, JavaScript o SVG de frontend | Publicar los archivos en el bucket **SiteBucket**. CloudFront sirve la web. | Tras renovar la caché, abrir la URL y comprobar inicio de sesión, búsqueda e integridad. | Volver a publicar la copia anterior del sitio, con la configuración correcta del entorno. |
| Python de backend | Validar, compilar y actualizar la pila mediante SAM. Las funciones comparten el directorio backend. | Revisar el conjunto de cambios y probar las rutas afectadas en un entorno aislado. | Volver a compilar y desplegar la versión estable compatible con los datos actuales. |
| Plantilla SAM, IAM, Cognito, alarmas o parámetros | Revisar la propuesta de cambios en CloudFormation antes de aplicarla. | Confirmar recursos, permisos, parámetros y salidas. | Revisar el impacto de recuperar la configuración anterior antes de aplicarla. Los datos escritos requieren recuperación aparte. |
| Interfaz y API a la vez | Publicar primero una API compatible con la web anterior y después el frontend. | Verificar ambas versiones de la interfaz durante la transición. | Retirar primero la web nueva y conservar la API compatible hasta confirmar estabilidad. |

Para una publicación futura, consultar [despliegue](../README.md#despliegue) y [publicación del frontend](../README.md#publicar-la-interfaz-e-invitar-a-un-operador). No hace falta crear otro usuario por cada actualización.

### Antes de publicar

- Anotar el commit estable, la cuenta, región, pila y parámetros. Guardar una copia de los archivos publicados actualmente, incluido el `config.js` de ese entorno. La plantilla habilita versionado en el bucket de historial. El bucket del sitio no lo declara.
- Verificar que `frontend/config.js` apunta a la API y al cliente Cognito correctos. El archivo base de Git tiene valores vacíos. Si cambian salidas o AutoHeal, regenerarlo con [configure_frontend.py](../scripts/configure_frontend.py) antes de publicar. No subir la configuración local a Git.
- Para ensayar escrituras, utilizar una cuenta o región de pruebas autorizada. Con los nombres fijos de las tablas, crear otra pila en la misma cuenta y región no garantiza aislamiento. Para practicar sin recursos nuevos, usar la [demostración en memoria](README-demostracion.md).
- Si CloudFormation propone sustituir o eliminar tablas, buckets o el grupo de usuarios, detener la publicación y revisar el motivo. No usar `sam delete` para deshacer una actualización.

## 5. Comprobación local antes de decidir

Desde PowerShell, con el [entorno local preparado](README-companera.md), ejecutar lo siguiente. Estos comandos no publican cambios en AWS.

```powershell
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

La [auditoría inicial](AUDITORIA.md) registró tres casos pendientes de seis. El último comando devuelve 1 mientras haya hallazgos. Con las tres correcciones se esperan seis controles correctos y código 0. Para cambios visuales repetir también el [recorrido del navegador](README-demostracion.md#3-practicar-el-crud-en-el-navegador).

Si cambia el backend o la infraestructura, añadir la validación de SAM.

```powershell
sam validate --lint -t infra/template.yaml --region us-east-2
sam build -t infra/template.yaml --build-dir .aws-sam/revision/build
```

**Decisión de publicación.** Si falla una prueba que antes pasaba, el cambio aún no está listo. Si no hay tiempo para comprobarlo y volver atrás, conservar el despliegue estable y presentar las [evidencias del ensayo](README-ensayo-AWS.md).
