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


def offset(moment, seconds):
    return (parse_time(moment) + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def windows(changes):
    # Cada llegada puede cambiar también los cierres de los 59 segundos siguientes.
    # Agrupar intervalos solapados para no consultar una vez por evento.
    intervals = []
    for moment in sorted({e["fecha"] for e in changes}):
        last = offset(moment, 59)
        if intervals and moment <= intervals[-1][1]:
            intervals[-1] = (intervals[-1][0], last)
        else:
            intervals.append((moment, last))
    for first, last in intervals:
        condition = Key("entidad_id").eq("Actividad") & Key("timestamp").between(
            offset(first, -59), last + "~")
        activity = list(pages(audit.query, KeyConditionExpression=condition))
        ends = {r["timestamp"].split("#", 1)[0] for r in activity if r["timestamp"] >= first}
        for end in sorted(ends):
            start = offset(end, -59)
            yield start, end, [r for r in activity if start <= r["timestamp"] <= end + "~"]


def detect(events):
    changes = [e for e in events if e["evento"] in ("MODIFY", "REMOVE")
               and e["origen"] != "restauracion"]
    if not changes:
        return
    # Una clave determinista impide contar dos veces el mismo evento.
    for e in changes:
        audit.put_item(Item={"entidad_id": "Actividad",
                             "timestamp": e["fecha"] + "#" + e["event_id"],
                             "id": e["entidad_id"].split("#", 1)[1],
                             "version": e["timestamp"]})
    for start, end, rows in windows(changes):
        count = len(rows)
        metrics.put_metric_data(Namespace="Navidad2026", MetricData=[
            {"MetricName": "Cambios60s", "Value": count, "Unit": "Count"}])
        if count <= int(os.environ["THRESHOLD"]):
            continue
        ids = sorted({r["id"] for r in rows})
        # Un lote posterior puede ampliar la misma ráfaga. Conservar cada corte.
        key = {"entidad_id": "Incidente", "timestamp": f"{end}#{count:010d}"}
        # Fijar la última versión por ID incluso si hay varios cambios en un segundo.
        versions = {}
        for row in rows:
            if row.get("version"):
                key_id = row["id"]
                versions[key_id] = max(versions.get(key_id, ""), row["version"])
        message = {"fecha": end, "desde": start, "total": count, "ids": ids,
                   "versiones": versions}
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
