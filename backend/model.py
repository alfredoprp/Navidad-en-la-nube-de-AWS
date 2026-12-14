"""Modelo compartido por la API, el historial y las herramientas locales."""
import hashlib
import json
import re
from datetime import date
from decimal import Decimal

FIELDS = "id_solicitud nombre apellido edad pais ciudad regalo cantidad fecha_solicitud estado_entrega".split()
STATES = ["Pendiente", "En preparacion", "Listo para envio", "Enviado", "Entregado"]


def plain(value):
    if isinstance(value, Decimal):
        return int(value) if value == int(value) else float(value)
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def digest(row):
    content = {k: v for k, v in row.items() if k not in ("hash", "origen")}
    data = json.dumps(plain(content), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


def identifier(key):
    if not isinstance(key, str) or not re.fullmatch(r"NAV-[0-9]{4}", key) or key == "NAV-0000":
        raise ValueError("ID inválido (NAV-0001 a NAV-9999)")
    return key


def validate(row):
    if not isinstance(row, dict) or set(row) != set(FIELDS):
        raise ValueError("Se requieren exactamente los diez campos de la solicitud")
    identifier(row["id_solicitud"])
    for key, value in row.items():
        if key in ("edad", "cantidad"):
            if type(value) is not int or not 1 <= value <= (17 if key == "edad" else 3):
                raise ValueError(f"{key} fuera de rango")
        elif not isinstance(value, str) or not value.strip() or len(value) > 120:
            raise ValueError(f"{key} inválido")
    if row["estado_entrega"] not in STATES:
        raise ValueError("Estado inválido")
    stamp = row["fecha_solicitud"]
    if date.fromisoformat(stamp).isoformat() != stamp:
        raise ValueError("Use YYYY-MM-DD")
    return dict(row, hash=digest(row))


def intact(row):
    try:
        return bool(row) and validate({k: v for k, v in row.items()
                                      if k not in ("hash", "origen")})["hash"] == row.get("hash")
    except (TypeError, ValueError):
        return False


def differences(expected, actual):
    return {k: {"esperado": expected.get(k), "actual": actual.get(k)}
            for k in sorted((expected.keys() | actual.keys()) - {"origen"})
            if k not in expected or k not in actual or expected[k] != actual[k]
            or type(expected[k]) != type(actual[k])}
