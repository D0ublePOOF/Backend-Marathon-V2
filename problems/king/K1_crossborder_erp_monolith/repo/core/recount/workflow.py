from .approve import approve
from .audit import events
from .output import view
from .scope import identity
from .stage import stage


def dispatch(db,engine,action,body,revision):
    key = identity(body)
    if action == 'recount-stage':
        return stage(db,engine,key,body,revision)
    if action == 'recount-approve':
        return approve(db,key,body,revision)
    output = view(db,key)
    if action == 'recount-audit':
        return {'packet':output['packet'],'recount':output['recount'],'events':events(db,key)}
    return output
