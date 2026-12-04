"""
checker.py — the judge. Decides whether a student's script solves the mission,
and if not, gives ONE helpful hint (never the whole answer).

=============================================================================
WHY THE CHECKER RUNS THE SCRIPT MORE THAN ONCE
=============================================================================
Imagine Mission 3, where the goal is "the medicine keeps the heart calm".
A student could "win" by deleting every block: no blocks, no racing heart!
That's cheating by accident.

So a mission can list several tests (called "checks" in missions.py). Each
test runs the student's script in a slightly different situation, and looks
at what the cell did. For Mission 3:

    Test 1: take the medicine OUT  -> the heart MUST race  (the chain works)
    Test 2: leave everything in    -> the heart must NOT race (the medicine works)

Only a script that passes every test wins. Tests run in order, and the FIRST
one that fails gives its hint, so students fix one thing at a time.

=============================================================================
HOW THIS FILE IS ORGANIZED
=============================================================================
    drop_rules()      removes some rules for a test (e.g. take the medicine out)
    label()           gets a part's short, kid-friendly name
    detective_hint()  says where along the chain the message stopped
    has_rule()        is a specific rule in the script?
    check()           runs all the tests and returns pass/fail plus a message

# AI CITATION: This file was generated with the help of Claude (an AI assistant
# made by Anthropic), then reviewed, tested and edited by
# Kyna Patel and Pragathi Kasani-Akula.
# See the "AI disclosure" section of DESIGN.md for details.
"""

from simulate import simulate


def drop_rules(rules, drops):
    """Return a copy of the rules, minus the ones a test wants to leave out.

    `drops` is a list of instructions from missions.py, such as:
        "release:beta_blocker"  -> remove "when Go clicked -> send in medicine"
        "mutations"             -> remove every "break" and "stuck ON" block

    The student's original list is never changed; we build a new list.
    """
    kept = []
    for rule in rules:
        action = rule["action"]
        removed = False   # assume we keep the rule unless a drop matches it

        for drop in drops:
            # "mutations": throw out break / stuck ON blocks (Mission 5's healthy-cell test).
            if drop == "mutations" and action["type"] in ("break", "stuck_on"):
                removed = True
            # "release:X": throw out the rule that sends in signal X when Go is pressed.
            elif drop.startswith("release:"):
                # "release:beta_blocker".split(":", 1) -> ["release", "beta_blocker"]
                signal = drop.split(":", 1)[1]
                if rule["trigger"] == "flag" and action["type"] == "turn_on" and action["target"] == signal:
                    removed = True

        if not removed:
            kept.append(rule)
    return kept


def label(mission, part):
    """The short name drawn on the stage (e.g. "doorbell"), or the full dropdown
    name if a part doesn't have a short one."""
    info = mission["parts"][part]
    return info.get("stage_label", info["label"])


def detective_hint(steps, mission):
    """Look at the LAST snapshot and say where along the chain the message stopped.

    Each mission lists its chain in order, e.g. Mission 1:
        adrenaline -> doorbell -> helper -> messengers -> on switch
    We find the furthest part in that chain that is ON. The problem is right
    after it, so the hint points there.
    """
    last = steps[-1]["levels"]    # [-1] means "the last item in the list"
    chain = mission["chain"]

    # Walk along the chain and remember the furthest position that is ON.
    # -1 means "nothing in the chain is ON at all".
    furthest = -1
    for i, part in enumerate(chain):
        if last[part] > 0:
            furthest = i

    # Case 1: nothing lit up. They probably forgot the very first block.
    if furthest == -1:
        first = label(mission, chain[0])
        return f"Nothing lit up! Start with “when Go clicked” → “send in {first}”."

    stopped = label(mission, chain[furthest])

    # Case 2: the whole chain lit up, but the cell never did anything. They
    # forgot the "cell will ___" block at the end.
    if furthest == len(chain) - 1:
        return (f"The {stopped} is ON, but the cell didn't do anything. "
                f"What should the cell do when the {stopped} is ON?")

    # Case 3: the message stopped partway. Point at the last part that worked.
    return (f"The message stopped at the {stopped}. "
            f"What should the {stopped} turn on next?")


def has_rule(rules, wanted):
    """True if the script contains this exact rule (same trigger, type and target).

    Used for "required" rules: e.g. Mission 3 requires that the medicine turns
    off the DOORBELL, because that's how real beta blockers work. Turning off
    some other part might calm the heart, but it isn't the right science.
    """
    return any(rule["trigger"] == wanted["trigger"]
               and rule["action"]["type"] == wanted["type"]
               and rule["action"]["target"] == wanted["target"]
               for rule in rules)


def check(rules, mission):
    """Run every test for this mission. Returns a dictionary like:
        {"passed": True,  "message": "You did it! ..."}
        {"passed": False, "message": "The message stopped at the doorbell. ..."}

    The rules must already have been checked by validate() in simulate.py.
    """
    # --- Step 1: run each test in order --------------------------------------
    for test in mission["checks"]:
        # Run the script with this test's rules removed, and look at the end.
        steps = simulate(drop_rules(rules, test["drop"]), mission)
        outputs = set(steps[-1]["outputs"])   # what the cell did by the end

        # Did the cell do everything it SHOULD have ("want")?
        missing = [o for o in test.get("want", []) if o not in outputs]
        # Did the cell do anything it SHOULDN'T have ("not_want")?
        unwanted = [o for o in test.get("not_want", []) if o in outputs]

        # If either list has something in it, this test failed: send its hint.
        if missing or unwanted:
            if test["hint"] == "detective":
                # Some tests start with a short intro, e.g. "First, build the chain..."
                hint = test.get("intro", "") + detective_hint(steps, mission)
            else:
                hint = test["hint"]   # a hint written specially in missions.py
            return {"passed": False, "message": hint}

    # --- Step 2: make sure any required rules are there ----------------------
    for requirement in mission["required"]:
        if not has_rule(rules, requirement["rule"]):
            return {"passed": False, "message": requirement["hint"]}

    # --- Step 3: every test passed! -------------------------------------------
    return {"passed": True, "message": mission["success"]}
