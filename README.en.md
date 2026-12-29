# When is a score really zero?

[日本語](README.md) · English · [中文简介](README.md#中文简介) · [Explore the table](https://fengmc2001.github.io/sql_university_research-public/?lang=en) · [Read the query](query.sql)

For a personal project I built a tool for looking up scores by university and program. In my first version, I filled blanks and unreadable entries with zero before adding the marks. Once I had the totals, I couldn’t tell a recorded zero from a missing score.

For this example I wrote a new, fictional table with 12 people, two sessions and two subjects. The scoring rule is just for the exercise.

[![Session 1 with both sets of totals](examples/en.png)](https://fengmc2001.github.io/sql_university_research-public/?lang=en)

## Start with the first three rows

| ID | Reading | Math | Both scores required | Fill blanks with zero |
| --- | ---: | ---: | ---: | ---: |
| S01 | 32 | Missing | Unknown | 32 |
| S02 | 32 | 0 | 32 | 32 |
| S03 | 0 | 0 | 0 | 0 |

For session 1, the nine people with both scores have a mean total of **54.2**. Fill the other three people's blanks with zero and the mean across all twelve is **46.2**. The first mean covers nine people and the second twelve, and neither tells you what the missing scores were.

## How the query works

“Reading” appears twice in the [CSV](fixtures/demo.csv). The [importer](scores.py) uses both header rows to identify each column, so the two sessions stay separate even if the columns are reordered. It accepts full-width digits, keeps blanks as `NULL` and rejects invalid entries or marks outside 0–50.

A [primary key](schema.sql) allows one mark per person, session and subject. `COUNT(score)` counts zero and skips nulls.

```sql
CASE WHEN COUNT(score) = 2 THEN SUM(score) END AS total
```

In the [local Flask app](app.py), SQLite runs the query on each filter change. For GitHub Pages I run the same query at build time for all 64 filter combinations. A [test](test_scores.py) checks every result against the API.

## Run locally

Run these from the repository root. I used Python 3.12.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

[Open the app](http://127.0.0.1:5050/?lang=en) · [Request session 2 records with missing scores](http://127.0.0.1:5050/api/scores?session=2&gaps=1)

The static build uses only the Python standard library.

```sh
python3 build.py
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

[Open the static version](http://127.0.0.1:8080/?lang=en) and select **Save CSV** to export the filtered rows. Unrecorded marks stay blank.
