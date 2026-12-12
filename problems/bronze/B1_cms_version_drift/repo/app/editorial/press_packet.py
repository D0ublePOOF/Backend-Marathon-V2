from collections.abc import Mapping


def story_ids(packet, field):
    if packet is None:
        return []
    if not isinstance(packet, Mapping):
        raise ValueError("invalid_handover")
    ids = packet.get(field)
    if ids is None:
        return []
    if not isinstance(ids, list):
        raise ValueError(f"{field}_must_be_list")
    try:
        return [int(value) for value in ids]
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("invalid_article_id") from exc
