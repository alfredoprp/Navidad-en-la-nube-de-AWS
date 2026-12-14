from collections import Counter
from common import Problem, get, http, pages, table, unchanged
from model import identifier, intact, validate


@http
def handler(route, key, query, data):
    if route == "GET /solicitudes":
        page, size = int(query.get("pagina", 1)), int(query.get("limite", 20))
        if page < 1 or not 1 <= size <= 100:
            raise ValueError("Página o límite inválido")
        term = query.get("q", "").strip().casefold()
        # Para las mil filas del reto, un scan permite buscar subcadenas sin índices.
        rows = sorted(pages(table.scan), key=lambda r: r["id_solicitud"])
        counts = Counter(str(r.get("estado_entrega")) for r in rows)
        countries = sorted({r["pais"] for r in rows if isinstance(r.get("pais"), str)})
        matches = [r for r in rows if (not query.get("pais") or query["pais"] == r.get("pais"))
                   and (not query.get("estado") or query["estado"] == r.get("estado_entrega"))
                   and term in " ".join(str(r.get(k, "")) for k in
                                        ("id_solicitud", "nombre", "apellido")).casefold()]
        return 200, {"items": matches[(page-1)*size:page*size], "total": len(matches),
                     "estados": counts, "paises": countries}
    if route == "POST /solicitudes":
        item = validate(data)
        table.put_item(Item=item, ConditionExpression="attribute_not_exists(id_solicitud)")
        return 201, item
    identifier(key)
    if route.startswith("PUT"):
        item = validate(dict(data, id_solicitud=data.get("id_solicitud", key)))
        if item["id_solicitud"] != key:
            raise ValueError("No se puede cambiar el ID")
        current = get(key)
        if not current:
            raise Problem(404, "Solicitud inexistente")
        if not intact(current):
            raise Problem(409, "Registro alterado. Revisa su historial antes de editar.")
        table.put_item(Item=item, ConditionExpression=unchanged(current, item))
        return 200, item
    if route.startswith("DELETE"):
        row = table.delete_item(Key={"id_solicitud": key}, ReturnValues="ALL_OLD").get("Attributes")
    else:
        row = get(key)
    if not row:
        raise Problem(404, "Solicitud inexistente")
    return 200, row
