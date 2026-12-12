from app import create_app


def test_smoke_create_and_fetch(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "cms.db")})
    client = app.test_client()
    r = client.post("/api/articles", json={"title": "Hello Legacy CMS", "body": "Initial draft", "tags": ["news"]})
    assert r.status_code == 201
    art = r.get_json()
    assert art["slug"] == "hello-legacy-cms"
    assert art["version"] == 1
    r2 = client.get(f"/api/articles/{art['id']}")
    assert r2.status_code == 200
    assert r2.get_json()["title"] == "Hello Legacy CMS"
