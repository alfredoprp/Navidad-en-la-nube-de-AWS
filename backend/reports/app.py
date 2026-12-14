from boto3.dynamodb.conditions import Key
from common import audit, http, pages, table
from history import groups, latest, versions, valid
from model import digest, differences, identifier


@http
def handler(route, key, query, data):
    if route == "GET /incidentes":
        return 200, audit.query(KeyConditionExpression=Key("entidad_id").eq("Incidente"),
                                ScanIndexForward=False, Limit=20)["Items"]
    if key:
        events = versions(identifier(key))
        for event in events:
            event["integra"] = valid(event)
        return 200, list(reversed(events))
    current = {r["id_solicitud"]: r for r in pages(table.scan)}
    healthy, changed, deleted, unknown = 0, {}, [], []
    for key, history in groups():
        expected, actual = latest(history), current.pop(key, None)
        if not expected:
            unknown.append(key)
        elif actual is None:
            deleted.append(key)
        elif digest(actual) != expected["hash"] or actual.get("hash") != expected["hash"]:
            changed[key] = differences(expected, actual)
        else:
            healthy += 1
    return 200, {"sanos": healthy, "alterados": len(changed), "eliminados": len(deleted),
                 "diferencias": changed, "ids_eliminados": deleted,
                 "sin_historial_integro": sorted(unknown + list(current))}
