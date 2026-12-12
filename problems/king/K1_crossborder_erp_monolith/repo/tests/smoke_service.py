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
        report = replay(service, sample)
        assert len(report["rows"]) == sample["expected_postings"], (path, report)
        assert report["columns"] == ["doc", "kind", "amount"]
    tenant = "smoke-freight"
    assert service.send("open", {"tenant":tenant,"stock":{"E":1}})[0] == 200
    assert service.send("sale", {"tenant":tenant,"order":"A","units":1,"unit_minor":"2","rate":"1"})[0] == 200
    code, quote = service.send("freight-quote", {"tenant":tenant,"order":"A","basis":"shipped",
                                "charges":[{"code":"handling","minor":"6","rate":"1"}]})
    assert code == 200 and quote["lines"] == [{"warehouse":"E","units":1,"minor":"6"}]
print(f"SHISHAN_TEST_RESULT: passed={len(cases) + 1} failed=0 total={len(cases) + 1}")
