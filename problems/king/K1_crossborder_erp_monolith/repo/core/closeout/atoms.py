from dataclasses import dataclass


@dataclass(frozen=True)
class Transfer:
    source: str
    destination: str
    units: int


@dataclass(frozen=True)
class Slip:
    reference: str
    destination: str
    rate: str
    units: int
    variance: str
    transfers: tuple[Transfer, ...]
