def validate_form(required, fields):
    if not isinstance(fields, dict):
        raise ValueError("Expected a form object")
    for name in required:
        value = fields.get(name)
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValueError("Missing required field: " + name)
    return fields
