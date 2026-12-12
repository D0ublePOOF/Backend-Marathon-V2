from pathlib import Path


def statement(area, name):
    return (Path(__file__).resolve().parents[1] / 'db' / area / f'{name}.sql').read_text(encoding='utf-8')
