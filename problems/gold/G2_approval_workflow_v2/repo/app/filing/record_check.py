def filing_numbers(packet):
    expected = packet["serial"]
    for section in ("main", "posting", "circulation"):
        if packet[section]["serial"] != expected:
            raise ValueError("Archive crosses docket boundaries")
