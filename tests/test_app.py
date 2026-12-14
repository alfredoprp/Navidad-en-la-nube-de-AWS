"""Pruebas locales sin red. Se usa el serializador DynamoDB real y clientes simulados."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, MagicMock

from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "scripts"), str(root / "backend")]
from tools_local import original
from verify_integrity import compare
from model import FIELDS, digest

with patch.dict(os.environ, TABLE="Solicitudes", AUDIT="Auditoria", HISTORY="historial",
                AWS_DEFAULT_REGION="us-east-1", AWS_EC2_METADATA_DISABLED="true"):
    import common
    import alerts
    from crud import app as crud
    from stream import app as stream
    from reports import app as reports
    from recovery import app as recovery
    from heal import app as heal
    from cleanup import app as cleanup


def request(module, route, key=None, data=None, query=None, status=200):
    result = module.handler({"routeKey": route, "pathParameters": {"id": key},
                             "queryStringParameters": query, "body": json.dumps(data or {})}, None)
    if result["statusCode"] != status:
        raise AssertionError(result)
    return json.loads(result["body"])


def record(seq, old, new):
    change = {"ApproximateCreationDateTime": 1797249600, "SequenceNumber": str(seq),
              "Keys": {"id_solicitud": {"S": (old or new)["id_solicitud"]}}}
    for name, row in (("OldImage", old), ("NewImage", new)):
        if row:
            change[name] = TypeSerializer().serialize(row)["M"]
    return {"dynamodb": change, "eventID": str(seq),
            "eventName": "REMOVE" if not new else "MODIFY" if old else "INSERT"}


class Christmas(unittest.TestCase):
    def setUp(self):
        self.rows = original(root / "data/dataset_navidad_2026.csv")
        self.a, self.b = list(self.rows.values())[:2]
        self.current = {}
        self.events = {}
        self.files = {}
        self.writes = []
        self.sns = MagicMock()
        self.enterContext(patch.dict(os.environ, HISTORY="historial", TOPIC="avisos", THRESHOLD="1"))
        self.enterContext(patch.object(alerts, "sns", self.sns))
        self.enterContext(patch.object(alerts, "metrics"))
        self.enterContext(patch.object(stream, "s3")).put_object.side_effect = self.save
        self.enterContext(patch.multiple(common.table,
            get_item=lambda Key, **kw: {"Item": self.current.get(Key["id_solicitud"])},
            put_item=self.write, scan=lambda **kw: {"Items": list(self.current.values())},
            delete_item=lambda Key, **kw: {"Attributes": self.current.pop(Key["id_solicitud"], None)}))
        self.enterContext(patch.multiple(common.audit, put_item=self.append, query=self.query,
            scan=lambda **kw: {"Items": [r for (p, _), r in self.events.items()
                                        if p.startswith("Solicitudes#")]},
            get_item=lambda Key, **kw: {"Item": self.events[tuple(Key.values())]},
            update_item=lambda Key, **kw: self.events[tuple(Key.values())].update(publicado=True)))

    def save(self, Key, Body, IfNoneMatch, **kw):
        self.assertEqual(IfNoneMatch, "*")
        if Key in self.files:
            raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
        self.files[Key] = Body

    def write(self, Item, **kw):
        self.current[Item["id_solicitud"]] = Item
        self.writes.append(Item)

    def append(self, Item, **kw):
        key = Item["entidad_id"], Item["timestamp"]
        if key in self.events and "ConditionExpression" in kw:
            raise ClientError({"Error": {"Code": "ConditionalCheckFailedException"}}, "PutItem")
        self.events[key] = Item

    def query(self, KeyConditionExpression, **kw):
        expr = KeyConditionExpression.get_expression()
        if expr["operator"] == "AND":
            left, right = expr["values"]
            _, low, high = right.get_expression()["values"]
            partition = left.get_expression()["values"][1]
        else:
            partition, low, high = expr["values"][1], "", "~"
        return {"Items": [v for (p, t), v in sorted(self.events.items())
                          if p == partition and low <= t <= high]}

    def test_crud(self):
        fields = {k: self.a[k] for k in FIELDS}
        key = fields["id_solicitud"]
        for k, v in (("edad", True), ("cantidad", 4), ("fecha_solicitud", "2026-02-29"),
                     ("estado_entrega", "En preparación"), ("id_solicitud", "NAV-0")):
            request(crud, "POST /solicitudes", data={**fields, k: v}, status=400)
        self.assertEqual(request(crud, "POST /solicitudes", data=fields, status=201), self.a)
        self.assertEqual(request(crud, "GET /solicitudes/{id}", key), self.a)
        changed = request(crud, "PUT /solicitudes/{id}", key, dict(fields, edad=3))
        self.assertEqual(changed["hash"], digest(changed))
        self.assertEqual(request(crud, "GET /solicitudes", query={"q": fields["apellido"].lower(),
                         "pais": fields["pais"], "estado": fields["estado_entrega"]})["items"], [changed])
        request(crud, "DELETE /solicitudes/{id}", key)
        request(crud, "GET /solicitudes/{id}", key, status=404)

    def test_edicion_protege_imagen(self):
        from boto3.dynamodb.conditions import ConditionExpressionBuilder

        key = self.a["id_solicitud"]
        data = {k: self.a[k] for k in FIELDS}
        self.current[key] = dict(self.a, regalo="Carbon")
        request(crud, "PUT /solicitudes/{id}", key, data, status=409)
        self.assertFalse(self.writes)
        self.current[key] = self.a
        with patch.object(common.table, "put_item") as put:
            put.side_effect = ClientError({"Error": {"Code": "ConditionalCheckFailedException"}}, "PutItem")
            request(crud, "PUT /solicitudes/{id}", key, data, status=409)
            guard = put.call_args.kwargs["ConditionExpression"]
            expr = ConditionExpressionBuilder().build_expression(guard)
            self.assertTrue(set(self.a) <= set(expr.attribute_name_placeholders.values()))
            self.assertIn("attribute_not_exists", expr.condition_expression)

    def sabotage(self):
        bad = dict(self.a, regalo="Carbon")
        self.current[self.a["id_solicitud"]] = bad
        batch = {"Records": [record(1, None, self.a), record(2, None, self.b),
                             record(3, self.a, bad), record(4, self.b, None)]}
        stream.handler(batch, None)
        stream.handler(batch, None)
        self.assertEqual(len(self.files), 4)
        self.sns.publish.assert_called_once()
        result = request(reports, "GET /integridad")
        self.assertEqual((result["alterados"], result["eliminados"]), (1, 1))
        self.assertIn("regalo", result["diferencias"][self.a["id_solicitud"]])
        return json.loads(self.sns.publish.call_args.kwargs["Message"])

    def test_bulk(self):
        incident = self.sabotage()
        for field in ("restaurados", "sin_cambios"):
            res = request(recovery, "POST /restaurar-masivo", data={"desde": incident["desde"]})
            self.assertCountEqual(res[field], self.current)
        self.assertEqual(len(self.writes), 2)

    def test_individual(self):
        self.sabotage()
        key = self.a["id_solicitud"]
        events = request(reports, "GET /historial/{id}", key)
        request(recovery, "POST /restaurar/{id}", key, {"timestamp": events[0]["timestamp"]}, status=422)
        request(recovery, "POST /restaurar/{id}", key, {"timestamp": events[1]["timestamp"]})
        request(recovery, "POST /restaurar/{id}", self.b["id_solicitud"])
        self.assertEqual(request(reports, "GET /integridad")["sanos"], 2)

    def test_autoheal(self):
        incident = self.sabotage()
        notification = {"Records": [{"Sns": {"Message": json.dumps(incident)}}]}
        heal.handler(notification, None)
        heal.handler(notification, None)
        self.assertEqual(len(self.writes), 2)
        stream.handler({"Records": [record(5, dict(self.a, regalo="Carbon"), self.current[self.a["id_solicitud"]]),
                                    record(6, None, self.current[self.b["id_solicitud"]])]}, None)
        self.sns.publish.assert_called_once()
        self.assertEqual(compare(self.rows, {**self.rows, **self.current})["iguales"], 1000)

    def test_llegada_tardia_y_reintento(self):
        registros = []
        with patch.dict(os.environ, THRESHOLD="5"):
            for i, segundo in enumerate([5, 4, 3, 2, 1, 0]):
                row = self.rows[f"NAV-{i + 1:04d}"]
                cambio = record(i + 1, row, None)
                cambio["dynamodb"]["ApproximateCreationDateTime"] += segundo
                registros.append(cambio)
                stream.handler({"Records": [cambio]}, None)
            self.sns.publish.assert_called_once()
            stream.handler({"Records": registros}, None)
            self.sns.publish.assert_called_once()
            aviso = json.loads(self.sns.publish.call_args.kwargs["Message"])
            self.assertEqual(aviso["total"], 6)
            self.assertEqual(len(aviso["ids"]), 6)
            self.assertTrue(aviso["fecha"].endswith("05Z"))

    def test_aviso_repetido_tras_edicion_y_otro_borrado(self):
        incident = self.sabotage()
        message = {"Records": [{"Sns": {"Message": json.dumps(incident)}}]}
        heal.handler(message, None)
        key = self.a["id_solicitud"]
        edited = dict(self.a, regalo="Peluche")
        edited["hash"] = digest(edited)
        self.current[key] = edited
        # Aún no aparece la nueva edición en el Stream. La lectura debe protegerla.
        with self.assertRaises(RuntimeError):
            heal.handler(message, None)
        self.assertEqual(self.current[key], edited)
        restored = dict(self.a, origen="restauracion")
        stream.handler({"Records": [record(5, dict(self.a, regalo="Carbon"), restored),
                                    record(6, restored, edited)]}, None)
        heal.handler(message, None)
        self.assertEqual(self.current[key], edited)
        result = request(recovery, "POST /restaurar-masivo",
                         data={"desde": incident["desde"]}, status=207)
        self.assertIn(key, result["fallidos"])
        self.assertEqual(self.current[key], edited)
        self.current.pop(key)
        stream.handler({"Records": [record(7, edited, None)]}, None)
        heal.handler(message, None)
        self.assertNotIn(key, self.current)
        self.assertEqual(len(self.writes), 2)

    def test_autoheal_reintenta_solo_fallidos(self):
        incident = self.sabotage()
        message = {"Records": [{"Sns": {"Message": json.dumps(incident)}}]}
        def partial(Item, **kw):
            if Item["id_solicitud"] == self.b["id_solicitud"]:
                raise ClientError({"Error": {"Code": "ConditionalCheckFailedException"}}, "PutItem")
            self.write(Item)
        with patch.object(common.table, "put_item", side_effect=partial):
            with self.assertRaises(RuntimeError):
                heal.handler(message, None)
        self.assertEqual(len(self.writes), 1)
        heal.handler(message, None)
        self.assertEqual(len(self.writes), 2)
        self.assertEqual(set(self.current), set(incident["ids"]))

    def test_autoheal_respeta_ediciones_validas(self):
        edited = dict(self.a, regalo="Peluche")
        edited["hash"] = digest(edited)
        key = self.a["id_solicitud"]
        self.current[key] = edited
        stream.handler({"Records": [record(1, None, self.a), record(2, None, self.b),
                                    record(3, self.a, edited), record(4, self.b, None)]}, None)
        message = self.sns.publish.call_args.kwargs["Message"]
        heal.handler({"Records": [{"Sns": {"Message": message}}]}, None)
        self.assertEqual(self.current[key], edited)
        self.assertEqual(len(self.writes), 1)

    def test_csv(self):
        self.assertEqual(len(self.rows), 1000)
        table = dict(self.rows)
        table.pop(self.b["id_solicitud"])
        table[self.a["id_solicitud"]] = dict(self.a, nombre="X")
        table["extra"] = {}
        report = compare(self.rows, table)
        self.assertEqual([report[k] for k in ("iguales", "modificados", "eliminados", "sobrantes")],
                         [998, 1, 1, 1])

    def test_stack_cleanup(self):
        storage = self.enterContext(patch.object(cleanup, "s3"))
        self.enterContext(patch.object(cleanup.urllib.request, "urlopen"))
        self.enterContext(patch.dict(os.environ, SITE="sitio"))
        event = dict(StackId="stack", RequestId="request", LogicalResourceId="cleanup",
                     RequestType="Create", ResponseURL="https://example.invalid",
                     ResourceProperties={"Preserve": "true"})
        cleanup.handler(event, MagicMock(log_stream_name="test"))
        storage.list_object_versions.assert_not_called()
        event["RequestType"] = "Delete"
        storage.delete_objects.return_value = {}
        storage.list_object_versions.side_effect = [
            {"Versions": [{"Key": "index.html", "VersionId": "null"}]}, {}, {},
            {"DeleteMarkers": [{"Key": "history/x", "VersionId": "marker"}]}, {}]
        cleanup.handler(event, MagicMock(log_stream_name="test"))
        self.assertEqual(storage.delete_objects.call_count, 1)
        event["ResourceProperties"]["Preserve"] = "false"
        cleanup.handler(event, MagicMock(log_stream_name="test"))
        self.assertEqual(storage.delete_objects.call_args.kwargs["Bucket"], "historial")
