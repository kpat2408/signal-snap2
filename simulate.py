"""
simulate.py — the Signal Snap science engine.

=============================================================================
THE BIG IDEA (read this first)
=============================================================================
Think of the cell as a row of light switches, where some switches control
other switches. Every cell part (doorbell, helper, on switch...) is either:

    OFF  -> level 0
    ON   -> level 1 or more (messengers can be 10, 30... to show "lots")

Time moves in "ticks" (steps). On every tick, EVERY part asks three questions:

    1. Is anything that turns me ON currently ON?   (or do I start ON?)
    2. Is anything that turns me OFF currently ON?
    3. So: I'm ON if (1) is yes AND (2) is no. Otherwise I'm OFF.

All parts answer at the SAME TIME, using the previous tick's answers. That is
why the message moves one link per tick, like dominoes falling one by one.
Scientists call this kind of model a "Boolean network".

=============================================================================
WHERE THE RULES COME FROM
=============================================================================
The student's blocks are turned into a list of "rules" by static/blocks.js.
Every rule means "WHEN <trigger> is ON, DO <action>". For example:

    when Go clicked -> send in adrenaline
        {"trigger": "flag", "action": {"type": "turn_on", "target": "adrenaline"}}

    when helper is ON -> make 10 messengers
        {"trigger": "g_protein", "action": {"type": "make", "target": "camp", "amount": 10}}

    when milk sugar is ON -> lock turns OFF
        {"trigger": "lactose", "action": {"type": "block", "target": "repressor"}}

    when on switch is ON -> cell will make the heart beat faster
        {"trigger": "kinase", "action": {"type": "cell_does", "target": "speed_up_heart"}}

    when Go clicked -> break doorbell        (a mutation: always OFF)
        {"trigger": "flag", "action": {"type": "break", "target": "receptor"}}

    when Go clicked -> relay switch stuck ON (a mutation: always ON)
        {"trigger": "flag", "action": {"type": "stuck_on", "target": "ras"}}

"flag" is a special trigger that means "the Go button was pressed".

Three "fun" actions only change what the stage shows or plays. They NEVER
change the science, so the checker ignores them:

    {"trigger": "kinase", "action": {"type": "say",   "target": "My heart is racing!"}}
    {"trigger": "kinase", "action": {"type": "color", "target": "pink"}}
    {"trigger": "kinase", "action": {"type": "sound", "target": "ding"}}

=============================================================================
HOW THIS FILE IS ORGANIZED
=============================================================================
    1. validate()      the bouncer: rejects junk rules before anything runs
    2. class Cell      the wiring chart: sorts rules into who-controls-whom
       Cell.update()   ONE tick of time (the heart of the whole project)
    3. simulate()      runs many ticks and records each one for the animation

# AI CITATION: This file was generated with the help of Claude (an AI assistant
# made by Anthropic), then reviewed, tested and edited by
# Kyna Patel and Pragathi Kasani-Akula.
# See the "AI disclosure" section of DESIGN.md for details.
"""

# -----------------------------------------------------------------------------
# Settings
# -----------------------------------------------------------------------------

# The action types that change the science (what turns on and off).
SCIENCE_ACTIONS = {"turn_on", "make", "block", "cell_does", "break", "stuck_on"}

# The "fun" actions, and the values each one allows. These lists must match the
# dropdown choices in static/blocks.js, or the server will reject the block.
CELL_COLORS = {"pink", "yellow", "blue", "purple", "orange"}
SOUNDS = {"ding", "pop", "boing"}
FUN_ACTIONS = {"say", "color", "sound"}
MAX_SAY_LENGTH = 40   # speech bubbles longer than this get cut short

# Every action type the server accepts. ( | means "combine the two sets".)
ACTION_TYPES = SCIENCE_ACTIONS | FUN_ACTIONS

# Safety limit: never run more than 20 ticks. Without this, a script where two
# parts keep switching each other on and off could loop forever.
MAX_STEPS = 20


class RuleError(ValueError):
    """Our own error type for "this rule is broken". app.py catches it and
    sends the message to the browser instead of crashing the whole app."""


# =============================================================================
# 1. VALIDATE: the bouncer
# =============================================================================
# The browser sends us rules, but we can't trust the browser: someone could
# send anything (a typo, a made-up part name, a huge number). So before running
# anything, we check every single rule. If one is bad, we stop with a clear
# message instead of crashing halfway through the simulation.

