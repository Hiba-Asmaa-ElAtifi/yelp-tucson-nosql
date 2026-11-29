"""Réutilise les requêtes des semaines 1–4 avec la connexion Week 5."""
import argparse
import importlib.util
import os
from pathlib import Path
import runpy

QUERY_DIR = Path(__file__).resolve().parents[2] / "src" / "queries"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("number", type=int, choices=range(1, 13), metavar="NUMERO")
    args = parser.parse_args()
    path, = QUERY_DIR.glob(f"q{args.number}_*.py")
    if args.number <= 6:
        runpy.run_path(str(path), run_name="__main__")
        return
    spec = importlib.util.spec_from_file_location("yelp_query", path)
    query = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(query)
    query.MONGO_URI = os.environ["MONGO_URI"]
    query.DB_NAME = os.environ["MONGO_DATABASE"]
    query.main()


if __name__ == "__main__":
    main()
