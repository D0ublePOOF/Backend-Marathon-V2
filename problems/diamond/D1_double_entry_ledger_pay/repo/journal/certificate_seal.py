from hashlib import sha256
from certificate_frames import canonical


def seal(document):
    return sha256(canonical(document)).hexdigest()
