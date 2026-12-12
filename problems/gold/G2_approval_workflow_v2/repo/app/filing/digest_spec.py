from app.assets import catalog


def imprint_spec():
    spec = catalog("imprint")
    if spec != {"digest": "sha256", "encoding": "ascii", "format": "canonical-json"}:
        raise ValueError("Unsupported archive imprint")
    return spec
