# Signal Snap: Design

**By:** Kyna Patel and Pragathi Kasani-Akula. We were partners for the whole project and worked on every part together.

## 1. Overview

Signal Snap is a Flask app with a thin JavaScript front end. The browser handles everything visual (the block editor and the animated cell). The Python server handles everything scientific (simulating the cell and deciding whether a mission is solved).

```
 BROWSER                                              SERVER (Flask)
 ────────────────────────────────────                 ─────────────────────────────────────
 templates/mission.html  (one page, all missions)
   ├─ static/blocks.js   Blockly editor
   │      scriptToRules() ── rules (JSON) ──POST /simulate/<n>──►  app.py  run_simulation()
   │                                                              ├─ simulate.validate()
   ├─ static/stage.js    animates steps ◄── {steps, result, next} ├─ simulate.simulate()
   │                                                              └─ checker.check()
   └─ static/guide.js    "Show next step" hints                         ▲
                                                                        │ mission data
 templates/guides/<n>.html  (student guide text)               missions.py  MISSIONS
```

**What each file is responsible for:**

- **`app.py`** has three routes. `/` redirects to `/mission/1`. `/mission/<int:mission_id>` renders `mission.html` with that mission's data. `/simulate/<int:mission_id>` (POST) receives the student's rules as JSON, validates and simulates them, checks the result, and returns `{"steps": [...], "result": {...}, "next": n}`. It contains no science itself.
- **`missions.py`** holds a single dictionary, `MISSIONS`, keyed by mission number. Each mission lists its `parts` (characters, with kid-friendly `label`s and stage coordinates), its `outputs` (what the cell can do), which `blocks` appear in the palette, its `chain` (the correct order, used for hints), its `checks` and `required` rules (how to win), and its `success` message. `client_view()` returns only the fields the browser needs, so the answers and hints never leave the server.
- **`simulate.py`** is the engine. `validate()` rejects malformed rules. The `Cell` class sorts rules into lookup tables (`activators`, `blockers`, `broken`, `stuck`, `output_rules`, `fun_rules`). `Cell.update()` computes one tick, and `simulate()` runs ticks until the cell stops changing, returning one snapshot per tick.
- **`checker.py`**: `check()` runs the script under each of the mission's test scenarios (using `drop_rules()` to remove, say, the medicine) and returns pass or fail plus one hint. `detective_hint()` generates "the message stopped at the ___" hints from the mission's `chain`.
- **`static/blocks.js`** defines every block in `BLOCK_DEFINITIONS`, registers only the current mission's blocks with Blockly, and implements `scriptToRules()`, which walks each `when …` stack and emits one `{trigger, action}` rule per block underneath it.
- **`static/stage.js`** draws the cell from mission data (`drawStage()`, `drawPart()`), posts rules in `runScript()`, schedules one `showStep()` per snapshot with `setTimeout`, then calls `showResult()`. It also handles the "Looks & sounds" blocks (`showFun()`, `playSound()`).
- **`test_simulate.py`** has 21 tests, plus `SOLUTIONS`, the answer key for every mission.

**The data that flows between them.** A **rule** is `{"trigger": "receptor", "action": {"type": "turn_on", "target": "g_protein"}}`, meaning *when the doorbell is ON, the helper turns ON*. The trigger `"flag"` means the Go button. A **step** is a snapshot: `{"levels": {...}, "turned_on": [...], "blocked": [...], "outputs": [...], "fun": [...]}`.

## 2. Key design decisions

### Decision 1: Simulate and check on the server, not in the browser

**What we chose:** the browser only sends rules and animates results. The simulation (`simulate.py`) and grading (`checker.py`) run in Python on the server.

**Alternatives:** we could have written the whole app in JavaScript, with no server at all. That would be faster (no network round trip when Go is pressed), and it could be hosted as plain static files.

**Why we chose the server:**
- **The answers stay hidden.** Anything sent to the browser can be read by pressing F12. `client_view()` sends parts and blocks, but not `checks`, `required` or hints, so students can't read the answers.
- **It's easier to test.** The engine is plain Python functions, so `test_simulate.py` can run every mission's solution and common mistakes without a browser.
- **It builds on what we learned in CS50:** Flask routes, JSON and validating input.

