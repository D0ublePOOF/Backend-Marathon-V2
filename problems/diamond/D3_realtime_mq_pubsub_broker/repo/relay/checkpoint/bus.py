from .capture import capture
from .compare import compare
from .paging import list_marks,page
from .store import header

HANDLERS = {"captureCheckpoint":capture, "readCheckpoint":header, "pageCheckpoint":page,
            "compareCheckpoints":compare, "listCheckpoints":list_marks}
