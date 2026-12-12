from .queries import statement
import json


def get(db,tenant,handoff):
    return statement(db,'head',tenant,handoff).fetchone()


def ack(db,tenant,handoff):
    return statement(db,'confirm',tenant,handoff).fetchone()


def new(db,tenant,key,packet,recount,revision,digest,document,station):
    packet_json = json.dumps(document,ensure_ascii=True,separators=(',',':'),sort_keys=True)
    statement(db,'insert_head',tenant,key,packet,recount,revision,digest,packet_json,station)


def confirm(db,tenant,key,revision,digest,note,station,*,overwrite=False):
    query = 'replace_confirm' if overwrite else 'insert_confirm'
    statement(db,query,tenant,key,revision,digest,note,station)
