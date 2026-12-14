import base64
from decimal import Decimal
import hashlib
import json
import os
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.types import TypeDeserializer
from botocore.exceptions import ClientError
from alerts import detect
from common import audit, log
from model import digest, intact, plain

s3 = boto3.client("s3")
decoder = TypeDeserializer()


def snapshot(raw):
    return plain({k: decoder.deserialize(v) for k, v in raw.items()}) if raw else None


def archive(record):
    change = record["dynamodb"]
    old, new = (snapshot(change.get(k)) for k in ("OldImage", "NewImage"))
    key = change["Keys"]["id_solicitud"]["S"]
    kind = record["eventName"]
    when = datetime.fromtimestamp(change["ApproximateCreationDateTime"], timezone.utc)
    moment = when.isoformat(timespec="seconds").replace("+00:00", "Z")
    # El reloj del Stream tiene resolución de segundos. La secuencia desempata.
    version = f"{moment}#{change['SequenceNumber'].zfill(40)}"
    path = f"history/Solicitudes/{key}/{version}-{kind}.json"
    restored = bool(intact(new) and new.get("origen") == "restauracion")
    event = {"entidad_id": "Solicitudes#" + key, "timestamp": version, "fecha": moment,
             "evento": kind, "anterior": old, "nueva": new, "hash": digest(new or old),
             "integra": intact(new), "origen": "restauracion" if restored else "cambio",
             "objeto": path, "event_id": record["eventID"]}
    body = json.dumps(event, sort_keys=True, ensure_ascii=False).encode()
    try:
        s3.put_object(Bucket=os.environ["HISTORY"], Key=path, IfNoneMatch="*", Body=body,
                      ContentType="application/json",
                      ContentMD5=base64.b64encode(hashlib.md5(body).digest()).decode())
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "PreconditionFailed":
            raise
    # Siempre reintentar la segunda escritura si solo se completó la primera.
    try:
        audit.put_item(Item=json.loads(body, parse_float=Decimal),
                       ConditionExpression="attribute_not_exists(entidad_id)")
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
    return event


def handler(event, context):
    detect([archive(record) for record in event["Records"]])
    log.info("Eventos procesados: %d", len(event["Records"]))
