import os
import time
from uuid import uuid4

from pymongo import MongoClient, ReadPreference
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern


def main():
    with MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=10000) as client:
        status = client.admin.command("replSetGetStatus")
        roles = sorted(member["stateStr"] for member in status["members"] if member["health"] == 1)
        if status["set"] != "rs0" or roles != ["PRIMARY", "SECONDARY", "SECONDARY"]:
            raise SystemExit(f"Topologie rs0 inattendue : {roles}")
        checks = client.yelp_week5_checks.replication.with_options(
            write_concern=WriteConcern("majority", wtimeout=15000)
        )
        marker = uuid4().hex
        try:
            checks.insert_one({"_id": marker, "message": "week5"})
            for member in status["members"]:
                if member["stateStr"] != "SECONDARY":
                    continue
                with MongoClient(member["name"], directConnection=True,
                                 read_preference=ReadPreference.SECONDARY,
                                 serverSelectionTimeoutMS=5000) as secondary:
                    copy = secondary.yelp_week5_checks.replication.with_options(
                        read_concern=ReadConcern("majority")
                    )
                    for _ in range(30):
                        if copy.find_one({"_id": marker}) == {"_id": marker, "message": "week5"}:
                            print(f"Copie vérifiée sur {member['name']}")
                            break
                        time.sleep(1)
                    else:
                        raise SystemExit(f"Marqueur absent sur {member['name']}")
        finally:
            checks.delete_one({"_id": marker})


if __name__ == "__main__":
    main()
