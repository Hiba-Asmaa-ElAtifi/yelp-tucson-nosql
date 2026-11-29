import json
import subprocess
import time
from uuid import uuid4

from docker_week5 import REPLICA, compose, json_reply

MODE = "replication"
NODES = {"mongo1", "mongo2", "mongo3"}


def evaluate(node, expression):
    return json_reply(compose(
        MODE, "exec", "-T", node, "mongosh", REPLICA, "--quiet", "--norc",
        "--eval", f"print(JSON.stringify({expression}))",
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ))


def primary(node):
    result = evaluate(node, "db.adminCommand({hello:1})")
    name = result.get("me", "").split(":")[0]
    if name in NODES and result.get("setName") == "rs0" and result.get("isWritablePrimary"):
        return name
    raise RuntimeError(f"Primary rs0 introuvable : {result}")


def wait_until(probe, seconds=90):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            value = probe()
            if value:
                return value
        except (RuntimeError, subprocess.CalledProcessError):
            pass
        time.sleep(1)
    raise RuntimeError("Le replica set n'a pas retrouvé l'état attendu à temps.")


def main():
    old = primary("mongo1")
    survivor = sorted(NODES - {old})[0]
    marker = json.dumps(uuid4().hex)
    collection = "db.getSiblingDB('yelp_week5_checks').failover"
    write = "{writeConcern:{w:'majority',wtimeout:15000}}"
    evaluate(survivor, f"{collection}.insertOne({{_id:{marker}, phase:'avant'}}, {write})")
    try:
        started = time.monotonic()
        compose(MODE, "stop", old)
        new = wait_until(lambda: primary(survivor))
        if new == old:
            raise RuntimeError("Le nouveau Primary doit être un membre survivant.")
        document = evaluate(survivor, f"{collection}.findOne({{_id:{marker}}})")
        if document is None or document.get("phase") != "avant":
            raise RuntimeError("Écriture acquittée avant la panne introuvable.")
        updated = evaluate(survivor, f"{collection}.updateOne({{_id:{marker}}}, "
                           f"{{$set:{{phase:'après'}}}}, {write})")
        if updated["modifiedCount"] != 1:
            raise RuntimeError("Écriture après élection non appliquée.")
        print(f"Basculement de {old} vers {new} en {time.monotonic() - started:.2f} s "
              "(arrêt, élection et vérifications compris).")
    finally:
        compose(MODE, "start", old)
        wait_until(lambda: evaluate(survivor, """db.adminCommand({replSetGetStatus:1}).members
            .every(m => m.health === 1 && ['PRIMARY','SECONDARY'].includes(m.stateStr))"""))
        evaluate(survivor, f"{collection}.deleteOne({{_id:{marker}}}, {write})")


if __name__ == "__main__":
    main()
