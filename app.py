"""
Breast Cancer in Pregnancy Trimester Safety Checker.

A reference lookup tool only. No diagnosis, no treatment recommendation,
no free-text clinical content, no ML. See README.md for scope and
CHANGELOG.md for the knowledge-base versioning process.

No search made through this tool is stored anywhere: there is no
database, no logging of query parameters beyond the process's transient
request handling, and no user accounts.
"""
from __future__ import annotations

import os

from flask import Flask, jsonify, render_template, request

from lookup import (
    InvalidInputError,
    VALID_INTERVENTION_TYPES,
    gestational_week_to_trimester,
    list_interventions,
    load_knowledge_base,
    lookup,
)

app = Flask(__name__)

# Loaded once at process start. Editing knowledge_base.json requires a
# restart -- this is intentional: it keeps the data path auditable and
# avoids any live-write surface into the knowledge base from the web app.
KB = load_knowledge_base()


@app.get("/")
def index():
    return render_template(
        "index.html", intervention_types=VALID_INTERVENTION_TYPES
    )


@app.get("/api/meta")
def api_meta():
    return jsonify({"schema_version": KB.get("schema_version"), "entry_count": len(KB["entries"])})


@app.get("/api/interventions")
def api_interventions():
    intervention_type = request.args.get("intervention_type")
    if intervention_type and intervention_type not in VALID_INTERVENTION_TYPES:
        return jsonify({"error": f"Unknown intervention_type: {intervention_type}"}), 400
    return jsonify(list_interventions(KB, intervention_type))


@app.get("/api/gestational-week-to-trimester")
def api_week_to_trimester():
    week_raw = request.args.get("week")
    try:
        week = int(week_raw)
        trimester = gestational_week_to_trimester(week)
    except (TypeError, ValueError, InvalidInputError) as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"week": week, "trimester": trimester})


@app.get("/api/lookup")
def api_lookup():
    intervention_type = request.args.get("intervention_type", "")
    intervention_name = request.args.get("intervention_name", "")
    trimester_raw = request.args.get("trimester", "")

    try:
        trimester = int(trimester_raw)
    except ValueError:
        return jsonify({"error": "trimester must be an integer (1, 2, or 3)."}), 400

    try:
        result = lookup(KB, intervention_type, intervention_name, trimester)
    except InvalidInputError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify(result)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    # Debug mode (Werkzeug's interactive debugger) allows arbitrary code
    # execution from the browser and must never be on if this process is
    # ever reachable from outside localhost. Off by default; opt in
    # explicitly for local development only.
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug, port=port)
