"""Export only the demo page and the results of the fixed SQL queries."""
from pathlib import Path
import json
import shutil

from scores import ROOT, database, snapshot

SITE = ROOT / "web"


def build(target: Path):
    target.mkdir(exist_ok=True, parents=True)
    with database() as db:
        data = snapshot(db)
    (target / "results.json").write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    for name in ("index.html", "app.js", "style.css"):
        shutil.copyfile(SITE / name, target / name)
    return data


if __name__ == "__main__":
    result = build(ROOT / "dist")
    print(len(result["rows"]), "sittings,", len(result["queries"]), "queries")
