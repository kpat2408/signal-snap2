# Signal Snap

**By:** Kyna Patel and Pragathi Kasani-Akula (partners for the whole project)

**Video:** TODO: paste your YouTube link here (public or unlisted)

## Summary

Signal Snap is a Scratch-style web app that teaches kids ages 10–12 how cells talk to each other. Instead of memorizing a textbook diagram, students **snap blocks together to "program" a cell**. For example: *when adrenaline arrives → the doorbell (receptor) turns ON → the helper turns ON → make 10 messengers → the cell makes the heart beat faster*. Then they press **Go** and watch an animated cell run their script, one step at a time.

The app has five missions. Each one teaches a real piece of biology: how adrenaline makes your heart race, how insulin gets sugar into cells, how a medicine can calm a racing heart, how bacteria switch a gene on only when they need it, and how a "stuck ON" switch can make a cell divide out of control (how many cancers start). Students can also run experiments: break a part, make a part stuck ON, and see what changes. When a script doesn't work, the app gives one hint at a time, like *"The message stopped at the doorbell. What should the doorbell turn on next?"*, instead of giving away the answer.

It's for middle-school students and their teachers. Everything students read uses everyday words first, with the science word in brackets, such as "doorbell (receptor)".

## Requirements

- **Python 3.10 or newer** (tested with Python 3.13)
- **Flask** (tested with Flask 3.1). It's installed in the Setup step.
- **An internet connection.** The block editor (Blockly 11) loads from `unpkg.com` when the page opens.
- **A modern web browser** (Chrome, Edge, Firefox or Safari). Turn the volume on to hear the sound blocks.

**Signal Snap runs in cs50.dev**, which already has Python and Flask installed. It also runs on Windows, Mac or Linux with Python installed.

There's no database, no API key and nothing to compile.

## Setup

### In cs50.dev (or a Mac/Linux terminal)

1. Upload `project.zip` to your workspace, make a folder for it, and unzip it there:
   ```
   mkdir signal-snap
   mv project.zip signal-snap/
   cd signal-snap
   unzip project.zip
   ```
2. Check you're in the folder that contains `app.py`:
   ```
   ls
   ```
   You should see `app.py`, `missions.py`, `simulate.py`, `checker.py`, `static` and `templates`. If instead you see a single `signal-snap` folder, run `cd signal-snap` once more.
3. Install Flask:
   ```
   pip install -r requirements.txt
   ```
4. Optional: run the automated tests to confirm everything works:
   ```
   python test_simulate.py
   ```
   Every line should start with `passed:` (21 tests).

### On Windows (PowerShell)

Use the same steps, but put `py -m` in front of `pip` and `flask`:
```
cd signal-snap
py -m pip install -r requirements.txt
py test_simulate.py
```
If Windows' "Extract All" created a folder inside a folder, keep `cd`-ing until `dir` shows `app.py`.

## Configuration

None. Signal Snap has no API keys, environment variables or settings files.

## Running

From inside the folder that contains `app.py`:

```
flask run
```

(On Windows: `py -m flask run`.)

Open the URL that appears (in cs50.dev, click **Open in Browser** in the pop-up, or the link in the terminal). You'll land on **Mission 1: The Scary Surprise**, with three areas:

- **Left:** the block editor, with block categories (Events, Signals, Cell parts, Cell actions, Looks & sounds, Experiments) and one `when Go clicked` block already placed
- **Top right:** the cell, with **Go** and **Stop** buttons
- **Bottom right:** the mission guide (the story, the characters, and hint steps)

Leave the terminal running while you use the app. Press **Ctrl + C** in the terminal to stop it.

**If the stage appears but the block area on the left is empty,** the block editor couldn't load from the internet. Check your connection and refresh.

## Using Signal Snap

### Quick tour: solve Mission 1 (about 2 minutes)

