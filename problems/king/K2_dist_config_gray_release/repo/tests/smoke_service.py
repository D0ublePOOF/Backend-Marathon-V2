import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ops.local_cluster import Cluster, ROOT
from ops.replay import replay

with Cluster() as service:
    cases = sorted((ROOT / "samples").glob("*.json"))
    for path in cases:
        sample = json.loads(path.read_text(encoding="utf-8"))
        replies = replay(service, sample)
        config = replies[-2]["values"]
        assert {key: config[key] for key in sample["published"]} == sample["published"]
        assert replies[2]["stable"] == 1 and replies[-1]["rows"], (path, replies)
    tenant = "smoke-reviews"
    assert service.send("open", {"tenant":tenant})[0] == 200
    assert service.send("publish", {"tenant":tenant,"expect":0,"request":"first","weight":10000,
                                    "salt":"summer","config":{"global":{"name":"blue"}}})[0] == 200
    code, result = service.send("flagReview", {"tenant":tenant,"target":1,"subject":"client",
                                "environment":"lab","application":"desk",
                                "queries":[{"id":"first","path":"/name","kind":"string","fallback":"grey"}]})
    assert code == 200 and result["results"] == [{"id":"first","reason":"VALUE","value":"blue"}]
print(f"SHISHAN_TEST_RESULT: passed={len(cases) + 1} failed=0 total={len(cases) + 1}")
