from app.filing.section_map import TYPES


def verify_profile(config):
    sections = config["sections"]
    if len(sections) != len(set(sections)) or set(sections) != set(TYPES):
        raise ValueError("Invalid dossier section mapping")
    return config
