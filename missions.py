"""
missions.py — the level designer. Everything that makes one mission different
from another lives in this file.

=============================================================================
WHY ONE FILE?
=============================================================================
All five missions use the SAME code (the same page, the same engine, the same
checker). Only the data changes: the characters, where they sit, which blocks
appear, and how to win. Keeping all of that data here means:
    - to change a mission, you edit this file (not the code)
    - to add a Mission 6, you mostly add one more entry here, plus a guide file

=============================================================================
WHAT EACH MISSION CONTAINS (the keys in each mission's dictionary)
=============================================================================
  title, question   shown at the top of the page
  cell              the cell's background color, border color and roundness
  parts             the characters in the cell. Each part has:
                      label        name in the block dropdowns: kid word first,
                                   science word in brackets, e.g. "doorbell (receptor)"
                      stage_label  shorter name drawn on the cell, e.g. "doorbell"
                      role         "signal" = comes from OUTSIDE the cell
                      starts_on    True = already working before Go is pressed
                                   (like Mission 4's lock and recipe)
                      shape, x, y, color, label_side
                                   how and where static/stage.js draws it
                                   (the stage is 400 wide by 320 tall)
  outputs           things the whole cell can do ("cell will ___"), with an icon
  blocks            which blocks appear in the palette for this mission
  chain             the order the message SHOULD travel. Used for the
                    "the message stopped at the ___" hints.
  checks            the tests checker.py runs to decide if the mission is solved:
                      drop      rules to take out before this test runs
                                  "release:X"  = take out "send in X"
                                  "mutations"  = take out break / stuck ON blocks
                      want      the cell MUST do these
                      not_want  the cell must NOT do these
                      hint      what to tell the student if this test fails
                                ("detective" = work out where the message stopped)
  required          rules that MUST be in the script, with a hint if missing
  success           the "You did it!" message

All the words students see are written for ages 10-12: short sentences,
everyday words first, science words in brackets.

# AI CITATION: This file was generated with the help of Claude (an AI assistant
# made by Anthropic), then reviewed, tested and edited by
# Kyna Patel and Pragathi Kasani-Akula.
# See the "AI disclosure" section of DESIGN.md for details.
"""

# -----------------------------------------------------------------------------
# Shared settings
# -----------------------------------------------------------------------------

# Colors, reused so each KIND of character looks the same in every mission.
# (Every doorbell is teal, every on switch is pink, and so on.)
SIGNAL = "#7f77dd"     # purple: signals from outside
RECEPTOR = "#1d9e75"   # teal: doorbells (receptors) in the cell's skin
RELAY = "#378add"      # blue: helpers (relay proteins)
MESSENGER = "#ef9f27"  # amber: messengers
SWITCH = "#d4537e"     # pink: on switches and tools (kinases, enzymes)
BLOCKER = "#e24b4a"    # red: medicines and locks
GENE = "#639922"       # green: recipes (genes) and doors

# What an animal cell looks like: pale green inside, darker green border.
# "rx" is how rounded the corners are (bigger = rounder).
ANIMAL_CELL = {"fill": "#e1f5ee", "stroke": "#1d9e75", "rx": 60}

# Fun blocks every mission gets. They change what the stage shows and plays,
# never the science, so the checker ignores them.
FUN_BLOCKS = ["say", "cell_color", "play_sound"]

# The blocks almost every mission gets. Missions add extras with  + [...]
# (e.g. "make_messenger" only appears in missions that have messengers).
BASIC_BLOCKS = ["when_flag", "when_on", "release_signal", "turns_on", "turns_off",
                "cell_does", "break_part"] + FUN_BLOCKS

