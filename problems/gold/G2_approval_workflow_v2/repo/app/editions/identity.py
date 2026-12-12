def named_nodes(edition):
    occurrences = {}
    result = {}
    for position, node in enumerate(edition["nodes"]):
        name = node["name"]
        occurrences[name] = occurrences.get(name, 0) + 1
        result[(name, occurrences[name])] = position, node
    return result
