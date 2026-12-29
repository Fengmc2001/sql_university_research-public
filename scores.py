"""Import a fictional two-row CSV header and query each exam sitting."""
from contextlib import closing, contextmanager
import csv
from itertools import product
from pathlib import Path
import re
import sqlite3
import unicodedata

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "fixtures/demo.csv"
SCHEMA = (ROOT / "schema.sql").read_text(encoding="utf-8")
QUERY = (ROOT / "query.sql").read_text(encoding="utf-8")
SUBJECTS = ("reading", "math")
OPTIONS = {
    "session": ("1", "2"),
    "school": ("", "A", "B", "C"),
    "program": ("", "computing", "design", "languages"),
    "gaps": ("0", "1"),
}
FIELDS = (("sample", "id"), ("school", "code"), ("program", "code")) + tuple(
    (f"round{n}", subject) for n in (1, 2) for subject in SUBJECTS
)


def parse_mark(value):
    value = unicodedata.normalize("NFKC", value).strip()
    if not value:
        return None
    if not re.fullmatch("[0-9]{1,2}", value) or int(value) > 50:
        raise ValueError("Expected a whole number from 0 to 50 or an empty cell")
    return int(value)


def parse_csv(lines):
    reader = csv.reader(lines, strict=True)
    top, sub = next(reader, []), next(reader, [])
    if len(top) != len(FIELDS) or len(sub) != len(FIELDS):
        raise ValueError("Expected two complete header rows")
    keys = list(zip(top, sub))
    if set(keys) != set(FIELDS):
        raise ValueError("Expected one column for every header pair")
    seen = set()
    for row in reader:
        if len(row) != len(keys):
            raise ValueError(f"Wrong number of cells on line {reader.line_num}")
        values = dict(zip(keys, row))
        item, school, program = (values[key] for key in FIELDS[:3])
        if not re.fullmatch(r"S[0-9]{2}", item) or item in seen:
            raise ValueError(f"Invalid or repeated example ID on line {reader.line_num}")
        if school not in OPTIONS["school"][1:] or program not in OPTIONS["program"][1:]:
            raise ValueError(f"Unknown school or program on line {reader.line_num}")
        seen.add(item)
        marks = [
            (item, session, subject, parse_mark(values[f"round{session}", subject]))
            for session in (1, 2) for subject in SUBJECTS
        ]
        yield (item, school, program), marks
    if not seen:
        raise ValueError("No sample rows")


@contextmanager
def database():
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        with db, DEMO.open(newline="", encoding="utf-8-sig") as source:
            for sample, marks in parse_csv(source):
                db.execute("INSERT INTO sample VALUES (?, ?, ?)", sample)
                db.executemany("INSERT INTO mark VALUES (?, ?, ?, ?)", marks)
        yield db


def filters(params):
    if set(params).difference(OPTIONS):
        raise ValueError("Unexpected query parameter")
    result = {}
    for name, choices in OPTIONS.items():
        value = params.get(name, choices[0])
        if value not in choices:
            raise ValueError(f"Unknown value for {name}")
        result[name] = value
    return result


def search(db, params):
    selected = filters(params)
    for name in ("session", "gaps"):
        selected[name] = int(selected[name])
    return [dict(row) for row in db.execute(QUERY, selected)]


def snapshot(db):
    """Materialize the finite filter combinations, reusing one row per sample and sitting."""
    rows, queries = {}, {}
    for values in product(*OPTIONS.values()):
        answers = search(db, dict(zip(OPTIONS, values)))
        keys = []
        for row in answers:
            key = f"{row['session']}/{row['id']}"
            rows[key] = row
            keys.append(key)
        queries["/".join(values)] = keys
    return {"rows": rows, "queries": queries}
