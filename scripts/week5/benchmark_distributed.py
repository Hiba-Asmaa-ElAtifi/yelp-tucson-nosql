import argparse
import json

from docker_week5 import DB, IMAGE, LOCAL, MODES, RESULTS, compose, docker

WORKLOADS = ("baseline", *MODES)


def read_run(mode):
    return json.loads((RESULTS / f"benchmark_{mode}.json").read_text(encoding="utf-8"))


def compare():
    runs = [read_run(mode) for mode in WORKLOADS]
    baseline = runs[0]
    for run in runs[1:]:
        for field in ("business_id", "repetitions", "warmup", "result_sha256", "counts", "version"):
            if run[field] != baseline[field]:
                raise SystemExit(f"Comparaison invalide : {run['mode']} et baseline diffèrent pour {field}.")
    print(f"{'Topologie':<14} {'Charge':<18} {'Médiane (ms)':>14} {'P95 (ms)':>10}")
    for run in runs:
        for workload, metrics in run["latency"].items():
            print(f"{run['mode']:<14} {workload:<18} {metrics['median_ms']:>14.2f} {metrics['p95_ms']:>10.2f}")


def main():
    parser = argparse.ArgumentParser(description="Mesurer Q4 et Q10 sur le même instantané Yelp.")
    parser.add_argument("mode", choices=(*WORKLOADS, "compare"))
    parser.add_argument("--source", default="yelp-tucson-mongodb")
    parser.add_argument("--business-id")
    parser.add_argument("--repetitions", type=int, default=15)
    parser.add_argument("--warmup", type=int, default=3)
    args = parser.parse_args()
    if args.mode == "compare":
        compare()
        return
    if args.repetitions < 1 or args.warmup < 0:
        parser.error("Le nombre de répétitions doit être positif et le préchauffage positif ou nul.")
    business = args.business_id
    if args.mode != "baseline" and business is None:
        business = read_run("baseline")["business_id"]
    command = ["python", "scripts/week5/measure.py", args.mode, str(args.repetitions), str(args.warmup)]
    if business is not None:
        command += ["--business-id", business]
    if args.mode == "baseline":
        RESULTS.mkdir(parents=True, exist_ok=True)
        docker("run", "--rm", "--network", f"container:{args.source}",
               "--mount", f"type=bind,src={RESULTS},dst=/app/results/week5",
               "-e", f"MONGO_URI={LOCAL}", "-e", f"MONGO_DATABASE={DB}", IMAGE, *command)
    else:
        compose(args.mode, "run", "--rm", "-T", "pipeline", *command)


if __name__ == "__main__":
    main()