# -----------------------------------------------------------------------------
# The missions. MISSIONS is a dictionary: the key is the mission number, the
# value is that mission's settings.
# -----------------------------------------------------------------------------
MISSIONS = {
    # =========================================================================
    # MISSION 1: adrenaline makes the heart race.
    # Teaches: a signal pathway (a chain of parts turning each other on), and
    # amplification (one helper makes LOTS of messengers).
    # Answer: adrenaline -> doorbell -> helper -> 10 messengers -> on switch
    #         -> cell makes the heart beat faster
    # =========================================================================
    1: {
        "title": "The Scary Surprise",
        "question": "Why does your heart pound when you get scared?",
        "cell": ANIMAL_CELL,
        # Each part's KEY (like "receptor") is the name the code uses. Students
        # never see it; they see "label" and "stage_label" instead.
        "parts": {
            # role "signal" = comes from outside the cell; drawn above it (y=30).
            "adrenaline": {"label": "adrenaline", "role": "signal", "shape": "circle",
                           "x": 200, "y": 30, "color": SIGNAL},
            # y=73 puts the doorbell right on the cell's top edge.
            "receptor": {"label": "doorbell (receptor)", "stage_label": "doorbell",
                         "shape": "rect", "x": 200, "y": 73, "color": RECEPTOR,
                         "label_side": "above_right"},
            "g_protein": {"label": "helper (G protein)", "stage_label": "helper",
                          "shape": "circle", "x": 140, "y": 125, "color": RELAY,
                          "label_side": "left"},
            # shape "dots" = drawn as one dot per messenger, so "make 10" shows 10 dots.
            "camp": {"label": "messengers (cAMP)", "stage_label": "messengers", "shape": "dots",
                     "x": 125, "y": 160, "color": MESSENGER},
            "kinase": {"label": "on switch (kinase)", "stage_label": "on switch", "shape": "pac",
                       "x": 315, "y": 215, "color": SWITCH, "label_side": "below"},
        },
        "outputs": {
            "release_sugar": {"label": "release sugar for energy", "icon": "\U0001F36C",
                              "stage_label": "sugar for energy", "x": 60, "y": 280},
            "speed_up_heart": {"label": "make the heart beat faster", "icon": "❤️",
                               "stage_label": "heart races", "x": 215, "y": 285, "beat": True},
        },
        "blocks": BASIC_BLOCKS + ["make_messenger"],
        "chain": ["adrenaline", "receptor", "g_protein", "camp", "kinase"],
        # One test: run the script as-is. The heart must race. If it doesn't,
        # give a "the message stopped at ___" hint.
        "checks": [
            {"drop": [], "want": ["speed_up_heart"], "hint": "detective"},
        ],
        "required": [],
        "success": "You did it! Adrenaline made the heart race.",
    },

    # =========================================================================
    # MISSION 2: insulin makes a muscle cell pull sugar in from the blood.
    # Teaches: a DIFFERENT signal with its own doorbell, but the same plan.
    # The cell's answer is to move "sugar doors" (GLUT4) to its surface.
    # =========================================================================
    2: {
        "title": "Sugar Rush",
        "question": "How does sugar get out of your blood and into your cells?",
        "cell": ANIMAL_CELL,
        "parts": {
            "insulin": {"label": "insulin", "role": "signal", "shape": "circle",
                        "x": 200, "y": 30, "color": SIGNAL},
            "insulin_receptor": {"label": "insulin doorbell (receptor)",
                                 "stage_label": "insulin doorbell", "shape": "rect",
                                 "x": 200, "y": 73, "color": RECEPTOR, "label_side": "above_right"},
            "relay": {"label": "helper (IRS)", "stage_label": "helper",
                      "shape": "circle", "x": 150, "y": 130, "color": RELAY, "label_side": "left"},
            "akt": {"label": "on switch (Akt)", "stage_label": "on switch", "shape": "pac",
                    "x": 270, "y": 170, "color": SWITCH, "label_side": "below"},
            "glut4": {"label": "sugar door (GLUT4)", "stage_label": "sugar door", "shape": "rect",
                      "x": 200, "y": 302, "color": GENE, "label_side": "above_right"},
        },
        "outputs": {
            "soak_up_sugar": {"label": "pull sugar in from the blood", "icon": "\U0001F36C",
                              "stage_label": "sugar pulled in", "x": 60, "y": 270},
        },
        "blocks": BASIC_BLOCKS,
        "chain": ["insulin", "insulin_receptor", "relay", "akt", "glut4"],
        "checks": [
            {"drop": [], "want": ["soak_up_sugar"], "hint": "detective"},
        ],
        "required": [],
        "success": "You did it! The sugar doors opened and the cell pulled sugar in.",
    },

    # =========================================================================
    # MISSION 3: a medicine (beta blocker) keeps the heart calm.
    # Teaches: the "turns OFF" block, and how medicines can work by turning
    # off one step in a chain.
    # Uses TWO tests so students can't pass by deleting the whole chain.
    # =========================================================================
    3: {
        "title": "Calm Down",
        "question": "How can a medicine slow down a racing heart?",
        "cell": ANIMAL_CELL,
        "parts": {
            "adrenaline": {"label": "adrenaline", "role": "signal", "shape": "circle",
                           "x": 250, "y": 30, "color": SIGNAL},
            "beta_blocker": {"label": "medicine (beta blocker)", "stage_label": "medicine",
                             "role": "signal", "shape": "pill", "x": 120, "y": 30,
                             "color": BLOCKER, "label_side": "left"},
            "receptor": {"label": "doorbell (receptor)", "stage_label": "doorbell",
                         "shape": "rect", "x": 200, "y": 73, "color": RECEPTOR,
                         "label_side": "above_right"},
            "g_protein": {"label": "helper (G protein)", "stage_label": "helper",
                          "shape": "circle", "x": 140, "y": 125, "color": RELAY,
                          "label_side": "left"},
            "camp": {"label": "messengers (cAMP)", "stage_label": "messengers", "shape": "dots",
                     "x": 125, "y": 160, "color": MESSENGER},
            "kinase": {"label": "on switch (kinase)", "stage_label": "on switch", "shape": "pac",
                       "x": 315, "y": 215, "color": SWITCH, "label_side": "below"},
        },
        "outputs": {
            "speed_up_heart": {"label": "make the heart beat faster", "icon": "❤️",
                               "stage_label": "heart races", "x": 215, "y": 285, "beat": True},
        },
        "blocks": BASIC_BLOCKS + ["make_messenger", "block_part"],
        "chain": ["adrenaline", "receptor", "g_protein", "camp", "kinase"],
        "checks": [
            # 1. Without the medicine, the pathway must work (so they can't just delete it).
            {"drop": ["release:beta_blocker"], "want": ["speed_up_heart"], "hint": "detective",
             "intro": "First, build the chain so adrenaline makes the heart race. "},
            # 2. With the medicine, the heart must stay calm.
            {"drop": [], "not_want": ["speed_up_heart"],
             "hint": "The heart is still racing! Did you send in the medicine under "
                     "“when Go clicked”? What should the medicine turn off?"},
        ],
        # The medicine must turn off the DOORBELL specifically, because that's
        # how real beta blockers work. (Turning off another part would calm the
        # heart too, but it wouldn't be the right science.)
        "required": [
            {"rule": {"trigger": "beta_blocker", "type": "block", "target": "receptor"},
             "hint": "The heart calmed down, but that's not how this medicine works. "
                     "Real beta blockers turn off the doorbell (receptor). Try that instead."},
        ],
        "success": "You did it! The medicine plugged the doorbell, so adrenaline couldn't "
                   "ring it, and the heart stayed calm.",
    },

    # =========================================================================
    # MISSION 4: a bacterium only uses its milk-sugar recipe (the lac gene)
    # when milk sugar is around.
    # Teaches: parts that start ON (the lock and the recipe), and a signal that
    # works by turning OFF a lock. In real biology this is the "lac operon".
    # Answer: milk sugar turns off the lock, the lock turns off the recipe,
    #         the recipe turns on the sugar cutter, the cell eats.
    # =========================================================================
    4: {
        "title": "The Milk Sugar Switch",
        "question": "How does a bacterium know when to make a tool?",
        "cell": {"fill": "#eaf3de", "stroke": "#639922", "rx": 110},
        "parts": {
            "lactose": {"label": "milk sugar (lactose)", "stage_label": "milk sugar",
                        "role": "signal", "shape": "circle", "x": 200, "y": 30, "color": SIGNAL},
            # starts_on: the lock and the recipe are already working before Go.
            "repressor": {"label": "lock (repressor)", "stage_label": "lock",
                          "shape": "circle", "x": 200, "y": 170, "color": BLOCKER,
                          "starts_on": True},
            "lac_gene": {"label": "recipe (lac gene)", "stage_label": "recipe", "shape": "gene",
                         "x": 200, "y": 200, "color": GENE, "starts_on": True,
                         "label_side": "below"},
            "enzyme": {"label": "sugar cutter (enzyme)", "stage_label": "sugar cutter",
                       "shape": "pac", "x": 310, "y": 110, "color": SWITCH, "label_side": "below"},
        },
        "outputs": {
            "digest_lactose": {"label": "eat the milk sugar", "icon": "\U0001F37D️",
                               "stage_label": "milk sugar eaten", "x": 70, "y": 270},
        },
        "blocks": BASIC_BLOCKS + ["block_part"],
        "chain": ["lactose", "lac_gene", "enzyme"],
        # Two tests: WITH milk sugar the bacterium must eat; WITHOUT milk sugar it
        # must NOT (making the sugar cutter for nothing wastes energy).
        "checks": [
            {"drop": [], "want": ["digest_lactose"],
             "hint": "There's milk sugar, but the bacterium isn't eating it. Follow the chain: "
                     "milk sugar turns off the lock → the recipe is free → it makes "
                     "the sugar cutter → the bacterium eats."},
            {"drop": ["release:lactose"], "not_want": ["digest_lactose"],
             "hint": "There's no milk sugar, but the bacterium is still making the sugar cutter. "
                     "That wastes energy! What should keep the recipe turned off?"},
        ],
        "required": [
            {"rule": {"trigger": "repressor", "type": "block", "target": "lac_gene"},
             "hint": "Use the lock! When the lock is ON, it should turn off the recipe."},
            {"rule": {"trigger": "lactose", "type": "block", "target": "repressor"},
             "hint": "Milk sugar is the key! When milk sugar is ON, it should turn off the lock."},
        ],
        "success": "You did it! Milk sugar took the lock off the recipe, so the bacterium only "
                   "makes its sugar cutter when there's food to eat.",
    },

    # =========================================================================
    # MISSION 5: a switch stuck ON makes a cell split out of control (cancer).
    # Teaches: the "stuck ON" mutation.
    # Uses THREE tests: the healthy cell splits WITH a signal, the healthy cell
    # does NOT split without one, and the mutated cell splits anyway.
    # =========================================================================
    5: {
        "title": "Out of Control",
        "question": "What happens when a cell's grow switch gets stuck ON?",
        "cell": ANIMAL_CELL,
        "parts": {
            "growth_signal": {"label": "grow signal", "role": "signal", "shape": "circle",
                              "x": 200, "y": 30, "color": SIGNAL},
            "gf_receptor": {"label": "grow doorbell (receptor)", "stage_label": "grow doorbell",
                            "shape": "rect", "x": 200, "y": 73, "color": RECEPTOR,
                            "label_side": "above_right"},
            "ras": {"label": "relay switch (Ras)", "stage_label": "relay switch", "shape": "circle",
                    "x": 150, "y": 135, "color": RELAY, "label_side": "left"},
            "mapk": {"label": "split switch (MAP kinase)", "stage_label": "split switch",
                     "shape": "pac", "x": 290, "y": 180, "color": SWITCH, "label_side": "below"},
        },
        "outputs": {
            "divide": {"label": "split into two cells", "icon": "\U0001F9EB",
                       "stage_label": "cell splits in two", "x": 70, "y": 270},
        },
        "blocks": BASIC_BLOCKS + ["stuck_on"],
        "chain": ["growth_signal", "gf_receptor", "ras", "mapk"],
        "checks": [
            # 1. The healthy pathway works when the grow signal is there.
            {"drop": ["mutations"], "want": ["divide"], "hint": "detective",
             "intro": "First, build a healthy cell that splits when it gets the grow signal. "},
            # 2. A healthy cell does NOT split without a signal.
            {"drop": ["release:growth_signal", "mutations"], "not_want": ["divide"],
             "hint": "A healthy cell should only split when it gets a grow signal. "
                     "Is something turning on without the signal?"},
            # 3. With a stuck switch, the cell splits even without a signal.
            {"drop": ["release:growth_signal"], "want": ["divide"],
             "hint": "Your healthy cell works! Now add a mistake: under “when Go "
                     "clicked”, add a “stuck ON” block. Which switch gets "
                     "stuck ON in many cancers?"},
        ],
        "required": [],
        "success": "You did it! With a switch stuck ON, the cell keeps splitting, even with "
                   "no grow signal. That's how many cancers start.",
    },
}


# -----------------------------------------------------------------------------
# What the browser is allowed to see
# -----------------------------------------------------------------------------
def client_view(mission_id):
    """The parts of a mission the browser needs to draw the page.

    This deliberately leaves OUT the checks, hints and required rules. Anything
    we send to the browser, a curious student could read (press F12!), so the
    answers stay on the server."""
    mission = MISSIONS[mission_id]
    return {
        "id": mission_id,
        "title": mission["title"],
        "cell": mission["cell"],
        "parts": mission["parts"],
        "outputs": mission["outputs"],
        "blocks": mission["blocks"],
    }