**Tradeoffs:** the app needs a running server, and every press of Go makes a request. Some lists also have to be kept in sync by hand in two languages. For example, the color choices exist as `COLOR_CHOICES` in `blocks.js` and as `CELL_COLORS` in `simulate.py`. If they disagree, the server rejects the block. We accepted this because `validate()` turns any mismatch into a clear error instead of a crash.

### Decision 2: Model the cell as an on/off network that updates every part at once

**What we chose:** every part has a level (0 means OFF, 1 or more means ON). On each tick, `Cell.update()` computes every part's new level from the previous tick's levels:

> ON if (an activator is ON, or the part `starts_on`) **and** no blocker is ON. Broken parts are always OFF, and stuck parts are always ON.

Before Go is pressed, `simulate()` lets the cell settle into a resting state. After Go, it records a snapshot each tick, and stops when nothing changes or a state repeats (tracked in the `seen` set), with a hard cap of `MAX_STEPS = 20`.

**Alternatives:**
- **Our first version was event-driven:** each rule fired once, when its trigger first turned on. That was simpler, but it couldn't express "keep this OFF *while* that is ON", which Missions 3–5 need (medicines, a lock on a gene, mutations).
- **A continuous model** (differential equations with concentrations and rates) would be more realistic. But it would take much longer to build, and numbers like "0.37 µM of cAMP" mean nothing to a 10-year-old.

**Why we chose it:** updating all parts at once makes the message travel exactly one link per tick, which turns directly into an animation students can follow. Turning something OFF is just one more condition in `update()`. The only number students see is how many messengers there are, so "make 10" vs "make 30" shows amplification.

**Tradeoffs:** there's no real timing or concentration, so every link takes the same time. A script where two parts switch each other on and off can flicker forever, which is why we added loop detection and `MAX_STEPS`.

### Decision 3: Keep everything mission-specific in data (`missions.py`)

**What we chose:** one template (`mission.html`), one engine and one checker serve all five missions. Everything that differs (characters, stage coordinates, palette blocks, tests, hint text) is data in `MISSIONS`.

**Alternative:** a separate HTML page and JavaScript file for each mission. That would be easier for the first mission, but it would mean copying the same code five times.

**Why:** adding a mission means adding a dictionary entry and a guide file, with no code changes. Fixing a bug in `update()` fixes it everywhere. When we rewrote all the text for ages 10–12, almost every change was in `missions.py` and the guides, not in the code.

**Tradeoffs:** `missions.py` is long, and the stage coordinates (`x`, `y`, `label_side`) were tuned by hand until labels stopped overlapping.

### Decision 4: Check missions with several scenarios, and give one hint at a time

**What we chose:** each mission lists `checks`. Each check removes some rules (`drop`) and states which outputs the cell must (`want`) or must not (`not_want`) produce. Mission 3 has two checks: without the medicine the heart must race, and with it the heart must stay calm. Mission 5 has three. `check()` runs them in order, and the first failure returns its hint. Some missions also have `required` rules. Mission 3 requires that the medicine turn off the **receptor**, because that's how real beta blockers work.

**Alternatives:**
- **Check only the final result.** Students could "solve" Mission 3 by deleting every block (no blocks means no racing heart).
- **Compare the script to the exact answer.** That's too strict, because many scripts are correct (blocks can be in any order, and messengers can be 10 or 30).

**Why:** scenarios test *behavior*, the way a scientist runs an experiment with and without a variable. One hint at a time keeps students thinking instead of copying.

**Tradeoff:** the `required` rule rejects some scripts that work but aren't scientifically accurate, such as a medicine that turns off the helper. We chose accuracy, and the hint explains why.

### Decision 5: Keep the "fun" blocks separate from the science

