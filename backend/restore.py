from concurrent.futures import ThreadPoolExecutor
from botocore.exceptions import ClientError
from common import Problem, get, table, unchanged
from history import baseline, groups, latest, parse_time, valid
from model import differences, intact


def restore(key, target, observed=None):
    if not intact(target) or target["id_solicitud"] != key:
        raise Problem(422, "No hay una versión íntegra para ese punto")
    current = get(key)
    if current and not differences(target, current):
        return "sin_cambios"
    if observed is not None:
        # Puede haber otra escritura entre el último evento archivado y la lectura.
        expected = observed["nueva"]
        if (current is None) != (expected is None) or (current and differences(expected, current)):
            raise Problem(409, "La solicitud cambió después del evento archivado")
    guard = unchanged(current, target)
    table.put_item(Item=dict(target, origen="restauracion"), ConditionExpression=guard)
    return "restaurados"


def bulk(since, versions=None):
    result = {"restaurados": [], "sin_cambios": [], "fallidos": []}
    jobs = []
    pending = set(versions or {})
    for key, history in groups():
        last = history[-1]
        if versions is not None:
            if key not in versions:
                continue
            if last["timestamp"] < versions[key]:
                continue  # El escaneo aún no contiene la imagen del aviso.
            pending.discard(key)
            # La versión exacta vincula el aviso al daño. Un mensaje repetido o
            # tardío nunca debe revertir una versión nueva ni una edición íntegra.
            if (last["timestamp"] != versions[key] or last["origen"] == "restauracion"
                    or last["evento"] not in ("MODIFY", "REMOVE") or valid(last)
                    or parse_time(last["fecha"]) < since):
                result["sin_cambios"].append(key)
                continue
            target = latest(history[:-1])
        else:
            affected, target = baseline(history, since)
            if not affected:
                continue
            # Una edición posterior a una recuperación requiere revisión manual.
            if any(e["origen"] == "restauracion" and parse_time(e["fecha"]) >= since
                   for e in history):
                if (last["origen"] != "restauracion" or not target or not valid(last)
                        or differences(target, last["nueva"])):
                    result["fallidos"].append(key)
                    continue
        jobs.append((key, target, last))
    result["fallidos"].extend(sorted(pending))

    def attempt(job):
        try:
            return restore(*job), job[0]
        except (Problem, ClientError):
            return "fallidos", job[0]

    with ThreadPoolExecutor(max_workers=8) as workers:
        for status, key in workers.map(attempt, jobs):
            result[status].append(key)
    return result
