from collections import defaultdict
from datetime import datetime, timezone
from boto3.dynamodb.conditions import Key, Attr
from common import audit, pages
from model import intact


def parse_time(value):
    if not isinstance(value, str):
        raise ValueError("Se requiere fecha ISO con zona horaria")
    date = datetime.fromisoformat(value)
    if date.tzinfo is None:
        raise ValueError("Indique zona horaria o Z")
    return date.astimezone(timezone.utc).replace(microsecond=0)


def versions(key):
    return list(pages(audit.query, KeyConditionExpression=Key("entidad_id").eq("Solicitudes#" + key)))


def groups():
    grouped = defaultdict(list)
    for event in pages(audit.scan, FilterExpression=Attr("entidad_id").begins_with("Solicitudes#")):
        grouped[event["entidad_id"].split("#", 1)[1]].append(event)
    for key, history in grouped.items():
        yield key, sorted(history, key=lambda e: e["timestamp"])


def valid(event):
    row = event["nueva"]
    return (intact(row) and row["hash"] == event["hash"]
            and event["entidad_id"] == "Solicitudes#" + row["id_solicitud"])


def latest(history):
    return next((e["nueva"] for e in reversed(history) if valid(e)), None)


def baseline(history, since):
    for i, event in enumerate(history):
        if (event["evento"] in ("MODIFY", "REMOVE") and event["origen"] != "restauracion"
                and parse_time(event["fecha"]) >= since):
            return True, latest(history[:i])
    return False, None
