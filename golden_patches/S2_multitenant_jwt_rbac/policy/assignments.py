from role_sources import names
from role_dedup import unique

def assigned(member):
    return unique(names(member))