1. **Read the guide** under the cell. It explains the story (a dog scares you and your heart races) and introduces the characters.
2. **Build the script.** Click a category on the left, drag blocks onto the canvas, and snap them together. Each `when ___ is ON` block is a trigger, and the blocks snapped under it run while that part is ON. The full solution:

   | Stack | Blocks |
   |---|---|
   | 1 | `when Go clicked` → `send in adrenaline` |
   | 2 | `when adrenaline is ON` → `doorbell (receptor) turns ON` |
   | 3 | `when doorbell (receptor) is ON` → `helper (G protein) turns ON` |
   | 4 | `when helper (G protein) is ON` → `make 10 messengers (cAMP)` |
   | 5 | `when messengers (cAMP) is ON` → `on switch (kinase) turns ON` |
   | 6 | `when on switch (kinase) is ON` → `cell will make the heart beat faster` (and optionally `cell will release sugar for energy`) |

3. **Press Go.** Each part lights up one after another. Ten orange messenger dots appear, then the heart starts beating. The message under the cell says **"🎉 You did it!"** with a link to Mission 2.

### Things to try

- **See a hint:** delete stack 3 and press Go. The animation stops at the doorbell, and the hint says *"The message stopped at the doorbell. What should the doorbell turn on next?"*
- **Step-by-step help:** in the guide, press **💡 Show next step** to reveal one build step at a time.
- **Experiments:** from *Experiments*, put `🔧 break doorbell (receptor)` under `when Go clicked`. The doorbell shows a red ❌ and the message never gets through.
- **Amplification:** change `make 10` to `make 30` and watch 30 dots appear.
- **Looks & sounds:** add `💬 say`, `🎨 cell turns pink` or `🔊 play sound ding` under any `when` block. These are just for fun: they never affect whether a mission is solved.
- **Stop** resets the cell at any time.

### All five missions

Switch missions with the numbered buttons in the top-right corner.

| # | Mission | What students learn | New idea |
|---|---|---|---|
| 1 | The Scary Surprise | Adrenaline makes the heart race | Signal pathways; one signal becomes many messengers (amplification) |
| 2 | Sugar Rush | Insulin makes cells pull in sugar | Different signals have different doorbells (receptors) |
| 3 | Calm Down | A beta blocker keeps the heart calm | The `turns OFF` block; how medicines work |
| 4 | The Milk Sugar Switch | A bacterium uses its milk-sugar recipe (gene) only when milk sugar is around | Parts that start ON; turning off a lock (repressor) |
| 5 | Out of Control | A switch stuck ON makes a cell split without a signal | The `stuck ON` mutation; how many cancers start |

Missions 3–5 are checked in more than one situation. In Mission 3, the heart must race **without** the medicine and stay calm **with** it, so deleting all the blocks doesn't count as a win. The guides explain this to students.

**Answer key:** the correct script for every mission is the `SOLUTIONS` dictionary in `test_simulate.py`. Each `rule(trigger, type, target)` line is one block, for example `rule("adrenaline", "turn_on", "receptor")` means `when adrenaline is ON → doorbell (receptor) turns ON`.

## Files

| File | What it does |
|---|---|
| `app.py` | Flask routes: `/` (go to Mission 1), `/mission/<n>` (show a mission), `/simulate/<n>` (run and check a script) |
| `missions.py` | All mission content: characters, layout, blocks, tests and hints |
| `simulate.py` | The simulation engine (an on/off network of cell parts) |
| `checker.py` | Decides whether a script solves the mission, and picks one hint |
| `test_simulate.py` | 21 automated tests, plus the answer key |
| `templates/mission.html` | Page layout shared by all missions |
| `templates/guides/1.html`–`5.html` | Each mission's student guide |
| `static/blocks.js` | Block definitions (Blockly), and turning a script into rules |
| `static/stage.js` | Draws the cell and animates results, speech bubbles, colors and sounds |
| `static/guide.js` | The "Show next step" hint button |
| `static/styles.css` | Layout and colors |

See `DESIGN.md` for how and why it's built this way.
