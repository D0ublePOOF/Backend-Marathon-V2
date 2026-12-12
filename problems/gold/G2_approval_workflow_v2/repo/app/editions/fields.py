def field_delta(previous, current):
    before, after = set(previous), set(current)
    return {"added": [key for key in current if key not in before],
            "removed": [key for key in previous if key not in after]}
