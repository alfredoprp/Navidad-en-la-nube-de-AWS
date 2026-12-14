from common import Problem, http
from history import latest, parse_time, versions
from model import identifier
from restore import bulk, restore


@http
def handler(route, key, query, data):
    if key:
        history = versions(identifier(key))
        if not history:
            raise Problem(404, "Sin historial")
        stamp = data.get("timestamp", data.get("version"))
        if stamp is not None:
            if not isinstance(stamp, str):
                raise ValueError("Versión inválida")
            if "#" in stamp:
                history = [e for e in history if e["timestamp"] == stamp]
            else:
                cutoff = parse_time(stamp)
                history = [e for e in history if parse_time(e["fecha"]) <= cutoff]
        return 200, {"resultado": restore(key, latest(history))}
    result = bulk(parse_time(data.get("desde")))
    return (207 if result["fallidos"] else 200), result