The `say`, `cell turns ___` and `play sound` blocks become rules with types in `FUN_ACTIONS`. `Cell` stores them in `fun_rules`, separate from everything else, so they can never change which parts turn on. That means they can't help a student pass. `test_fun_blocks_dont_change_the_science` checks this. Speech text is cut to 40 characters on the server (in `validate_fun()`), instead of being rejected, so a chatty student never sees an error. The sounds are generated with the Web Audio API in `playSound()`, so the project has no audio files to manage.

### What we left out

Our plan included logins with saved projects, a "Science mode" toggle that switches between kid names and science names, an AI "Ask a scientist" helper, and a 3D protein viewer. We cut them to spend our time on five complete missions and age-appropriate content. Logging in mattered less, since each mission takes a few minutes. We also left out an AI helper for kids on purpose: a chatbot for 10–12-year-olds needs safety controls we didn't have time to build properly.

## 3. A challenge we overcame

### Making the missions understandable for middle schoolers

**The symptom:** our first working version of all five missions was too hard for our audience. When we went back through the missions reading them from a 10–12-year-old's point of view, we kept hitting textbook vocabulary. The blocks said things like `release adrenaline`, `G protein turns ON` and `cell does speed up heartbeat`, the hints said *"The signal stopped at the receptor"*, and the guides were long paragraphs about receptors, second messengers, kinases and repressors. A middle schooler would get stuck on the words before ever getting to the biology.

**Finding the cause:** the problem wasn't the logic. The simulation and checker worked fine. It was that we had written everything the way *we* learned it in college biology. Each mission asked students to learn several new science words **and** a new kind of programming at the same time. The science words were doing nothing for the student: knowing the word "G protein" doesn't help you understand that it passes a message along. What matters is its *job*.

**The fix:** we renamed every character after an everyday object that does the same job, and kept the real science word in brackets so the biology stays accurate:

| Science name | Everyday name | Why it fits |
|---|---|---|
| receptor | doorbell | sits in the cell's outer "wall" and gets "rung" by a signal outside |
| G protein / IRS | helper | hears the doorbell and passes the news inside |
| cAMP | messengers | many small runners that spread the message (amplification) |
| kinase | on switch | flips on and tells the cell to act |
| GLUT4 | sugar door | literally a channel that lets sugar into the cell |
| repressor | lock | sits on the gene so it can't be read |
| lac gene | recipe | the instructions for making something |
| β-galactosidase (enzyme) | sugar cutter | the tool that chops up milk sugar |
| beta blocker | medicine | plugs the doorbell |

Because all mission content lives in `missions.py` (Decision 3), this was mostly a change to data, not code. Each part got a `label` with both names, used in the block dropdowns ("doorbell (receptor)"), and a short `stage_label` drawn on the cell ("doorbell"). We also:
- **Reworded the blocks** in `BLOCK_DEFINITIONS` in `blocks.js`: `release` became `send in`, `cell does` became `cell will`, and we added `___ turns OFF` as a friendlier version of `block`.
- **Rewrote the hints** in `detective_hint()` in `checker.py` and the hint strings in `missions.py`, e.g. *"The message stopped at the doorbell. What should the doorbell turn on next?"*
- **Rewrote all five guides** in `templates/guides/` with short sentences, a "Meet the team" list, and one-step-at-a-time hints. A rough reading-level estimate put the new guides well below a 5th-grade level.

**Keeping it scientifically accurate:** simplifying can easily turn into getting things wrong. Wherever an analogy or shortcut leaves something out, the guide's "Did you know?" box says so. For example, Mission 1 explains that heart cells and liver cells really do these jobs separately, and Mission 4 explains that a slightly changed form of milk sugar is what actually removes the lock. We also changed "germ" to "bacterium" in Mission 4, because most gut bacteria don't make people sick.

### A technical bug: Mission 4's one-tick glitch

Mission 4 needs parts that are already working before Go is pressed (the lock sits on the recipe). When we traced the ticks by hand while designing it, working through it with Claude, we found that a *correct* script would fail the "no milk sugar" check. At tick 0 everything was OFF, so at tick 1 the lock and the recipe turned on **at the same time**, and for one tick the recipe was ON with no lock. That turned on the sugar cutter. This is a side effect of updating every part at once (Decision 2). The fix matches the real biology: before Go is pressed, `simulate()` runs `update()` with `flag_on=False` until the cell settles into its resting state (lock ON, recipe OFF), and the Go run starts from there. `test_resting_state_repressor_on_gene_off` checks that this keeps working.

