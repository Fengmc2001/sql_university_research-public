"""Optional local Flask version. Static Pages uses the same query, evaluated at build time."""
from flask import Flask, jsonify, request, send_from_directory
from build import SITE
from scores import database, search

app = Flask(__name__, static_folder=None)


@app.get("/")
def index():
    return (SITE / "index.html").read_text(encoding="utf-8").replace(
        'data-source="snapshot"', 'data-source="api"'
    )


@app.get("/app.js")
@app.get("/style.css")
def asset():
    return send_from_directory(SITE, request.path[1:])


@app.get("/api/scores")
def results():
    if any(len(values) != 1 for _, values in request.args.lists()):
        return jsonify(error="Select one value per filter"), 400
    with database() as db:
        try:
            return jsonify(search(db, request.args))
        except ValueError as error:
            return jsonify(error=str(error)), 400


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
