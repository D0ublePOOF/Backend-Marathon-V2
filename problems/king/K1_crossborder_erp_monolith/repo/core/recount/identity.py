import json


def identity(revision, observed):
    return json.dumps([revision, sorted(observed.items())], ensure_ascii=True, separators=(',', ':'))
