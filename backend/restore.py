from concurrent.futures import ThreadPoolExecutor
from botocore.exceptions import ClientError
from common import Problem, get, table, unchanged
from history import baseline, groups, latest
from model import differences, intact


def restore(key, target):
    if not intact(target) or target["id_solicitud"] != key:
        raise Problem(422, "No hay una versión íntegra para ese punto")
    current = get(key)
    if current and not differences(target, current):
        return "sin_cambios"
    guard = unchanged(current, target)
    table.put_item(Item=dict(target, origen="restauracion"), ConditionExpression=guard)
    return "restaurados"


def bulk(since, keys=None):
    jobs = []
    for key, history in groups():
        if keys is None or key in keys:
            affected, target = baseline(history, since)
            if affected:
                jobs.append((key, target))

    def attempt(job):
        try:
            return restore(*job), job[0]
        except (Problem, ClientError):
            return "fallidos", job[0]

    result = {"restaurados": [], "sin_cambios": [], "fallidos": []}
    with ThreadPoolExecutor(max_workers=8) as workers:
        for status, key in workers.map(attempt, jobs):
            result[status].append(key)
    return result
