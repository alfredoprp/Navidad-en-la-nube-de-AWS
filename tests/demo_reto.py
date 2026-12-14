"""Reproduce los dos ensayos del reto en memoria, sin una cuenta de AWS."""
import argparse
import json
from unittest.mock import patch

from recorrido import Local, app


def verificar(demo, etapa, modificados=0, eliminados=0):
    informe = app.compare(demo.rows, demo.current)
    panel = app.request(app.reports, "GET /integridad")
    conteos = tuple(informe[k] for k in ("iguales", "modificados", "eliminados", "sobrantes"))
    demo.assertEqual(conteos, (1000 - modificados - eliminados, modificados, eliminados, 0))
    demo.assertEqual((panel["sanos"], panel["alterados"], panel["eliminados"]), conteos[:3])
    demo.assertFalse(panel["sin_historial_integro"])
    print(etapa, "| iguales %d | modificados %d | eliminados %d | sobrantes %d" % conteos)


def ejecutar(demo, modo):
    for fila in demo.rows.values():
        demo.write(Item=dict(fila))
    verificar(demo, "Inicio")
    numeros = range(11, 17) if modo == "autoheal" else range(1, 11)
    ids = [f"NAV-{n:04d}" for n in numeros]
    for n, clave in zip(numeros, ids):
        # Se conserva el hash anterior al cambiar el regalo, como en DynamoDB.
        if n % 2:
            demo.write(Item=dict(demo.current[clave], regalo="Carbon del Grinch"))
        else:
            demo.delete(Key={"id_solicitud": clave})
        if n == numeros[4]:
            demo.sns.publish.assert_not_called()
        if n == numeros[5]:
            demo.sns.publish.assert_called_once()
    verificar(demo, "Sabotaje", len(ids) // 2, len(ids) // 2)
    mensaje = demo.sns.publish.call_args.kwargs["Message"]
    incidente = json.loads(mensaje)
    demo.assertEqual(incidente["ids"], ids)
    print("SNS simulado | primer aviso al sexto cambio | afectados", ", ".join(ids))
    avisos = demo.sns.publish.call_count

    def recuperar():
        if modo == "autoheal":
            app.heal.handler({"Records": [{"Sns": {"Message": mensaje}}]}, None)
        elif modo == "individual":
            for clave in ids:
                app.request(app.recovery, "POST /restaurar/{id}", clave, {})
        else:
            resultado = app.request(app.recovery, "POST /restaurar-masivo",
                                    data={"desde": incidente["desde"]})
            demo.assertFalse(resultado["fallidos"])
            print("Lote |", {k: len(v) for k, v in resultado.items()})

    recuperar()
    verificar(demo, "Recuperacion " + modo)
    escrituras = len(demo.writes)
    recuperar()
    demo.assertEqual(len(demo.writes), escrituras)
    demo.assertEqual(demo.sns.publish.call_count, avisos)
    verificar(demo, "Reintento sin escrituras ni avisos adicionales")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("modo", choices=["individual", "masivo", "autoheal"])
    args = cli.parse_args()
    demo = Local()
    with patch("botocore.httpsession.URLLib3Session.send",
               side_effect=AssertionError("La prueba local no debe contactar con AWS")):
        try:
            demo.setUp()
            ejecutar(demo, args.modo)
        finally:
            demo.doCleanups()
