"""Commandes Docker côté Windows. Aucune dépendance Python externe."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "week5"
IMAGE = "yelp-week5-pipeline:local"
DB = "yelp_tucson"
MODES = ("replication", "sharding")
REPLICA = "mongodb://mongo1:27017,mongo2:27017,mongo3:27017/?replicaSet=rs0"
ROUTER = "mongodb://mongos:27017/"
LOCAL = "mongodb://127.0.0.1:27017/?directConnection=true"
SHELL = ["mongosh", LOCAL, "--quiet", "--norc"]


def docker(*args, **kwargs):
    return subprocess.run(
        ["docker", *args], cwd=ROOT, check=True, **kwargs
    )


def compose(mode, *args, **kwargs):
    if mode not in MODES:
        raise ValueError(mode)
    return docker(
        "compose", "-p", f"yelp-week5-{mode}", "-f", f"compose.{mode}.yaml",
        *args, **kwargs,
    )


def service(mode):
    return "mongo1" if mode == "replication" else "mongos"


def uri(mode):
    return REPLICA if mode == "replication" else ROUTER


def json_reply(result):
    return json.loads(result.stdout.decode("utf-8").strip().splitlines()[-1])


def target_eval(mode, expression):
    return json_reply(compose(
        mode, "exec", "-T", service(mode), "mongosh", uri(mode), "--quiet", "--norc",
        "--eval", f"print(JSON.stringify({expression}))", stdout=subprocess.PIPE,
    ))


def inventory_expression():
    return """(() => {
        const target = db.getSiblingDB('yelp_tucson');
        return Object.fromEntries(target.getCollectionInfos({type: 'collection'})
            .sort((a,b) => a.name.localeCompare(b.name))
            .map(({name}) => {
                const collection = target.getCollection(name);
                return [name, {count: collection.countDocuments({}),
                    indexes: Object.fromEntries(collection.getIndexes()
                        .map(({name, key}) => [name, Object.entries(key)]))}];
            }));
    })()"""


def guard_target(mode):
    hello = target_eval(mode, "db.adminCommand({hello:1})")
    if mode == "replication":
        if hello.get("setName") != "rs0" or not hello.get("isWritablePrimary"):
            raise SystemExit("La cible rs0 doit avoir un Primary.")
    else:
        if hello.get("msg") != "isdbgrid":
            raise SystemExit("La cible doit être mongos.")
        key = target_eval(mode, """db.getSiblingDB('config').collections
            .findOne({_id: 'yelp_tucson.reviews'})?.key ?? null""")
        if key != {"business_id": "hashed"}:
            raise SystemExit("Initialisez la collection partitionnée avant la restauration.")
