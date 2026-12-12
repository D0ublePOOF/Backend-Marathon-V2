from . import store


def same_envelope(db, seq, command):
    metadata = store.envelope(db, seq)
    colored = "color" in command
    if metadata is None:
        return not colored
    return (colored and metadata["color"] == command["color"]
            and metadata["release_at"] == command["release"])
