from .item import Difference


def compare(expected, observed):
    for name in sorted(expected.keys() | observed.keys()):
        prior = expected.get(name)
        actual = observed.get(name)
        if prior is None:
            yield Difference(name,None,actual,actual,'unexpected')
        elif actual is None:
            yield Difference(name,prior,None,-prior,'missing')
        else:
            difference = actual - prior
            yield Difference(name,prior,actual,difference,'count' if difference else 'aligned')
