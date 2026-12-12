from dataclasses import dataclass


@dataclass(frozen=True)
class Difference:
    name: str
    expected: int | None
    observed: int | None
    delta: int
    kind: str

    def wire(self):
        first = str(self.expected) if self.expected is not None else None
        second = str(self.observed) if self.observed is not None else None
        return self.name, first, second, str(self.delta), self.kind
