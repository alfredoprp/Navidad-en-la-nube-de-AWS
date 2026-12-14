import json
from tools_local import connect, original, parser, scan
from model import differences


def compare(expected, actual):
    changed = {}
    common = expected.keys() & actual.keys()
    for key in sorted(common):
        diff = differences(expected[key], actual[key])
        if diff:
            changed[key] = diff
    return {"iguales": len(common)-len(changed), "modificados": len(changed),
            "eliminados": len(expected.keys()-actual.keys()),
            "sobrantes": len(actual.keys()-expected.keys()), "diferencias": changed,
            "ids_eliminados": sorted(expected.keys()-actual.keys()),
            "ids_sobrantes": sorted(actual.keys()-expected.keys())}


def main():
    args = parser("Compara campos y hash con el CSV oficial. Salida 1 si hay diferencias.").parse_args()
    report = compare(original(args.csv), {r["id_solicitud"]: r for r in scan(connect(args))})
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return int(any(report[k] for k in ("modificados", "eliminados", "sobrantes")))


if __name__ == "__main__":
    raise SystemExit(main())
