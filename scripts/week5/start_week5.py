import argparse
import subprocess
import time

from docker_week5 import MODES, SHELL, compose

GROUPS = {
    "replication": [["mongo1", "mongo2", "mongo3"]],
    "sharding": [["config1"], *[
        [f"shard{shard}-node{node}" for node in range(1, 4)]
        for shard in (1, 2)
    ]],
}


def main():
    parser = argparse.ArgumentParser(description="Démarrer et initialiser la topologie Week 5.")
    parser.add_argument("mode", choices=MODES)
    mode = parser.parse_args().mode
    groups = GROUPS[mode]
    compose(mode, "up", "-d", "--wait", "--wait-timeout", "150",
            *(node for group in groups for node in group))
    for group in groups:
        compose(mode, "exec", "-T", group[0], *SHELL, "--file",
                "/week5/init_replica_set.js")
    if mode == "sharding":
        compose(mode, "up", "-d", "mongos")
        for attempt in range(45):
            try:
                compose(mode, "exec", "-T", "mongos", *SHELL, "--eval",
                        "quit(db.adminCommand({ping:1}).ok ? 0 : 1)",
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                break
            except subprocess.CalledProcessError:
                if attempt == 44:
                    raise
                time.sleep(2)
        compose(mode, "exec", "-T", "mongos", *SHELL, "--file", "/week5/init_sharding.js")


if __name__ == "__main__":
    main()
