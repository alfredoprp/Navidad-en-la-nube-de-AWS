import random
from datetime import datetime, timezone
from tools_local import connect, parser, scan


def main():
    cli = parser("Sabotaje directo en DynamoDB. Usar solo en el stack del reto.", False)
    cli.add_argument("--modo", choices=["modificar", "eliminar", "ambos"], required=True)
    cli.add_argument("--cantidad", type=int, required=True, help="Total de IDs distintos")
    cli.add_argument("--semilla", type=int, help="Permite repetir la selección")
    args = cli.parse_args()
    table = connect(args)
    keys = sorted(r["id_solicitud"] for r in scan(table))
    minimum = 2 if args.modo == "ambos" else 1
    if not minimum <= args.cantidad <= len(keys):
        cli.error(f"Cantidad permitida: {minimum} a {len(keys)}")
    print("desde", datetime.now(timezone.utc).isoformat(timespec="seconds"), flush=True)
    for index, key in enumerate(random.Random(args.semilla).sample(keys, args.cantidad)):
        params = {"Key": {"id_solicitud": key}, "ConditionExpression": "attribute_exists(id_solicitud)"}
        if args.modo == "eliminar" or (args.modo == "ambos" and index % 2):
            table.delete_item(**params)
            print("eliminado", key)
        else:
            table.update_item(**params, UpdateExpression="SET regalo = :v",
                              ExpressionAttributeValues={":v": "Carbon del Grinch"})
            print("modificado", key)


if __name__ == "__main__":
    main()
