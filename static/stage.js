// stage.js — the animator. Draws the cell, sends the script to the server,
// and plays back the results like a flipbook.
//
// =============================================================================
// WHAT HAPPENS WHEN YOU PRESS GO (follow along in runScript below)
// =============================================================================
//   1. scriptToRules() (in blocks.js) turns the blocks into a list of rules.
//   2. fetch() sends the rules to the server at /simulate/<mission number>.
//   3. The server sends back:
//        steps   one snapshot per tick (which parts are ON, OFF, kept OFF...)
//        result  passed or not, plus a hint or "You did it!"
//        next    the next mission's number (for the "Next" link)
//   4. We show one snapshot every STEP_MS milliseconds, like flipbook pages.
//   5. After the last one, we show the hint or the success message.
//
// HOW THIS FILE IS ORGANIZED
//   - Settings
//   - Drawing helpers   (draw the cell and its parts once, when the page loads)
//   - Running a script  (runScript, showStep, showResult)
//   - Fun blocks        (speech bubble, cell color, sounds)
//   - Reset             (the Stop button)
//
// A quick word on SVG: the cell is drawn with SVG, a way to draw shapes
// (circles, rectangles, paths) in a web page using HTML-like tags.
// The stage is a 400-wide by 320-tall drawing; x goes right, y goes DOWN.
//
// AI CITATION: This file was generated with the help of Claude (an AI assistant
// made by Anthropic), then reviewed, tested and edited by
// Kyna Patel and Pragathi Kasani-Akula.
// See the "AI disclosure" section of DESIGN.md for details.

// =============================================================================
// Settings
// =============================================================================
// SVG shapes have to be created with this special "namespace" address, or the
// browser won't draw them. You never need to change it.
const SVG_NS = "http://www.w3.org/2000/svg";
const STEP_MS = 800;      // how long each simulation step stays on screen
const OFF_COLOR = "#d3d1c7";
let timers = [];          // pending animation steps, so Stop can cancel them

// Grab the page elements we'll change. getElementById finds the element in
// mission.html with that id="..." attribute.
const stage = document.getElementById("stage");
const statusLine = document.getElementById("status");
const READY = "Snap some blocks together, then press Go!";
const bubble = document.getElementById("bubble");

// Pastel versions of the colors in the "cell turns ___" block.
const CELL_FILLS = { pink: "#fbeaf0", yellow: "#faeeda", blue: "#e6f1fb",
                     purple: "#eeedfe", orange: "#faece7" };
let playedSounds = new Set();   // fun-block ids already played this run
let audio = null;               // Web Audio context, made on the first Go click

// =============================================================================
// Drawing helpers (these run once, when the page loads)
// =============================================================================

// Makes one SVG shape, gives it its settings (attributes), and adds it to the
// drawing. Example: svg("circle", {cx: 50, cy: 50, r: 10}, stage) draws a circle.
// It returns the new shape so we can add more things to it.
function svg(tag, attributes, parent) {
    const element = document.createElementNS(SVG_NS, tag);
    for (const [name, value] of Object.entries(attributes)) {
        element.setAttribute(name, value);
    }
    parent.appendChild(element);
    return element;
}

// Writes text on the drawing. "anchor" says which end of the text sits at x:
// "start" (text goes right from x), "end" (text ends at x), or "middle" (centered).
function text(content, x, y, parent, anchor = "start", className = "") {
    const element = svg("text", { x: x, y: y, "text-anchor": anchor, class: className }, parent);
    element.textContent = content;
    return element;
}

// How far the label sits from the centre of each shape (sideways, and up/down).
const HALF_WIDTH = { circle: 14, rect: 20, pac: 22, pill: 17, gene: 50, dots: 0 };
const HALF_HEIGHT = { circle: 14, rect: 15, pac: 22, pill: 8, gene: 8, dots: 0 };

