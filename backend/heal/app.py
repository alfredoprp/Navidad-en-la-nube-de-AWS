"""Fase 2 opcional. SNS entrega al menos una vez."""
import json
from common import log
from history import parse_time
from restore import bulk


def handler(event, context):
    for record in event["Records"]:
        incident = json.loads(record["Sns"]["Message"])
        versions = incident.get("versiones", {})
        if not versions or set(versions) != set(incident["ids"]):
            log.warning("Aviso sin versiones completas. Revisar manualmente el incidente.")
            continue
        result = bulk(parse_time(incident["desde"]), versions)
        log.info("AutoHeal: %d restaurados, %d sin cambios, %d fallidos",
                 *(len(result[k]) for k in ("restaurados", "sin_cambios", "fallidos")))
        if result["fallidos"]:
            raise RuntimeError("AutoHeal incompleto")
