"""
app.py — the front desk of Signal Snap (the Flask web server).

=============================================================================
WHAT THIS FILE DOES
=============================================================================
Like a hotel front desk, this file doesn't do the real work itself. It answers
requests from the browser and sends each one to the right place:

    /               -> sends you to Mission 1
    /mission/<n>    -> shows the page for mission n (e.g. /mission/3)
    /simulate/<n>   -> when Go is pressed: runs the student's script, checks it,
                       and sends the results back to the browser

The real work happens in:
    simulate.py  (runs the cell)
    checker.py   (decides pass or fail)
    missions.py  (what's in each mission)

To start the app:  flask run   (or on Windows:  py -m flask run)

# AI CITATION: This file was generated with the help of Claude (an AI assistant
# made by Anthropic), then reviewed, tested and edited by
# Kyna Patel and Pragathi Kasani-Akula.
# See the "AI disclosure" section of DESIGN.md for details.
"""

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

from checker import check
from missions import MISSIONS, client_view
from simulate import RuleError, simulate, validate

# Create the Flask app. __name__ tells Flask where to find the templates/ and
# static/ folders (next to this file).
app = Flask(__name__)


# -----------------------------------------------------------------------------
# Route 1: the home page
# -----------------------------------------------------------------------------
@app.route("/")
def index():
    # There's no separate home page, so send visitors straight to Mission 1.
    # url_for("mission", mission_id=1) builds the address "/mission/1" for us.
    return redirect(url_for("mission", mission_id=1))


# -----------------------------------------------------------------------------
# Route 2: a mission page, e.g. /mission/3
# -----------------------------------------------------------------------------
# <int:mission_id> means "whatever number is in the address goes into the
# mission_id variable". /mission/abc won't match because it's not a number.
@app.route("/mission/<int:mission_id>")
def mission(mission_id):
    # A mission number that doesn't exist (like /mission/9) gets a 404 "not found" page.
    if mission_id not in MISSIONS:
        abort(404)

    # Fill in templates/mission.html with this mission's details.
    # The same template is used for all five missions; only the data changes.
    return render_template(
        "mission.html",
        mission=MISSIONS[mission_id],             # title, question, etc. for the page
        mission_id=mission_id,                    # which mission button to highlight
        mission_data=client_view(mission_id),     # the parts the JavaScript needs (no answers!)
        all_missions=MISSIONS,                    # to draw the 1-5 buttons in the header
    )


# -----------------------------------------------------------------------------
# Route 3: run a script (the browser calls this when Go is pressed)
# -----------------------------------------------------------------------------
# methods=["POST"] means the browser SENDS us data here (the student's rules),
# instead of just asking for a page.
@app.route("/simulate/<int:mission_id>", methods=["POST"])
def run_simulation(mission_id):
    if mission_id not in MISSIONS:
        return jsonify({"error": "There's no mission with that number."}), 404
    mission_info = MISSIONS[mission_id]

    # Read the JSON the browser sent, e.g. {"rules": [...]}.
    # silent=True means "give me None instead of crashing if it isn't JSON".
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Send the script as JSON."}), 400   # 400 = "bad request"

    # Check the rules, then run the cell. If any rule is broken, validate()
    # raises a RuleError, and we send its message back instead of crashing.
    try:
        rules = validate(data.get("rules", []), mission_info)
        steps = simulate(rules, mission_info)
    except RuleError as error:
        return jsonify({"error": str(error)}), 400

    # Did the student solve the mission? (Pass/fail plus a hint or success message.)
    result = check(rules, mission_info)

    # If there's a next mission, tell the browser its number so it can show a
    # "Next: Mission 4 ->" link. After the last mission, this is None.
    next_id = mission_id + 1 if mission_id + 1 in MISSIONS else None

    # Send everything back as JSON. static/stage.js animates the steps and
    # shows the result.
    return jsonify({"steps": steps, "result": result, "next": next_id})


# This only runs if you start the file directly with "python app.py".
# ("flask run" works too and doesn't need it.)
if __name__ == "__main__":
    app.run(debug=True)
