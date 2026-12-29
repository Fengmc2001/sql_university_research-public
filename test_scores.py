import csv
from io import StringIO
from itertools import product
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from app import app
from build import build
from scores import DEMO, OPTIONS, database, parse_csv, parse_mark, search, snapshot


class ScoreTests(unittest.TestCase):
    def test_zero_and_empty_have_different_totals(self):
        with database() as db:
            rows = {r["id"]: r for r in search(db, {})}
            self.assertIsNone(rows["S01"]["total"])
            self.assertEqual(rows["S02"]["total"], 32)
            self.assertEqual(rows["S03"]["total"], 0)
            self.assertEqual([rows[x]["zero_filled"] for x in ("S01", "S02")], [32, 32])
            self.assertIsNone(rows["S10"]["total"])
            self.assertEqual(rows["S10"]["observed"], 0)
            self.assertEqual(rows["S10"]["zero_filled"], 0)
            self.assertEqual(rows["S09"]["total"], 100)
            self.assertEqual(sum(r["total"] is not None for r in rows.values()), 9)
            self.assertEqual(sum(r["total"] or 0 for r in rows.values()), 488)
            self.assertEqual(sum(r["zero_filled"] for r in rows.values()), 554)

    def test_rounds_are_separate(self):
        with database() as db:
            data = search(db, {"session": "2", "school": "A", "program": "computing"})
            self.assertEqual([(r["id"], r["total"]) for r in data], [("S01", 60), ("S02", 41)])
            gaps = search(db, {"session": "2", "gaps": "1"})
            self.assertEqual([r["id"] for r in gaps], ["S04", "S06", "S09"])
            self.assertEqual(search(db, {"school": "A", "program": "design", "gaps": "1"}), [])

    def test_full_width_numbers_and_invalid_input(self):
        self.assertEqual(parse_mark(" ０ "), 0)
        self.assertEqual(parse_mark("４１"), 41)
        self.assertIsNone(parse_mark("　"))
        for value in ("?", "NA", "-1", "51", "2.1", "3a", "0/50"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_mark(value)

    def test_header_pair_controls_the_assignment(self):
        lines = list(csv.reader(StringIO(DEMO.read_text(encoding="utf-8"))))
        stream = StringIO()
        order = (2, 1, 0, 5, 6, 3, 4)
        csv.writer(stream).writerows([row[i] for i in order] for row in lines)
        self.assertEqual(list(parse_csv(stream.getvalue().splitlines())),
                         list(parse_csv(DEMO.read_text(encoding="utf-8").splitlines())))

    def test_reject_inconsistent_rows_and_columns(self):
        lines = DEMO.read_text(encoding="utf-8").splitlines()
        for rows in (lines[:2], lines + lines[2:3], lines + ["S13,A,design,0"],
                     [lines[0], lines[1].replace("math", "reading"), *lines[2:]],
                     lines + ["S13,A,other,1,2,3,4"], lines + ["S13,Z,design,1,2,3,4"]):
            with self.assertRaises(ValueError):
                list(parse_csv(rows))

    def test_schema_constraints(self):
        with database() as db:
            for change in [
                "INSERT INTO mark VALUES ('S01', 1, 'reading', 5)",
                "INSERT INTO mark VALUES ('S99', 1, 'math', 10)",
                "UPDATE mark SET score = 55 WHERE sample_id = 'S01'",
                "UPDATE mark SET score = 1.5 WHERE sample_id = 'S01'",
            ]:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(change)

    def test_public_snapshot_matches_all_live_filters(self):
        with database() as db:
            fixed = snapshot(db)
        self.assertEqual(len(fixed["rows"]), 24)
        self.assertEqual(len(fixed["queries"]), 64)
        client = app.test_client()
        for values in product(*OPTIONS.values()):
            with self.subTest(filters=values):
                response = client.get("/api/scores", query_string=dict(zip(OPTIONS, values)))
                self.assertEqual(response.status_code, 200)
                keys = fixed["queries"]["/".join(values)]
                self.assertEqual(response.json, [fixed["rows"][key] for key in keys])
                for row in response.json:
                    self.assertEqual(row["session"], int(values[0]))
                    if values[1]:
                        self.assertEqual(row["school"], values[1])
                    if values[2]:
                        self.assertEqual(row["program"], values[2])
                    if values[3] == "1":
                        self.assertIsNone(row["total"])

    def test_live_filters_reject_ambiguous_options(self):
        client = app.test_client()
        for params in ("school=D", "program=math", "session=3", "gaps=maybe",
                       "school=A&school=B", "extra=one"):
            self.assertEqual(client.get("/api/scores?" + params).status_code, 400)

    def test_distribution_contents_and_modes(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            data = build(output)
            self.assertEqual({f.name for f in output.iterdir()},
                             {"index.html", "style.css", "app.js", "results.json"})
            self.assertEqual(data, json.loads((output / "results.json").read_text(encoding="utf-8")))
            self.assertIn('data-source="snapshot"', (output / "index.html").read_text(encoding="utf-8"))
        client = app.test_client()
        self.assertIn(b'data-source="api"', client.get("/").data)
        for path in ("/style.css", "/app.js"):
            with client.get(path) as response:
                self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
