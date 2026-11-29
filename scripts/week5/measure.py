import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import time

from bson import json_util
from pymongo import MongoClient

RESULTS = Path("/app/results/week5")
COLLECTIONS = ("businesses", "reviews", "tips", "checkins", "users")
ANNUAL_REVIEWS = [
    {"$match": {"date": {"$gte": datetime(2012, 1, 1, tzinfo=timezone.utc),
                         "$lt": datetime(2022, 1, 1, tzinfo=timezone.utc)}}},
    {"$group": {"_id": {"$dateTrunc": {"date": "$date", "unit": "year", "timezone": "UTC"}},
                "nombre_avis": {"$sum": 1}}},
    {"$sort": {"_id": 1}},
]


def fingerprint(result):
    return hashlib.sha256(json_util.dumps(result, sort_keys=True).encode("utf-8")).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("baseline", "replication", "sharding"))
    parser.add_argument("repetitions", type=int)
    parser.add_argument("warmup", type=int)
    parser.add_argument("--business-id")
    args = parser.parse_args()
    with MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=10000) as client:
        db = client[os.environ["MONGO_DATABASE"]]
        hello = client.admin.command("hello")
        mode = "sharding" if hello.get("msg") == "isdbgrid" else (
            "replication" if hello.get("setName") == "rs0" else "baseline"
        )
        if args.mode != mode:
            raise SystemExit(f"Topologie attendue {args.mode}, connexion réelle {mode}.")
        counts = {name: db[name].count_documents({}) for name in COLLECTIONS}
        if not all(counts.values()):
            raise SystemExit("La base Yelp doit être restaurée avant le benchmark.")
        version = client.server_info()["version"]
        reviews = db.reviews
        business_id = args.business_id or reviews.find_one(
            {"business_id": {"$type": "string"}}, {"business_id": 1}, sort=[("_id", 1)]
        )["business_id"]
        query = {"business_id": business_id}

        def recent():
            total = reviews.count_documents(query)
            if total == 0:
                raise RuntimeError(f"Aucun avis pour {business_id}")
            page = list(reviews.find(query, {"_id": 1, "stars": 1, "date": 1, "text": 1})
                        .sort([("date", -1), ("_id", 1)]).limit(5))
            return total, page

        def annual():
            return list(reviews.aggregate(ANNUAL_REVIEWS))

        rows = []
        summary = {
            "mode": mode, "version": version, "business_id": business_id, "counts": counts,
            "repetitions": args.repetitions, "warmup": args.warmup,
            "review_indexes": sorted(reviews.index_information()),
            "result_sha256": {}, "latency": {},
        }
        for label, workload in (("Q4_page_1", recent), ("Q10_par_annee", annual)):
            for _ in range(args.warmup):
                workload()
            timings = []
            expected = None
            for iteration in range(1, args.repetitions + 1):
                start = time.perf_counter()
                result = workload()
                elapsed = (time.perf_counter() - start) * 1000
                digest = fingerprint(result)
                if expected is not None and expected != digest:
                    raise RuntimeError(f"Résultat instable pendant {label}.")
                expected = digest
                timings.append(elapsed)
                rows.append((mode, label, iteration, elapsed))
            summary["result_sha256"][label] = expected
            summary["latency"][label] = {
                "median_ms": statistics.median(timings),
                "p95_ms": sorted(timings)[math.ceil(0.95 * len(timings)) - 1],
            }
    outfile = RESULTS / f"benchmark_{mode}"
    with outfile.with_suffix(".csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("mode", "requete", "iteration", "latence_ms"))
        writer.writerows(rows)
    outfile.with_suffix(".json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Mesures enregistrées : {outfile.name}.csv et .json")


if __name__ == "__main__":
    main()
