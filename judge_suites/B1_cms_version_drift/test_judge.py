import random
import pytest

from app import create_app
from race import burst


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "desk.sqlite")})


def new(app, title="Evening Edition", body="Copy", tags=()):
    reply = app.test_client().post("/api/articles", json=dict(title=title, body=body, tags=tags))
    assert reply.status_code == 201
    return reply.json


def history(client, ident):
    return [(r["version"], r["status"]) for r in
            client.get(f"/api/articles/{ident}/revisions").json["revisions"]]


def test_evening_edit_to_press(app):
    client = app.test_client()
    aid = new(app)["id"]
    client.put(f"/api/articles/{aid}", json={"body": "Late copy"})
    client.post(f"/api/articles/{aid}/publish")
    assert history(client, aid) == [(1, "draft"), (2, "draft"), (3, "published")]


def test_blank_handover_keeps_draft(app):
    client = app.test_client()
    for blank in ["", "\t", "\u2002\n"]:
        aid = new(app, title=f"Copy {ord(blank[0]) if blank else 0}", body=blank)["id"]
        reply = client.post(f"/api/articles/{aid}/publish")
        assert (reply.status_code, history(client, aid)) == (400, [(1, "draft")])
        assert client.put(f"/api/articles/{aid}", json={"body": "ready"}).status_code == 200


def test_corrected_held_copy_reenters_the_same_cross_desk_packet(app):
    api = app.test_client()
    ready = new(app, "Sports")["id"]
    held = new(app, "Culture", body="  ")["id"]
    later = new(app, "News")["id"]
    packet = [ready, held, 9999, later, ready, held]
    desk = api.post("/api/admin/batch-publish", json={"article_ids": packet})
    assert desk.json == {"published": [ready, later], "skipped": [
        {"id": held, "reason": "incomplete_copy"}, {"id": 9999, "reason": "not_found"}]}
    first_history = history(api, ready)
    assert history(api, held) == [(1, "draft")]
    assert api.put(f"/api/articles/{held}", json={"body": "Corrected copy"}).status_code == 200
    wire = api.post("/press/v1/handover", json={"stories": packet})
    assert wire.json == {"accepted": [ready, held, later], "held": [{"id": 9999, "reason": "not_found"}]}
    assert history(api, ready) == first_history
    assert [state for _, state in history(api, held)] == ["draft", "draft", "published"]


def test_press_section_refreshes_after_withdrawal_without_leaking_the_other_section(app):
    api = app.test_client()
    city = new(app, "Morning", tags=["city"])["id"]
    arts = new(app, "Review", tags=["arts"])["id"]
    api.post("/api/admin/batch-publish", json={"article_ids": [arts, city]})

    def titles(section):
        return [row["title"] for row in api.get("/press/v1/edition", query_string={"section": section}).json]

    assert titles("city") == ["Morning"]
    assert titles(" city ") == ["Morning"]
    assert api.post(f"/api/articles/{city}/unpublish").status_code == 200
    assert titles(" city ") == [] and titles("arts") == ["Review"]
    assert api.put(f"/api/articles/{city}", json={"tags": ["arts"]}).status_code == 200
    assert api.post("/press/v1/handover", json={"stories": [city]}).json["accepted"] == [city]
    assert titles("city") == [] and titles(" arts ") == ["Morning", "Review"]


def test_reader_address_reuse_keeps_the_published_owner(app):
    client = app.test_client()
    names = ["North", "市场", "Desk"]
    rng = random.Random(1842)
    counts = {}
    for _ in range(36):
        name = rng.choice(names)
        counts[name] = n = counts.get(name, 0) + 1
        slug = name.lower() if n == 1 else f"{name.lower()}-{n}"
        assert new(app, name)["slug"] == slug
    a, b, c = [new(app, name)["id"] for name in ("World", "World", "Weather")]
    client.put(f"/api/articles/{a}", json={"title": "Foreign"})
    assert client.put(f"/api/articles/{c}", json={"title": "WORLD"}).json["slug"] == "world"
    assert client.put(f"/api/articles/{b}", json={"title": "WORLD!"}).json["slug"] == "world-2"
    assert [client.get("/api/articles/by-slug/" + key).json["id"] for key in ("world", "world-2", "foreign")] == [c, b, a]


def test_revision_approval_survives_edit_before_release(app):
    client = app.test_client()
    aid = new(app)["id"]
    client.put(f"/api/articles/{aid}", json={"body": "Revised after sign-off"})
    path = f"/api/articles/{aid}/publish"
    for invalid in [True, "1", 0, -2, None, 1.5]:
        rejected = client.post(path, json={"approved_version": invalid})
        assert (rejected.status_code, rejected.json) == (400, {"error": "invalid_approval"})
    stale = client.post(path, json={"approved_version": 1})
    assert (stale.status_code, stale.json) == (409, {"error": "stale_approval", "current_version": 2})
    assert history(client, aid) == [(1, "draft"), (2, "draft")]
    approved = client.post(path, json={"approved_version": 2})
    assert (approved.status_code, approved.json["version"]) == (200, 3)


def reprint(client, story, version):
    response = client.get(f"/press/v1/copy/{story}/{version}")
    return response.status_code, response.json


def test_reprint_reproduces_the_selected_body_after_two_editions(app):
    client = app.test_client()
    story = new(app, title="Morning", body="Original")["id"]
    client.post(f"/api/articles/{story}/publish")
    client.post(f"/api/articles/{story}/unpublish")
    assert reprint(client, story, 2) == (200, {"story": story, "version": 2, "title": "Morning", "body": "Original"})
    client.put(f"/api/articles/{story}", json={"title": "Evening", "body": "Correction"})
    client.post(f"/api/articles/{story}/publish")
    assert reprint(client, story, 5) == (200, {"story": story, "version": 5, "title": "Evening", "body": "Correction"})
    assert reprint(client, story, 2) == (200, {"story": story, "version": 2, "title": "Morning", "body": "Original"})


def test_desk_distinguishes_a_draft_from_an_unknown_issue(app):
    client = app.test_client()
    first = new(app, title="First")["id"]
    second = new(app, title="Second")["id"]
    client.post(f"/api/articles/{first}/publish")
    assert reprint(client, second, 1) == (409, {"error": "not_printed"})
    assert reprint(client, second, 2) == (404, {"error": "no_copy"})
    assert reprint(client, first + second + 99, 2) == (404, {"error": "no_copy"})
    assert history(client, second) == [(1, "draft")]
