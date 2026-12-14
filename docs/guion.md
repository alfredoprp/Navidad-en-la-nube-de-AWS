# Santa Cloud · Guion de defensa

Duración aproximada de cuatro minutos. Abran el [PDF](Santa-Cloud.pdf) sin conexión o la [presentación HTML](defensa.html) con las flechas del teclado. Para usar el HTML conserven la estructura del repositorio. Si muestran la web, inicien sesión antes de proyectar y mantengan ocultos los datos personales.

## 1 · El reto  /  20 segundos

¿Qué pasa si el Grinch modifica un regalo directamente en la base de datos y borra otra solicitud? Para el Polo Norte el problema es doble. Hay que recuperar el regalo correcto y demostrar que ningún otro pedido cambió. Partimos de mil solicitudes oficiales.

## 2 · La aplicación  /  25 segundos

Cada fila conserva el identificador original, el destinatario, el regalo y el estado. Un operador puede buscar una solicitud y ver cómo cambió. La imagen de esta diapositiva muestra la interfaz nueva con datos simulados. Las capturas del incidente pertenecen al ensayo real en AWS con la interfaz anterior.

## 3 · La arquitectura  /  40 segundos

Sigan el recorrido desde CloudFront hasta DynamoDB. S3 guarda la web y Cognito identifica al operador. API Gateway dirige las solicitudes a Lambda. El punto clave del dibujo es la salida de DynamoDB hacia Streams. Incluso si alguien evita la API, el Stream recoge las imágenes anterior y posterior. Guardamos los eventos en S3 y los consultamos por solicitud en Auditoria.

## 4 · El sabotaje  /  35 segundos

En Ohio cambiamos cinco regalos y borramos cinco solicitudes directamente en DynamoDB. Señalen [el panel del incidente](../evidencias/03-panel-ataque.jpg). Quedaron 990 sanas. En NAV-0001 el regalo cambió y el hash guardado quedó desactualizado. Recalculamos SHA-256 y contrastamos el resultado con el historial íntegro. NAV-0002 faltaba por completo, pero el historial conservaba su versión anterior.

## 5 · La recuperación  /  45 segundos

Elegimos un instante cuatro segundos anterior al primer cambio. Restauramos diez solicitudes desde el historial. Al repetir la operación, [las diez quedaron sin cambios](../evidencias/06-reintento.json). ¿Cómo sabemos que los regalos son correctos? Leímos todas las páginas de la tabla y comparamos cada campo con el CSV original. El [informe final](../evidencias/07-despues.json) acredita mil coincidencias, sin faltantes ni sobrantes. El CSV sirvió para verificar el resultado.

## 6 · Un paso por delante  /  40 segundos

Al superar cinco cambios en 60 segundos registramos un incidente y publicamos en SNS. [CloudWatch registró la alarma](../evidencias/08-cloudwatch.jpg). Después confirmamos la suscripción y recibimos un correo de prueba enviado manualmente por SNS. En otro ensayo activamos AutoHeal y provocamos tres modificaciones y tres eliminaciones. Los [registros de ejecución](../evidencias/14-cloudwatch-autoheal.json) muestran la recuperación en unos dos segundos desde el sexto cambio. Es una medición puntual. [Comprobamos las mil filas](../evidencias/15-integridad-autoheal.json) y desactivamos AutoHeal.

## 7 · Decisiones y límites  /  35 segundos

Para unos pocos pedidos usamos el historial. Ante daño generalizado, PITR permite recuperar una tabla nueva y validarla antes de cambiar la aplicación. AutoHeal queda apagado porque una ráfaga legítima también puede superar el umbral. Nuestra prueba de éxito es que cada solicitud recuperada coincide con la fuente independiente.

## Preguntas del jurado

- **¿Qué pasa si alguien recalcula el hash?** SHA-256 por sí solo no autentica al autor. Una escritura con hash coherente podría pasar la comprobación. Para investigar hay que contrastar versiones anteriores y una referencia confiable, además de limitar permisos de escritura.
- **¿Por qué hay cinco avisos en el primer ensayo?** La misma ventana produjo conteos de seis a diez. Corresponden a una sola ráfaga.
- **¿Cuánto cuesta?** Depende del uso y de los créditos disponibles. PITR, almacenamiento, solicitudes y métricas pueden generar cargos.

Si falla la conexión, abran la [captura de NAV-0002](../evidencias/05-restauracion.jpg) y comparen los informes [durante](../evidencias/04-durante.json) y [después](../evidencias/07-despues.json). Para una demostración en vivo basta consultar el historial y la integridad. Eviten repetir el sabotaje sobre la tabla compartida.
