import hashlib
from app.filing.portable_json import freeze
from app.filing.digest_spec import imprint_spec


def receipt(packet):
    imprint = imprint_spec()
    return hashlib.new(imprint["digest"], freeze(packet)).hexdigest()