## 4. Looking back

**What we'd do differently:**
- **Build it ourselves step by step from the start,** using AI to explain rather than to write whole files. We understood the code much better after asking for explanations and making changes ourselves than when it first arrived finished.
- **Test with real 10–12-year-olds early.** We rewrote all the text for that age group late in the project. Watching a real student would have shown us which words and steps confuse them.
- **Develop in cs50.dev the whole time.** Running it on Windows caused setup problems: `flask` wasn't recognized until we used `py -m flask run`, and "Extract All" put the project in a folder inside a folder. We added Windows steps to the README so staff don't hit the same problems.
- **Bundle Blockly with the project** instead of loading it from `unpkg.com`, so the app works without internet (useful in classrooms with poor connections).

**What we'd add with more time:**
- Logins and saved scripts (a `users` table and a `projects` table storing each script as JSON), so students can continue later and teachers can see progress.
- The Science mode toggle, to show the real names (receptor, G protein, cAMP) once students are ready.
- More missions: feedback loops (blood sugar control), photosynthesis, the immune system.
- A `wait` block and a continuous model for older students.
- Keyboard and screen-reader support for the block editor.

## 5. AI disclosure

**Tools:** we used only **Claude** (an AI assistant made by Anthropic), through the Claude app. We didn't use any other AI tools.

**What we used it for:** brainstorming project ideas, researching existing tools, planning a timeline, **writing the code**, writing and simplifying the student guides, debugging our Windows setup, adding explanatory comments, explaining the code to us, and drafting this README and DESIGN document.

**Representative examples:**

1. **Brainstorming, mostly rejected.** We asked for CS + biology project ideas that use AI. Claude suggested protein-structure tools (for example, an app that predicts where to attach a tag to a protein using AlphaFold data). We **rejected** these as too niche, asked for something less specialized but still biological, and ended up with our own idea: a Scratch-style app where students drag pathway parts to understand a biological process. We then asked whether tools like this already exist. Claude found Cell Collective, Netflux and StarLogo Nova, and we **used** that to define what's different about ours: none of them combine Scratch-style blocks, real pathway simulation and an animated cell for middle schoolers.
2. **Code generation, used and then expanded.** We asked Claude to write the first week's build (a Flask app, Blockly blocks, the simulation engine and an animated Mission 1). We **used** it and ran it, and when we got stuck it walked us through running it on Windows. We then asked it to add four more missions, which led to the current structure (`missions.py`, `checker.py`, the multi-scenario checks). Finally, we asked it to simplify all the text for ages 10–12 and add more blocks, which added the `turns OFF`, `say`, `cell turns ___` and `play sound` blocks. <!-- TODO: describe any changes YOU made to the code, e.g. adding a new color or sound -->
3. **Understanding the code, used to learn.** Because we're required to explain every part of the project, we asked Claude to explain each file in plain language and to add comments throughout. We **used** these to study the code, and then made our own small changes to check our understanding. <!-- TODO: name them -->

**Substantially AI-generated parts:** almost all of the code (`app.py`, `missions.py`, `simulate.py`, `checker.py`, `test_simulate.py`, everything in `static/`, and `templates/mission.html`) and the student guides in `templates/guides/` were generated by Claude, based on our requests, decisions and feedback. Each of those files has an AI citation comment at the top. This README and DESIGN document were drafted with Claude and then edited by us.

**What we did:** the two of us came up with the idea together after brainstorming (see example 1), chose the audience (middle schoolers learning cell signaling), decided the direction (a Scratch-style app, broad rather than niche, ages 10–12, scientifically accurate), set the scope and what to leave out, asked for the features, ran and tested the app, and studied the code until we could explain it.

**How we worked as partners:** we did the whole project together. We worked on all of the code collaboratively over **VS Code Live Share**, taking turns at the keyboard on each of our laptops, so both of us were involved in every file and every decision.