// Draws one part: its shape, a hidden red X (for "broken"), a hidden stop sign
// (for "kept OFF"), and its name.
//
// Everything goes inside a group <g id="receptor">, named after the part. Later,
// showStep finds the group by its id and adds classes like "on" or "broken".
// styles.css then decides what each class looks like (colored, gray, X showing...).
//
// The part's own color is stored in the CSS variable --on-color, so the CSS
// knows which color to use when the part turns ON.
function drawPart(key, info) {
    const group = svg("g", { id: key, class: "part" }, stage);
    group.style.setProperty("--on-color", info.color);
    const { x, y } = info;

    // Draw the right shape, centered on (x, y).
    if (info.shape === "circle") {
        svg("circle", { cx: x, cy: y, r: 14, class: "body" }, group);
    } else if (info.shape === "rect") {
        svg("rect", { x: x - 20, y: y - 15, width: 40, height: 30, rx: 6, class: "body" }, group);
    } else if (info.shape === "pill") {
        svg("rect", { x: x - 17, y: y - 8, width: 34, height: 16, rx: 8, class: "body" }, group);
    } else if (info.shape === "gene") {
        svg("rect", { x: x - 50, y: y - 8, width: 100, height: 16, rx: 3, class: "body" }, group);
    } else if (info.shape === "pac") {
        // A Pac-Man shape with its mouth facing left: the classic textbook kinase.
        // It's drawn with an SVG "path": M = move to the center, L = line to the
        // top of the mouth, A = a big arc around to the bottom of the mouth,
        // Z = close the shape back to the center. dx and dy are worked out with
        // a little trigonometry so the mouth opens at 30 degrees above and below.
        const r = 22;
        const dx = (r * Math.cos(Math.PI / 6)).toFixed(1);
        const dy = r / 2;
        svg("path", {
            d: `M ${x} ${y} L ${x - dx} ${y - dy} A ${r} ${r} 0 1 1 ${x - dx} ${y + dy} Z`,
            class: "body",
        }, group);
    }
    // "dots" parts (messengers) are drawn each step by drawDots.

    // A red X shown when the part is broken.
    const cross = svg("g", { class: "cross" }, group);
    svg("line", { x1: x - 12, y1: y - 12, x2: x + 12, y2: y + 12 }, cross);
    svg("line", { x1: x - 12, y1: y + 12, x2: x + 12, y2: y - 12 }, cross);

    // A stop sign shown while something is blocking the part.
    text("⛔", x + 10, y - 10, group, "middle", "stop-sign");

    // The label: the short name (e.g. "doorbell"). label_side from missions.py
    // says where it goes, so labels don't bump into each other or the cell wall.
    const name = info.stage_label || info.label;
    const half = HALF_WIDTH[info.shape];
    if (info.shape === "dots") {
        text(name, x - 12, y + 5, group, "end");
    } else if (info.label_side === "left") {
        text(name, x - half - 8, y + 5, group, "end");
    } else if (info.label_side === "below") {
        text(name, x, y + HALF_HEIGHT[info.shape] + 16, group, "middle");
    } else if (info.label_side === "above_right") {
        // For parts sitting in the cell wall, so the label doesn't land on the wall line.
        text(name, x + half + 6, y - 12, group);
    } else {
        text(name, x + half + 8, y + 5, group);
    }
}

// Draws one thing the cell can DO (like the heart icon). It starts invisible;
// showStep adds the "on" class to make it appear. The heart also gets the
// "beat" class, which makes it pulse (see styles.css).
function drawOutput(key, info) {
    const group = svg("g", { id: key, class: "output" + (info.beat ? " beat" : "") }, stage);
    const icon = text(info.icon, info.x, info.y, group, "middle", "icon");
    icon.style.transformOrigin = `${info.x}px ${info.y - 10}px`;
    text(info.stage_label, info.x + 20, info.y - 4, group);
}

// Messengers are drawn as a swarm of dots, one per molecule, so you can SEE
// amplification ("make 30" really shows 30 dots). It's called again every tick:
// first remove the old dots, then draw `count` new ones in rows of 10.
//   i % 10              -> which column (0 to 9)  (% means "remainder")
//   Math.floor(i / 10)  -> which row
function drawDots(key, count) {
    const info = MISSION.parts[key];
    const group = document.getElementById(key);
    group.querySelectorAll("circle.dot").forEach((dot) => dot.remove());
    for (let i = 0; i < count; i++) {
        svg("circle", {
            cx: info.x + (i % 10) * 16,
            cy: info.y + Math.floor(i / 10) * 16,
            r: 5,
            class: "dot",
        }, group);
    }
}

