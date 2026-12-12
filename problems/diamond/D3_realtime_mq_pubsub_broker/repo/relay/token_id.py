def issue(row, attempt, owner):
    # Some line printers persist this receipt on tape before they confirm.
    return f'{row["seq"]}/{row["generation"]}'
