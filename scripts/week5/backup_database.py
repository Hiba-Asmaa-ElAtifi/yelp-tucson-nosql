import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile

from docker_week5 import DB, LOCAL, RESULTS, SHELL, docker, inventory_expression, json_reply


def source_eval(source, expression):
    return json_reply(docker(
        "exec", source, *SHELL, "--eval", f"print(JSON.stringify({expression}))",
        stdout=subprocess.PIPE,
    ))


def main():
    parser = argparse.ArgumentParser(description="Sauvegarder Yelp à partir du MongoDB source.")
    parser.add_argument("--source", default="yelp-tucson-mongodb")
    parser.add_argument("--archive", type=Path, default=RESULTS / "yelp_tucson.archive.gz")
    args = parser.parse_args()
    archive = args.archive.resolve()
    manifest = archive.with_suffix(archive.suffix + ".json")
    if archive.exists() or manifest.exists():
        raise SystemExit("Une sauvegarde existe à ce chemin. Choisissez un nouveau --archive.")
    hello = source_eval(args.source, "db.adminCommand({hello:1})")
    if hello.get("setName") or hello.get("msg") == "isdbgrid":
        raise SystemExit("La sauvegarde attend l'instance standalone des semaines 1–4.")

    inventory = source_eval(args.source, inventory_expression())
    required = {"businesses", "reviews", "users", "tips", "checkins"}
    if not required.issubset(inventory) or any(not inventory[name]["count"] for name in required):
        raise SystemExit("Les cinq collections Yelp doivent être présentes et peuplées.")
    archive.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=archive.parent, delete=False)
    temporary = Path(temp.name)
    try:
        with temp:
            docker("exec", args.source, "mongodump", f"--uri={LOCAL}", f"--db={DB}",
                   "--archive", "--gzip", stdout=temp)
        if source_eval(args.source, inventory_expression()) != inventory:
            raise SystemExit("La source a changé pendant la sauvegarde. Arrêtez les écritures.")
        with temporary.open("rb") as stream:
            checksum = hashlib.file_digest(stream, "sha256").hexdigest()
        temporary.rename(archive)
        with manifest.open("x", encoding="utf-8") as stream:
            json.dump({"database": DB, "sha256": checksum, "collections": inventory},
                      stream, indent=2)
            stream.write("\n")
        print(f"Sauvegarde et inventaire disponibles dans {archive.parent}")
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
