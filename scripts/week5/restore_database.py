import argparse
import hashlib
import json
from pathlib import Path

from docker_week5 import DB, MODES, RESULTS, compose, guard_target, inventory_expression, service, target_eval, uri


def verify_inventory(expected, actual, mode):
    if expected.keys() != actual.keys():
        raise SystemExit(f"Collections restaurées inattendues : {list(actual)}")
    for name, source in expected.items():
        target = actual[name]
        if source["count"] != target["count"]:
            raise SystemExit(f"Nombre de documents incorrect dans {name} : {target['count']}")
        for index, keys in source["indexes"].items():
            if target["indexes"].get(index) != keys:
                raise SystemExit(f"Index absent ou différent : {name}.{index}")
    print(f"{mode} : {sum(x['count'] for x in actual.values())} documents, index contrôlés.")


def main():
    parser = argparse.ArgumentParser(description="Restaurer Yelp dans une cible Week 5 vide.")
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("--archive", type=Path, default=RESULTS / "yelp_tucson.archive.gz")
    args = parser.parse_args()
    archive = args.archive.resolve()
    manifest = json.loads(archive.with_suffix(archive.suffix + ".json").read_text(encoding="utf-8"))
    if manifest["database"] != DB:
        raise SystemExit("Base inattendue dans le manifeste.")
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != manifest["sha256"]:
            raise SystemExit("SHA-256 incorrect pour la sauvegarde.")
        stream.seek(0)
        guard_target(args.mode)
        if any(item["count"] for item in target_eval(args.mode, inventory_expression()).values()):
            raise SystemExit("La cible contient des documents. Utilisez une cible Week 5 vide.")
        compose(args.mode, "exec", "-T", service(args.mode), "mongorestore",
                f"--uri={uri(args.mode)}", "--archive", "--gzip", f"--nsInclude={DB}.*",
                "--stopOnError", "--writeConcern={\"w\":\"majority\",\"wtimeout\":60000}",
                stdin=stream)
    verify_inventory(manifest["collections"], target_eval(args.mode, inventory_expression()), args.mode)


if __name__ == "__main__":
    main()