def validate(rules, mission):
    """Check every rule against this mission's parts. Returns a cleaned copy
    where every rule has exactly the same shape (trigger, type, target, amount)."""
    parts = mission["parts"]       # e.g. {"adrenaline": {...}, "receptor": {...}}
    outputs = mission["outputs"]   # e.g. {"speed_up_heart": {...}}

    # The whole thing must be a list of rules.
    if not isinstance(rules, list):
        raise RuleError("rules must be a list")

    cleaned = []
    # enumerate gives us the rule's position (i) too, so error messages can say
    # "rule 3 is wrong" instead of just "something is wrong".
    for i, rule in enumerate(rules):
        # Each rule must be a dictionary like {"trigger": ..., "action": ...}.
        if not isinstance(rule, dict):
            raise RuleError(f"rule {i} is not an object")

        # The trigger must be the Go flag or a real part in THIS mission.
        # (You can't use "lactose" in Mission 1, for example.)
        trigger = rule.get("trigger")
        if trigger != "flag" and trigger not in parts:
            raise RuleError(f"rule {i} has an unknown trigger: {trigger!r}")

        # The action must be a dictionary with a type we know about.
        action = rule.get("action")
        if not isinstance(action, dict) or action.get("type") not in ACTION_TYPES:
            raise RuleError(f"rule {i} has an unknown action")

        kind = action["type"]          # e.g. "turn_on"
        target = action.get("target")  # e.g. "receptor"

        # Fun blocks have their own checks (see validate_fun below).
        if kind in FUN_ACTIONS:
            cleaned.append({"trigger": trigger, "action": {
                "type": kind, "target": validate_fun(i, kind, target), "amount": 1}})
            continue   # skip the rest of the loop and move to the next rule

        # "cell will ___" must name one of the mission's outputs. Every other
        # action must name one of the mission's parts.
        allowed = outputs if kind == "cell_does" else parts
        if target not in allowed:
            raise RuleError(f"rule {i} has an unknown target: {target!r}")

        # Most actions turn a part on to level 1. Only "make ___ messengers"
        # sets a bigger number, which must be a whole number from 1 to 50.
        amount = 1
        if kind == "make":
            amount = action.get("amount", 1)
            # Watch out: in Python, True and False count as numbers (1 and 0),
            # so we rule them out on purpose.
            if not isinstance(amount, int) or isinstance(amount, bool) or not 1 <= amount <= 50:
                raise RuleError(f"rule {i}: amount must be a whole number from 1 to 50")

        cleaned.append({"trigger": trigger, "action": {"type": kind, "target": target, "amount": amount}})

    return cleaned


def validate_fun(i, kind, value):
    """Check the value of a say / color / sound block.

    Speech text that is too long is cut short instead of rejected, so a student
    who types a long message never sees a scary error."""
    if kind == "say":
        if not isinstance(value, str):
            raise RuleError(f"rule {i}: say needs some text")
        # .strip() removes spaces at the start and end; [:40] keeps the first 40 letters.
        return value.strip()[:MAX_SAY_LENGTH]
    if kind == "color" and value in CELL_COLORS:
        return value
    if kind == "sound" and value in SOUNDS:
        return value
    raise RuleError(f"rule {i} has an unknown {kind}: {value!r}")


# =============================================================================
# 2. THE CELL: the wiring chart
# =============================================================================
# A list of rules is hard to work with directly. The Cell class sorts them
# into simple lookup tables, so on each tick we can quickly ask
# "what turns THIS part on?" and "what turns THIS part off?".

class Cell:
    """The wiring built from a script: who turns on, turns off, or breaks what."""

    def __init__(self, rules, mission):
        # The names of all parts, in order, e.g. ["adrenaline", "receptor", ...].
        self.parts = list(mission["parts"])

        # Parts that are already working before Go is pressed (Mission 4's lock
        # and recipe). This is a "set comprehension": it keeps every part whose
        # settings say starts_on.
        self.starts_on = {p for p, info in mission["parts"].items() if info.get("starts_on")}

        # The lookup tables, one entry per part. They start empty.
        #   activators["g_protein"] = [("receptor", 1)]
        #       -> "the helper is turned ON (to level 1) by the doorbell"
        #   blockers["receptor"] = {"beta_blocker"}
        #       -> "the doorbell is turned OFF by the medicine"
        self.activators = {p: [] for p in self.parts}   # part -> [(trigger, level)]
        self.blockers = {p: set() for p in self.parts}  # part -> {trigger}
        self.output_rules = []                          # [(trigger, output)]
        self.fun_rules = []                             # [(trigger, kind, value)]
        self.broken = set()   # mutations: these parts can never turn on
        self.stuck = set()    # mutations: these parts are always on

        # Sort every rule into the right table.
        for rule in rules:
            trigger = rule["trigger"]
            kind = rule["action"]["type"]
            target = rule["action"]["target"]

            if kind in ("turn_on", "make"):
                # "make 10 messengers" is just "turn on" with a bigger level.
                self.activators[target].append((trigger, rule["action"]["amount"]))
            elif kind == "block":
                # Both the "turns OFF" block and the "block" block end up here.
                self.blockers[target].add(trigger)
            elif kind == "cell_does":
                self.output_rules.append((trigger, target))
            elif kind == "break":
                self.broken.add(target)
            elif kind == "stuck_on":
                self.stuck.add(target)
            elif kind in FUN_ACTIONS:
                self.fun_rules.append((trigger, kind, target))

        # A part can't be broken AND stuck ON at once. If a student does both,
        # breaking wins. ( -= removes the broken parts from the stuck set.)
        self.stuck -= self.broken

    # -------------------------------------------------------------------------
    # update(): ONE TICK OF TIME  <-- the most important function in the app
    # -------------------------------------------------------------------------
    def update(self, levels, flag_on):
        """Work out every part's NEW level from the OLD levels.

        levels:  the current state, e.g. {"adrenaline": 1, "receptor": 0, ...}
        flag_on: has Go been pressed? (False while the cell is resting.)

        We build a brand-new dictionary instead of changing `levels` as we go.
        That way every part looks at the SAME old snapshot, so all parts update
        at the same time.
        """

        # A small helper function: is this trigger ON right now?
        # The "flag" trigger is ON once Go has been pressed.
        def is_on(name):
            return flag_on if name == "flag" else levels[name] > 0

        new_levels = {}
        for part in self.parts:
            # Mutation: a broken part is always OFF, no matter what.
            if part in self.broken:
                new_levels[part] = 0
                continue
            # Mutation: a stuck part is always ON, no matter what.
            if part in self.stuck:
                new_levels[part] = max(1, levels[part])
                continue

            # Question 1: what is trying to turn me ON right now?
            # This collects the level from every activator that is ON. For
            # example, [10] if the helper is ON and makes 10 messengers.
            pushes = [level for trigger, level in self.activators[part] if is_on(trigger)]
            # Parts that start ON (like the lock) are always being pushed on.
            if part in self.starts_on:
                pushes.append(1)

            # Question 2: is anything that turns me OFF currently ON?
            # any() is True if at least one blocker is ON.
            blocked = any(is_on(trigger) for trigger in self.blockers[part])

            # Question 3: ON (at the biggest level pushing me) if something
            # pushes me AND nothing blocks me. Otherwise OFF (0).
            new_levels[part] = max(pushes) if pushes and not blocked else 0
        return new_levels

    def blocked_parts(self, levels):
        """Which parts are being kept OFF right now? The stage draws a stop sign
        on these. (Stuck parts can't be blocked, so they are left out.)"""
        return [p for p in self.parts
                if p not in self.stuck
                and any(t == "flag" or levels[t] > 0 for t in self.blockers[p])]


