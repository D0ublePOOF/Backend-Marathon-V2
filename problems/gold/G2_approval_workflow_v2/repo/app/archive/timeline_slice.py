def slice_for(items, start, count):
    stop = start + count
    if start < 0 or count < 0 or stop > len(items):
        raise ValueError("Archive range outside receipt")
    return items[start:stop]
