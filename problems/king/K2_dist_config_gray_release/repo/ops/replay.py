import json
import sys
from pathlib import Path
from .local_cluster import Cluster

def replay(cluster, journal):
    replies = []
    for version, action, data in journal["commands"]:
        status, body = cluster.send(action, data, version)
        if status != 200:
            raise RuntimeError(f"{action} returned {status}: {body}")
        replies.append(body)
    return replies

if __name__ == "__main__":
    with Cluster() as cluster:
        for filename in sys.argv[1:]:
            print(replay(cluster, json.loads(Path(filename).read_text(encoding="utf-8"))))
