import json
import logging
import os
import boto3
from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError
from model import plain

log = logging.getLogger()
log.setLevel(logging.INFO)
db = boto3.resource("dynamodb")
table = db.Table(os.environ["TABLE"])
audit = db.Table(os.environ["AUDIT"])


class Problem(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def pages(operation, **kwargs):
    while True:
        page = operation(ConsistentRead=True, **kwargs)
        yield from map(plain, page["Items"])
        if not page.get("LastEvaluatedKey"):
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def get(key):
    return plain(table.get_item(Key={"id_solicitud": key}, ConsistentRead=True).get("Item"))


def unchanged(current, fields):
    # Una modificación externa puede conservar el hash. Proteger cada campo leído.
    if not current:
        return Attr("id_solicitud").not_exists()
    guard = Attr("id_solicitud").exists()
    for field in sorted(set(fields) | current.keys() | {"origen"}):
        guard &= Attr(field).eq(current[field]) if field in current else Attr(field).not_exists()
    return guard


def http(run):
    def handler(event, context):
        try:
            data = json.loads(event.get("body") or "{}")
            if not isinstance(data, dict):
                raise ValueError("Se espera un objeto JSON")
            status, result = run(event["routeKey"], (event.get("pathParameters") or {}).get("id"),
                                 event.get("queryStringParameters") or {}, data)
        except Problem as exc:
            status, result = exc.status, {"error": str(exc)}
        except ValueError as exc:
            status, result = 400, {"error": str(exc)}
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                status, result = 409, {"error": "Conflicto de escritura"}
            else:
                log.exception("Fallo de AWS")
                status, result = 502, {"error": "Error del servicio AWS"}
        except Exception:
            log.exception("Fallo interno")
            status, result = 500, {"error": "Error interno"}
        log.info("%s %s", event["routeKey"], status)
        return {"statusCode": status, "headers": {"Content-Type": "application/json",
                                                   "Cache-Control": "no-store"},
                "body": json.dumps(plain(result), ensure_ascii=False)}
    return handler
