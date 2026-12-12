import json
from pricing import REGISTER


def perform(frame):
    payload = json.dumps(frame, separators=(',',':'))
    return REGISTER.calendar(payload)
