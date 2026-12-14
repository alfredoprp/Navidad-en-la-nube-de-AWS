"""Comprobaciones complementarias bajo demanda. No escribe en AWS."""
import json
import sys
from unittest.mock import patch

from recorrido import Local, app


def ventana(demo, segundos):
    for i, segundo in enumerate(segundos):
        fila = demo.rows[f"NAV-{i + 1:04d}"]
        registro = app.record(i + 1, fila, None)
        registro["dynamodb"]["ApproximateCreationDateTime"] += segundo
        app.stream.handler({"Records": [registro]}, None)
    return demo.sns.publish.call_count


def reintento(demo):
    # SNS entrega dos veces el mismo mensaje. Entre ambas hay una edición legítima.
    for n in range(1, 7):
        fila = demo.rows[f"NAV-{n:04d}"]
        demo.write(Item=dict(fila))
        demo.delete(Key={"id_solicitud": fila["id_solicitud"]})
    mensaje = demo.sns.publish.call_args.kwargs["Message"]
    demo.assertEqual(json.loads(mensaje)["total"], 6)
    aviso = {"Records": [{"Sns": {"Message": mensaje}}]}
    app.heal.handler(aviso, None)
    clave = "NAV-0001"
    datos = {k: demo.rows[clave][k] for k in app.FIELDS}
    datos["regalo"] = "Libro de prueba"
    app.request(app.crud, "PUT /solicitudes/{id}", clave, datos)
    demo.assertEqual(demo.current[clave]["regalo"], datos["regalo"])
    app.heal.handler(aviso, None)
    return demo.current[clave]["regalo"] == datos["regalo"]


def edicion(demo):
    # El formulario vuelve a enviar todos los campos al actualizar el estado.
    clave = "NAV-0001"
    original = demo.rows[clave]
    demo.write(Item=dict(original))
    demo.write(Item=dict(original, regalo="Carbon del Grinch"))
    demo.assertEqual(app.request(app.reports, "GET /integridad")["alterados"], 1)
    datos = {k: demo.current[clave][k] for k in app.FIELDS}
    datos["estado_entrega"] = "Enviado" if datos["estado_entrega"] != "Enviado" else "Pendiente"
    respuesta = app.crud.handler({"routeKey": "PUT /solicitudes/{id}",
                                  "pathParameters": {"id": clave}, "body": json.dumps(datos)}, None)
    if respuesta["statusCode"] in (409, 422):
        return True
    demo.assertEqual(respuesta["statusCode"], 200)
    informe = app.request(app.reports, "GET /integridad")
    return informe["alterados"] == 1 or demo.current[clave]["regalo"] == original["regalo"]


def auditar():
    casos = [
        ("Seis cambios en orden", lambda d: ventana(d, [0, 1, 2, 3, 4, 5]) == 1),
        ("Segundo 59 dentro de ventana", lambda d: ventana(d, [0, 1, 2, 3, 4, 59]) == 1),
        ("Segundo 60 fuera de ventana", lambda d: ventana(d, [0, 1, 2, 3, 4, 60]) == 0),
        ("A1: aviso con eventos fuera de orden", lambda d: ventana(d, [5, 4, 3, 2, 1, 0]) == 1),
        ("A2: conservar la edicion ante una entrega repetida", reintento),
        ("A3: impedir que guardar el estado valide un regalo alterado", edicion),
    ]
    fallos = 0
    for nombre, prueba in casos:
        demo = Local()
        try:
            demo.setUp()
            correcto = prueba(demo)
            print("OK" if correcto else "REVISAR", nombre)
            fallos += int(not correcto)
        finally:
            demo.doCleanups()
    print(f"{fallos} casos por revisar de {len(casos)}")
    return int(fallos != 0)


if __name__ == "__main__":
    with patch("botocore.httpsession.URLLib3Session.send",
               side_effect=AssertionError("Esta prueba es local")):
        sys.exit(auditar())