// Draws the whole stage: the cell, then every part, then every output.
// Called once at the very bottom of this file.
function drawStage() {
    const cell = MISSION.cell;
    // The cell itself: a big rounded rectangle. It gets id="membrane" so the
    // "cell turns ___" block can change its color later.
    svg("rect", {
        id: "membrane", x: 20, y: 70, width: 360, height: 235, rx: cell.rx,
        fill: cell.fill, stroke: cell.stroke, "stroke-width": 5,
    }, stage);
    for (const [key, info] of Object.entries(MISSION.parts)) {
        drawPart(key, info);
    }
    for (const [key, info] of Object.entries(MISSION.outputs)) {
        drawOutput(key, info);
    }
}

// =============================================================================
// Running a script
// =============================================================================

// Connect the buttons: clicking Go runs runScript, clicking Stop runs resetStage.
document.getElementById("run").addEventListener("click", runScript);
document.getElementById("stop").addEventListener("click", resetStage);

// Runs when Go is pressed. "async" lets us use "await": wait for the server's
// answer without freezing the page.
async function runScript() {
    // Start fresh: clear anything left over from the last run.
    resetStage();

    // Browsers only allow sound after a click, so the audio starts here.
    audio = audio || new (window.AudioContext || window.webkitAudioContext)();

    // Step 1: turn the blocks into rules. If there are none, tell the kid.
    const rules = scriptToRules();   // from blocks.js
    if (rules.length === 0) {
        statusLine.textContent = "Snap some blocks under a “when” block first!";
        return;
    }

    // Step 2: send the rules to the server and wait for the answer.
    // fetch() makes a web request. We POST (send) the rules as JSON text.
    // try/catch: if the server isn't running at all, fetch fails and we jump
    // to "catch" to show a friendly message instead of breaking.
    let data;
    try {
        const response = await fetch(`/simulate/${MISSION.id}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ rules: rules }),
        });
        data = await response.json();
        // response.ok is false if the server said no (e.g. a rule was invalid).
        if (!response.ok) {
            statusLine.textContent = "Hmm, something is wrong with that script: " + data.error;
            return;
        }
    } catch (error) {
        statusLine.textContent = "The app stopped running. Ask a grown-up to start it again (flask run).";
        return;
    }

    // Which parts are broken or stuck? We draw these from the very first step.
    // .filter keeps the matching rules; .map pulls out just the part names.
    const broken = rules.filter((r) => r.action.type === "break").map((r) => r.action.target);
    const stuck = rules.filter((r) => r.action.type === "stuck_on").map((r) => r.action.target);

    // Step 3: schedule the flipbook. setTimeout(f, ms) means "run f after ms
    // milliseconds". Step 0 shows right away, step 1 after 800 ms, step 2 after
    // 1600 ms, and so on. We save each timer so the Stop button can cancel them.
    data.steps.forEach((step, i) => {
        timers.push(setTimeout(() => showStep(step, broken, stuck), i * STEP_MS));
    });
    // Step 4: after the last step, show the hint or "You did it!".
    timers.push(setTimeout(() => showResult(data), data.steps.length * STEP_MS));
}

// Shows ONE snapshot (one flipbook page).
// For every part, we switch CSS classes on or off. classList.toggle(name, true)
// adds the class; toggle(name, false) removes it. styles.css then does the look:
//   "on"       -> colored in       (level > 0)
//   "broken"   -> red X showing
//   "stuck"    -> orange ring
//   "blocked"  -> stop sign showing (only while the part is OFF)
function showStep(step, broken, stuck) {
    for (const [part, level] of Object.entries(step.levels)) {
        const group = document.getElementById(part);
        group.classList.toggle("on", level > 0);
        group.classList.toggle("broken", broken.includes(part));
        group.classList.toggle("stuck", stuck.includes(part));
        group.classList.toggle("blocked", step.blocked.includes(part) && level === 0);
        if (MISSION.parts[part].shape === "dots") {
            drawDots(part, level);
        }
    }

    // Show everything the cell has done so far (the heart, the sugar...).
    for (const output of step.outputs) {
        document.getElementById(output).classList.add("on");
    }

    // Tell the kid which parts just switched on, using their short names.
    if (step.turned_on.length > 0) {
        const names = step.turned_on.map((part) => MISSION.parts[part].stage_label || MISSION.parts[part].label);
        statusLine.textContent = "Now ON: " + names.join(", ");
    }

    showFun(step.fun);
}

// =============================================================================
// Fun blocks: speech bubble, cell color, and sounds
// =============================================================================
// `effects` is the list of fun blocks whose "when" part is ON in this step.
function showFun(effects) {
    for (const effect of effects) {
        if (effect.type === "say" && effect.value) {
            bubble.textContent = "\u{1F4AC} " + effect.value;
            bubble.hidden = false;
        } else if (effect.type === "color") {
            document.getElementById("membrane").setAttribute("fill", CELL_FILLS[effect.value]);
        } else if (effect.type === "sound" && !playedSounds.has(effect.id)) {
            playedSounds.add(effect.id);   // each sound block plays once per run
            playSound(effect.value);
        }
    }
}

// Makes simple sounds with the Web Audio API, so no sound files are needed.
// How it works: an "oscillator" makes a beep at a pitch (frequency, in hertz).
// We slide the pitch from one number to another and fade the volume out.
//   ding  = steady high beep
//   pop   = quick drop from high to low
//   boing = slide from low to high
// To make your own sound, add a name and its three numbers to `shapes`
// (and add the name to SOUND_CHOICES in blocks.js and SOUNDS in simulate.py).
function playSound(name) {
    if (!audio) {
        return;
    }
    const now = audio.currentTime;
    const tone = audio.createOscillator();
    const volume = audio.createGain();
    tone.connect(volume);
    volume.connect(audio.destination);

    // [start pitch, end pitch, length in seconds] for each sound
    const shapes = { ding: [880, 880, 0.4], pop: [500, 120, 0.12], boing: [180, 600, 0.45] };
    const [from, to, length] = shapes[name];
    tone.type = name === "ding" ? "sine" : "triangle";
    tone.frequency.setValueAtTime(from, now);
    tone.frequency.exponentialRampToValueAtTime(to, now + length);
    volume.gain.setValueAtTime(0.25, now);
    volume.gain.exponentialRampToValueAtTime(0.001, now + length);
    tone.start(now);
    tone.stop(now + length);
}

// Shows the final message under the cell: green with 🎉 if they passed,
// orange with 🔎 and a hint if not. If they passed and there's another
// mission, it adds a "Next: Mission ___ ->" link.
function showResult(data) {
    statusLine.replaceChildren();
    const result = data.result;
    statusLine.className = result.passed ? "passed" : "hint";
    statusLine.append((result.passed ? "\u{1F389} " : "\u{1F50E} ") + result.message);

    if (result.passed && data.next) {
        const link = document.createElement("a");
        link.href = `/mission/${data.next}`;
        link.textContent = `Next: Mission ${data.next} →`;
        link.className = "next-link";
        statusLine.append(" ", link);
    }
}

// =============================================================================
// Reset (the Stop button, and the start of every run)
// =============================================================================
// Cancels any animation still waiting to play, and puts everything back:
// every part OFF, no dots, normal cell color, no speech bubble, no sounds played.
function resetStage() {
    timers.forEach(clearTimeout);
    timers = [];
    stage.querySelectorAll(".on, .broken, .stuck, .blocked").forEach((element) => {
        element.classList.remove("on", "broken", "stuck", "blocked");
    });
    for (const [key, info] of Object.entries(MISSION.parts)) {
        if (info.shape === "dots") {
            drawDots(key, 0);
        }
    }
    document.getElementById("membrane").setAttribute("fill", MISSION.cell.fill);
    bubble.hidden = true;
    playedSounds = new Set();
    statusLine.className = "";
    statusLine.textContent = READY;
}

// When the page first loads: draw the cell.
drawStage();
