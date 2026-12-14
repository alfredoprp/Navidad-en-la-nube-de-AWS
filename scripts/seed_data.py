from tools_local import connect, original, parser, scan


def main():
    args = parser("Carga inicial. Conserva las solicitudes ya existentes.").parse_args()
    rows = original(args.csv)
    table = connect(args)
    existing = {r["id_solicitud"] for r in scan(table)}
    missing = rows.keys() - existing
    with table.batch_writer() as batch:
        for key in sorted(missing):
            batch.put_item(Item=rows[key])
    print(f"Cargadas: {len(missing)}. Ya existentes: {len(rows)-len(missing)}.")


if __name__ == "__main__":
    main()
