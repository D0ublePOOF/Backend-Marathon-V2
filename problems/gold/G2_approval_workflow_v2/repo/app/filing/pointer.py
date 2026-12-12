def resolve(root, path):
    value = root
    for component in str(path).strip("/").split("/"):
        if isinstance(value, dict):
            value = value.get(component)
        elif isinstance(value, list) and component.isascii() and component.isdigit():
            index = int(component)
            value = value[index] if index < len(value) else None
        else:
            return None
    return value
