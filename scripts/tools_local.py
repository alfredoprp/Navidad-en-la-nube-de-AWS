import argparse
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from model import plain, validate


def parser(description, csv_file=True):
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("--region", default="us-east-1")
    cli.add_argument("--tabla", default="Solicitudes")
    if csv_file:
        cli.add_argument("--csv", type=Path, default=ROOT / "data/dataset_navidad_2026.csv")
    return cli


def original(path):
    records = {}
    with path.open(encoding="ascii", newline="") as source:
        for row in csv.DictReader(source):
            key = row["id_solicitud"]
            if key in records:
                raise ValueError("ID repetido: " + key)
            for field in ("edad", "cantidad"):
                row[field] = int(row[field])
            records[key] = validate(row)
    return records


def connect(args):
    import boto3
    return boto3.resource("dynamodb", region_name=args.region).Table(args.tabla)


def scan(table):
    params = {"ConsistentRead": True}
    while True:
        page = table.scan(**params)
        for row in page["Items"]:
            yield plain(row)
        if not page.get("LastEvaluatedKey"):
            break
        params["ExclusiveStartKey"] = page["LastEvaluatedKey"]
