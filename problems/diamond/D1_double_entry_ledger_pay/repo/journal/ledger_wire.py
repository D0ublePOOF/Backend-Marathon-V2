from errors import Rejected

def position(value):
    if type(value) is not int or not 0 <= value < 1 << 63:
        raise Rejected("INVALID")
    return value
