from .queries import submit
from ..closeout.station import station


def save(db, body, revision, variance, signature):
    submit(db, "insert_head", body["tenant"], body["closeout"], body["recovery"], revision, revision + 1,
           body["reason"], variance, signature, station(body))
