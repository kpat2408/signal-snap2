"""
test_simulate.py — automatic tests. Run them with:
    python test_simulate.py        (on Windows:  py test_simulate.py)

=============================================================================
WHAT TESTS ARE FOR
=============================================================================
A test is a tiny program that checks one thing and complains loudly if it's
wrong. Every function below whose name starts with "test_" is one test. Each
uses `assert`, which means "this MUST be true, or stop with an error".

Run these after ANY change. If every line says "passed:", you didn't break
anything. If one fails, it tells you exactly which behavior broke.

=============================================================================
WHAT'S IN HERE
=============================================================================
    SOLUTIONS        the correct script for every mission (the answer key)
    Engine tests     does simulate.py run the cell correctly?
    Checker tests    does every correct answer pass, and does every common
                     mistake get the RIGHT hint?
    Fun block tests  do say / color / sound work, without changing the science?

# AI CITATION: This file was generated with the help of Claude (an AI assistant
# made by Anthropic), then reviewed, tested and edited by
# Kyna Patel and Pragathi Kasani-Akula.
# See the "AI disclosure" section of DESIGN.md for details.
"""

from checker import check
from missions import MISSIONS
from simulate import RuleError, simulate


# A shortcut so the tests below are easier to read. Instead of typing the whole
# dictionary every time, we write: rule("flag", "turn_on", "adrenaline").
def rule(trigger, kind, target, amount=1):
    """Short way to write one rule, e.g. rule("flag", "turn_on", "adrenaline")."""
    return {"trigger": trigger, "action": {"type": kind, "target": target, "amount": amount}}


# The answer key: the correct rules for each mission, exactly as blocks.js
# would send them. Read each list top to bottom like a script:
#   rule("flag", "turn_on", "adrenaline")  means  when Go clicked -> send in adrenaline
SOLUTIONS = {
    1: [rule("flag", "turn_on", "adrenaline"),
        rule("adrenaline", "turn_on", "receptor"),
        rule("receptor", "turn_on", "g_protein"),
        rule("g_protein", "make", "camp", 10),
        rule("camp", "turn_on", "kinase"),
        rule("kinase", "cell_does", "release_sugar"),
        rule("kinase", "cell_does", "speed_up_heart")],
    2: [rule("flag", "turn_on", "insulin"),
        rule("insulin", "turn_on", "insulin_receptor"),
        rule("insulin_receptor", "turn_on", "relay"),
        rule("relay", "turn_on", "akt"),
        rule("akt", "turn_on", "glut4"),
        rule("glut4", "cell_does", "soak_up_sugar")],
    3: [rule("flag", "turn_on", "adrenaline"),
        rule("flag", "turn_on", "beta_blocker"),
        rule("beta_blocker", "block", "receptor"),
        rule("adrenaline", "turn_on", "receptor"),
        rule("receptor", "turn_on", "g_protein"),
        rule("g_protein", "make", "camp", 10),
        rule("camp", "turn_on", "kinase"),
        rule("kinase", "cell_does", "speed_up_heart")],
    4: [rule("flag", "turn_on", "lactose"),
        rule("lactose", "block", "repressor"),
        rule("repressor", "block", "lac_gene"),
        rule("lac_gene", "turn_on", "enzyme"),
        rule("enzyme", "cell_does", "digest_lactose")],
    5: [rule("flag", "turn_on", "growth_signal"),
        rule("flag", "stuck_on", "ras"),
        rule("growth_signal", "turn_on", "gf_receptor"),
        rule("gf_receptor", "turn_on", "ras"),
        rule("ras", "turn_on", "mapk"),
        rule("mapk", "cell_does", "divide")],
}


# Another shortcut: a copy of `rules` with some rules removed. Used to make
# "wrong" scripts, e.g. the right answer minus one block.
def without(rules, *unwanted):
    return [r for r in rules if r not in unwanted]


# ---- Engine -----------------------------------------------------------------

# Checks that the message moves ONE link per tick, that "make 10" really makes
# 10 messengers, and that the cell does both of its actions.
def test_signal_moves_one_link_per_step():
    steps = simulate(SOLUTIONS[1], MISSIONS[1])
    assert [s["turned_on"] for s in steps[1:6]] == [
        ["adrenaline"], ["receptor"], ["g_protein"], ["camp"], ["kinase"]]
    assert steps[-1]["levels"]["camp"] == 10, "amplification: 10 messengers"
    assert steps[-1]["outputs"] == ["release_sugar", "speed_up_heart"]


def test_broken_part_stays_off():
    last = simulate(SOLUTIONS[1] + [rule("flag", "break", "receptor")], MISSIONS[1])[-1]
    assert last["levels"]["receptor"] == 0
    assert last["outputs"] == []


def test_resting_state_repressor_on_gene_off():
    # Before and right after Go, the repressor sits on the gene.
    first = simulate(SOLUTIONS[4], MISSIONS[4])[0]
    assert first["levels"]["repressor"] == 1 and first["levels"]["lac_gene"] == 0
    assert "lac_gene" in first["blocked"]


# A part that turns ITSELF off would flicker forever. This checks that the
# engine's loop catcher stops it within 20 ticks.
def test_loop_ends():
    loop = [rule("flag", "turn_on", "receptor"),
            rule("receptor", "block", "receptor")]   # a part that switches itself off
    assert len(simulate(loop, MISSIONS[1])) <= 20


