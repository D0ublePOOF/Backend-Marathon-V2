def ordered(codes, display):
    return list(dict.fromkeys(code for code in display if code in codes))

