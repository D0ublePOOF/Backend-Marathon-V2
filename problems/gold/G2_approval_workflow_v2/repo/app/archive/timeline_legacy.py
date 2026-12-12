def scan_case(body):
    for position, row in enumerate(body["records"]):
        yield {"revision": position + 1, "operation": "vote", "round": row["round_no"],
               "first_record": position, "record_count": 1, "first_file": 0, "file_count": 0,
               "reference": "", "outcome": row["decision"]}
