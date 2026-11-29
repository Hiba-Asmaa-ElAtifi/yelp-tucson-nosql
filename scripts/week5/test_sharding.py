import json
import os
from pathlib import Path

from pymongo import MongoClient


def shard_names(document):
    if isinstance(document, dict):
        if "shardName" in document:
            yield document["shardName"]
        for value in document.values():
            yield from shard_names(value)
    elif isinstance(document, list):
        for entry in document:
            yield from shard_names(entry)


def main():
    with MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=10000) as client:
        database = client[os.environ["MONGO_DATABASE"]]
        namespace = f"{database.name}.reviews"
        if client.admin.command("hello").get("msg") != "isdbgrid":
            raise SystemExit("Connexion mongos requise.")
        key = client.config.collections.find_one({"_id": namespace})
        if not key or key.get("key") != {"business_id": "hashed"}:
            raise SystemExit("Clé de partitionnement inattendue.")
        stats = next(client.admin.aggregate([
            {"$shardedDataDistribution": {}}, {"$match": {"ns": namespace}},
        ]), {})
        counts = {shard["shardName"]: shard["numOwnedDocuments"] for shard in stats.get("shards", [])}
        total = database.reviews.count_documents({})
        if set(counts) != {"shard1", "shard2"} or min(counts.values()) <= 0 or sum(counts.values()) != total:
            raise SystemExit(f"Distribution incomplète ou migration en cours : {counts}, total {total}.")
        business_id = database.reviews.find_one({}, {"business_id": 1})["business_id"]
        explained = database.command("explain", {
            "find": "reviews", "filter": {"business_id": business_id},
            "sort": {"date": -1, "_id": 1}, "limit": 5,
        }, verbosity="queryPlanner")
        routed = sorted(set(shard_names(explained["queryPlanner"]["winningPlan"])))
        if len(routed) != 1 or routed[0] not in counts:
            raise SystemExit(f"Q4 devrait cibler un shard : {routed}")
        result = {"documents": counts, "total": total, "business_id": business_id, "shards_q4": routed}
        out = Path("/app/results/week5/sharding.json")
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
