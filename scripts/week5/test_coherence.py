"""Vérifie les écritures existantes dans une base de test temporaire."""
import math
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from pymongo import MongoClient

LAUNCHER = Path(__file__).with_name("run_query.py")


def run_query(number, database, lines):
    result = subprocess.run(
        [sys.executable, str(LAUNCHER), str(number)], input=lines,
        encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env={**os.environ, "MONGO_DATABASE": database}, timeout=45,
    )
    print(result.stdout)
    result.check_returncode()
    return result.stdout


def ensure(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    with MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=10000) as client:
        hello = client.admin.command("hello")
        ensure(hello.get("msg") == "isdbgrid" or hello.get("setName") == "rs0", "Cible Week 5 requise.")
        sample = client[f"yelp_week5_test_{uuid4().hex[:12]}"]
        historical = {"stars": 3.0, "review_count": 20, "source_stars": 3.0, "source_review_count": 20}
        try:
            if hello.get("msg") == "isdbgrid":
                client.admin.command("shardCollection", f"{sample.name}.reviews",
                                     key={"business_id": "hashed"})
            sample.businesses.insert_one({"_id": "test-business", "name": "Commerce test", **historical})
            sample.users.insert_many([
                {"_id": "TEST_USER_WEEK3_Q5", "test_data": True},
                {"_id": "TEST_USER_WEEK3_Q7", "test_data": True},
            ])
            sample.reviews.insert_one({"_id": "initial", "business_id": "test-business", "stars": 2})
            run_query(5, sample.name, "test-business\n4\nAvis Week 5\no\n")
            business = sample.businesses.find_one({"_id": "test-business"})
            ensure(sample.reviews.count_documents({"business_id": "test-business"}) == 2, "Q5 : avis absent.")
            ensure(business.get("computed_review_count") == 2
                   and math.isclose(business.get("computed_average_stars", 0), 3), "Q5 : agrégats incorrects.")
            ensure(all(business.get(key) == value for key, value in historical.items()),
                   "Q5 : valeurs historiques modifiées.")
            output = run_query(6, sample.name, "test-business\n")
            ensure("Statistiques synchronisées." in output, "Q6 : statistiques incohérentes.")
            run_query(7, sample.name, "2\ntest-business\nConseil Week 5\noui\n3\n")
            ensure(sample.tips.count_documents({
                "business_id": "test-business", "user_id": "TEST_USER_WEEK3_Q7",
                "text": "Conseil Week 5",
            }) == 1, "Q7 : tip absent ou référence incorrecte.")
            for _ in range(2):
                run_query(8, sample.name, "test-business\noui\n")
            checkin = sample.checkins.find_one({"_id": "test-business"})
            ensure(checkin and checkin["checkin_count"] == len(checkin["dates"]) == 2,
                   "Q8 : compteur ou dates incorrects.")
            print("PASS — Q5, Q6, Q7 et Q8")
        finally:
            client.drop_database(sample.name)


if __name__ == "__main__":
    main()