def test_bad_input_rejected():
    for bad in ["not a list",
                [rule("banana", "turn_on", "kinase")],
                [rule("flag", "make", "camp", 999)],
                [rule("flag", "cell_does", "explode")],
                [rule("flag", "turn_on", "lactose")]]:   # not a Mission 1 part
        try:
            simulate(bad, MISSIONS[1])
        except RuleError:
            continue
        raise AssertionError(f"should have rejected {bad!r}")


# ---- Checker: every solution passes -----------------------------------------

def test_all_solutions_pass():
    for mission_id, rules in SOLUTIONS.items():
        result = check(rules, MISSIONS[mission_id])
        assert result["passed"], f"mission {mission_id}: {result['message']}"


# ---- Checker: common mistakes get the right hint ----------------------------
# Each test below makes one realistic mistake and checks that the student gets
# a hint about THAT mistake (we look for a few words from the hint).

def test_m1_missing_link():
    rules = without(SOLUTIONS[1], rule("receptor", "turn_on", "g_protein"))
    result = check(rules, MISSIONS[1])
    assert not result["passed"] and "stopped at the doorbell" in result["message"]


def test_m2_missing_output():
    rules = without(SOLUTIONS[2], rule("glut4", "cell_does", "soak_up_sugar"))
    assert "didn't do anything" in check(rules, MISSIONS[2])["message"]


def test_m3_no_drug():
    rules = without(SOLUTIONS[3], rule("flag", "turn_on", "beta_blocker"))
    assert "still racing" in check(rules, MISSIONS[3])["message"]


def test_m3_cheat_by_deleting_pathway():
    rules = [rule("flag", "turn_on", "adrenaline"), rule("flag", "turn_on", "beta_blocker")]
    result = check(rules, MISSIONS[3])
    assert not result["passed"] and result["message"].startswith("First, build the chain")


def test_m3_blocks_wrong_part():
    rules = without(SOLUTIONS[3], rule("beta_blocker", "block", "receptor")) + [
        rule("beta_blocker", "block", "kinase")]
    assert "turn off the doorbell" in check(rules, MISSIONS[3])["message"]


def test_m4_no_repressor_wasteful():
    rules = without(SOLUTIONS[4], rule("repressor", "block", "lac_gene"))
    assert "wastes energy" in check(rules, MISSIONS[4])["message"]


def test_m4_lactose_doesnt_free_gene():
    rules = without(SOLUTIONS[4], rule("lactose", "block", "repressor"))
    assert "isn't eating it" in check(rules, MISSIONS[4])["message"]


def test_m5_healthy_only():
    rules = without(SOLUTIONS[5], rule("flag", "stuck_on", "ras"))
    assert "stuck ON" in check(rules, MISSIONS[5])["message"]


def test_m5_divides_without_signal():
    # Wiring Go straight to the kinase means a healthy cell divides with no signal.
    rules = without(SOLUTIONS[5], rule("flag", "stuck_on", "ras")) + [
        rule("flag", "turn_on", "mapk")]
    assert "only split when it gets a grow signal" in check(rules, MISSIONS[5])["message"]


def test_m5_stuck_receptor_also_counts():
    rules = without(SOLUTIONS[5], rule("flag", "stuck_on", "ras")) + [
        rule("flag", "stuck_on", "gf_receptor")]
    assert check(rules, MISSIONS[5])["passed"]


# ---- Fun blocks (say, color, sound) -----------------------------------------

def test_fun_blocks_show_when_trigger_on():
    rules = SOLUTIONS[1] + [rule("kinase", "say", "My heart is racing!"),
                            rule("kinase", "color", "pink"),
                            rule("flag", "sound", "ding")]
    steps = simulate(rules, MISSIONS[1])
    assert steps[0]["fun"] == [{"type": "sound", "value": "ding", "id": 2}]
    last = [f["type"] for f in steps[-1]["fun"]]
    assert last == ["say", "color", "sound"]


def test_fun_blocks_dont_change_the_science():
    fun = [rule("flag", "say", "hi"), rule("flag", "color", "blue"), rule("flag", "sound", "pop")]
    for mission_id, rules in SOLUTIONS.items():
        assert check(rules + fun, MISSIONS[mission_id])["passed"]
    # ...and they can't fake a solution either.
    assert not check(fun, MISSIONS[1])["passed"]


def test_say_text_is_trimmed():
    steps = simulate([rule("flag", "say", "  " + "a" * 100)], MISSIONS[1])
    assert steps[0]["fun"][0]["value"] == "a" * 40


def test_bad_fun_values_rejected():
    for bad in [rule("flag", "color", "plaid"), rule("flag", "sound", "explosion"),
                rule("flag", "say", 42)]:
        try:
            simulate([bad], MISSIONS[1])
        except RuleError:
            continue
        raise AssertionError(f"should have rejected {bad!r}")


def test_turns_off_works_like_block():
    # The "turns OFF" block sends the same "block" rule, so Mission 4 passes with it.
    assert check(SOLUTIONS[4], MISSIONS[4])["passed"]


# This part runs when you type "python test_simulate.py". It finds every
# function whose name starts with "test_", runs it, and prints "passed:".
# If an assert fails, Python stops and shows which test broke.
if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("passed:", name)
