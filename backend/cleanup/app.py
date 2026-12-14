"""Recurso de CloudFormation. Solo vacía los buckets propios al borrar el stack."""
import json
import logging
import os
import urllib.request

import boto3

log = logging.getLogger()
log.setLevel(logging.INFO)
s3 = boto3.client("s3")


def empty(bucket):
    # Leer siempre la primera página restante evita saltos al borrar versiones.
    while True:
        page = s3.list_object_versions(Bucket=bucket, MaxKeys=1000)
        objects = [{"Key": obj["Key"], "VersionId": obj["VersionId"]}
                   for kind in ("Versions", "DeleteMarkers") for obj in page.get(kind, [])]
        if not objects:
            return
        result = s3.delete_objects(Bucket=bucket, Delete={"Objects": objects, "Quiet": True})
        if result.get("Errors"):
            raise RuntimeError("S3 rechazó el vaciado. Compruebe la retención.")


def handler(event, context):
    reply = {k: event[k] for k in ("StackId", "RequestId", "LogicalResourceId")}
    reply.update(PhysicalResourceId=event.get("PhysicalResourceId", context.log_stream_name),
                 Status="SUCCESS", Reason="Operación completada")
    try:
        if event["RequestType"] == "Delete":
            empty(os.environ["SITE"])
            if event["ResourceProperties"]["Preserve"] == "false":
                empty(os.environ["HISTORY"])
    except Exception:
        log.exception("No se pudieron vaciar los buckets")
        reply.update(Status="FAILED", Reason="Compruebe el log de limpieza y Object Lock")
    # ResponseURL es una URL prefirmada. Nunca registrar el evento ni la URL.
    request = urllib.request.Request(event["ResponseURL"], method="PUT",
                                     headers={"Content-Type": ""}, data=json.dumps(reply).encode())
    with urllib.request.urlopen(request, timeout=10) as response:
        log.info("Respuesta a CloudFormation: %s", response.status)