# =============================================================================
# 3. SIMULATE: run the whole thing and record it
# =============================================================================

def simulate(rules, mission):
    """Run the student's rules and return a list of "steps" (snapshots) for the
    stage to animate, one snapshot per tick.

    Each step looks like:
        {"levels": {"adrenaline": 1, "receptor": 0, ...},  # every part's level
         "turned_on": ["adrenaline"],        # parts that JUST switched ON
         "blocked": ["repressor"],           # parts being kept OFF (stop sign)
         "outputs": ["speed_up_heart"],      # what the cell has done so far
         "fun": [{"type": "say", "value": "Hi!", "id": 0}]}   # active fun blocks
    """
    # Check the rules first, then build the wiring chart.
    rules = validate(rules, mission)
    cell = Cell(rules, mission)

    # --- Part 1: let the cell rest BEFORE Go is pressed ----------------------
    # Start with everything OFF, then run ticks with the flag OFF until nothing
    # changes. In Mission 4 this is how the lock ends up sitting on the recipe
    # before the student presses Go, just like in a real bacterium.
    levels = {p: 0 for p in cell.parts}
    for _ in range(MAX_STEPS):          # _ means "we don't need the counter"
        settled = cell.update(levels, flag_on=False)
        if settled == levels:           # nothing changed, so the cell is resting
            break
        levels = settled

    # --- Part 2: press Go and record every tick ------------------------------
    outputs = []      # what the cell has done so far, in order
    steps = []        # the snapshots we will send to the browser
    seen = set()      # every state we've seen, to catch loops
    previous = dict(levels)   # the resting state, so step 0 shows nothing "new"

    for _ in range(MAX_STEPS):
        # Cell actions ("cell will ___") happen when their trigger is ON.
        # Each one is recorded only once.
        for trigger, output in cell.output_rules:
            if (trigger == "flag" or levels[trigger] > 0) and output not in outputs:
                outputs.append(output)

        # Save a snapshot of this tick for the animation.
        steps.append({
            "levels": dict(levels),   # dict(...) makes a copy, so later ticks don't change it
            # Parts that are ON now but were OFF last tick:
            "turned_on": [p for p in cell.parts if levels[p] > 0 and previous[p] == 0],
            "blocked": cell.blocked_parts(levels),
            "outputs": list(outputs),
            # Fun blocks whose trigger is ON. The "id" (the block's position in
            # the list) lets the stage play each sound only once.
            "fun": [{"type": kind, "value": value, "id": n}
                    for n, (trigger, kind, value) in enumerate(cell.fun_rules)
                    if trigger == "flag" or levels[trigger] > 0],
        })

        # Loop catcher: turn the state into a tuple (a list that can't change,
        # so it can go in a set). If we've seen this exact state before, the
        # cell is repeating itself, so we stop.
        key = tuple(levels[p] for p in cell.parts)
        if key in seen:
            break
        seen.add(key)

        # Move forward one tick. If nothing changed, the message has finished
        # travelling, so we stop.
        previous, levels = levels, cell.update(levels, flag_on=True)
        if levels == previous:
            break

    return steps
