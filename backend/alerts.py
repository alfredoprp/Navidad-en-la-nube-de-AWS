"""Ventana móvil compartida entre lotes y particiones del Stream."""
import json
import os
from datetime import timedelta
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from common import audit, pages, log
from history import parse_time

sns = boto3.client("sns")
metrics = boto3.client("cloudwatch")


def detect(events):
    changes = [e for e in events if e["evento"] in ("MODIFY", "REMOVE")
               and e["origen"] != "restauracion"]
    if not changes:
        return
    # Una clave determinista impide contar dos veces el mismo evento.
    for e in changes:
        audit.put_item(Item={"entidad_id": "Actividad",
                             "timestamp": e["fecha"] + "#" + e["event_id"],
                             "id": e["entidad_id"].split("#", 1)[1]})
    for end in sorted({e["fecha"] for e in changes}):
        start = (parse_time(end) - timedelta(seconds=59)).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows = list(pages(audit.query, KeyConditionExpression=Key("entidad_id").eq("Actividad")
                          & Key("timestamp").between(start, end + "~")))
        count = len(rows)
        metrics.put_metric_data(Namespace="Navidad2026", MetricData=[
            {"MetricName": "Cambios60s", "Value": count, "Unit": "Count"}])
        if count <= int(os.environ["THRESHOLD"]):
            continue
        ids = sorted({r["id"] for r in rows})
        # Un lote posterior puede ampliar la misma ráfaga. Conservar cada corte.
        key = {"entidad_id": "Incidente", "timestamp": f"{end}#{count:010d}"}
        message = {"fecha": end, "desde": start, "total": count, "ids": ids}
        try:
            audit.put_item(Item={**key, **message, "publicado": False},
                           ConditionExpression="attribute_not_exists(entidad_id)")
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise
            previous = audit.get_item(Key=key, ConsistentRead=True)["Item"]
            if previous["publicado"]:
                continue
        sns.publish(TopicArn=os.environ["TOPIC"], Subject="Polo Norte: actividad inusual",
                    Message=json.dumps(message))
        audit.update_item(Key=key, UpdateExpression="SET publicado = :ok",
                          ExpressionAttributeValues={":ok": True})
        log.warning("Incidente %s: %d cambios", end, count)
