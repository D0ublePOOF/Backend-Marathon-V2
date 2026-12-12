from collections import Counter


def totals(rows):
    labels = Counter(row['bucket'] for row in rows)
    return {key:labels[key] for key in ('sale','return','settlement','move')}
