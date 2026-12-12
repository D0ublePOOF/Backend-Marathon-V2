from app.filing.section_map import TYPES
from app.filing.section_views import for_export


def sectioned(payload, profile):
    result = {"serial": payload["serial"], "format": profile["format"]}
    for item in profile["sections"]:
        result[TYPES[item]] = for_export(item, payload[item])
    return result
