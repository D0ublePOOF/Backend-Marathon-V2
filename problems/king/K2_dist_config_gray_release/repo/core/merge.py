from copy import deepcopy

def overlay(previous, patch):
    if not isinstance(patch, dict):
        return deepcopy(patch)
    result = deepcopy(previous) if isinstance(previous, dict) else {}
    for name, value in patch.items():
        if value is None:
            result.pop(name, None)
        else:
            result[name] = overlay(result.get(name), value)
    return result
