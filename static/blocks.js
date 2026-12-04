// blocks.js — the translator between blocks and rules.
//
// =============================================================================
// WHAT THIS FILE DOES
// =============================================================================
// Kids "speak" blocks. The Python server "speaks" rules. This file:
//   1. Builds the blocks for this mission, using Blockly (a free block-coding
//      library from Google, the same idea Scratch uses). Blockly draws the
//      blocks, the palette and the drag-and-drop; we just describe each block.
//   2. Turns the kid's script into a list of rules when Go is pressed
//      (scriptToRules, at the bottom of this file).
//
// MISSION is set in templates/mission.html. It holds this mission's parts,
// outputs and which blocks to show (it comes from client_view() in missions.py).
//
// HOW THIS FILE IS ORGANIZED
//   - Dropdown lists       (the choices inside each block)
//   - Colors and choices
//   - BLOCK_DEFINITIONS    (what every block looks like)
//   - CATEGORIES           (which palette group each block goes in)
//   - Set up Blockly       (register blocks, build the palette, draw the workspace)
//   - scriptToRules()      (blocks -> rules)  <-- the most important part
//
// AI CITATION: This file was generated with the help of Claude (an AI assistant
// made by Anthropic), then reviewed, tested and edited by
// Kyna Patel and Pragathi Kasani-Akula.
// See the "AI disclosure" section of DESIGN.md for details.

// =============================================================================
// Dropdown lists
// =============================================================================
// Blockly dropdowns need a list of pairs: [what the student SEES, what the code USES].
// For example ["doorbell (receptor)", "receptor"].
//
// Object.entries turns the parts dictionary into a list of [key, info] pairs,
// so we can loop over it.
const partEntries = Object.entries(MISSION.parts);
const options = (entries) => entries.map(([key, info]) => [info.label, key]);

// Different blocks offer different choices:
//   allParts     every part (for "when ___ is ON", "turns OFF")
//   signals      only parts from OUTSIDE the cell (for "send in ___")
//   insideParts  only parts INSIDE the cell (for "turns ON", "break", "stuck ON")
//   messengers   only parts drawn as dots (for "make 10 ___")
//   cellActions  what the cell can do (for "cell will ___")
// .filter keeps only the items that match the test in brackets.
const allParts = options(partEntries);
const signals = options(partEntries.filter(([, info]) => info.role === "signal"));
const insideParts = options(partEntries.filter(([, info]) => info.role !== "signal"));
const messengers = options(partEntries.filter(([, info]) => info.shape === "dots"));
const cellActions = Object.entries(MISSION.outputs).map(([key, info]) => [info.label, key]);

// =============================================================================
// Colors and choices
// =============================================================================
// Each palette category has its own color, like in Scratch. Blockly takes a
// "hue": a number from 0 to 360 going around the color wheel.
const EVENT_HUE = 40;        // amber
const SIGNAL_HUE = 260;      // purple
const PART_HUE = 160;        // teal
const CELL_HUE = 15;         // coral
const LOOKS_HUE = 200;       // blue
const EXPERIMENT_HUE = 330;  // pink

// Choices for the fun blocks. They must match CELL_COLORS and SOUNDS in simulate.py.
const COLOR_CHOICES = [["pink", "pink"], ["yellow", "yellow"], ["blue", "blue"],
                       ["purple", "purple"], ["orange", "orange"]];
const SOUND_CHOICES = [["ding \u{1F514}", "ding"], ["pop \u{1FAE7}", "pop"],
                       ["boing \u{1F998}", "boing"]];

// =============================================================================
// BLOCK_DEFINITIONS: what every block looks like
// =============================================================================
// Every block that exists in Signal Snap. Each mission shows only some of them.
//
// How to read one block definition:
//   message0           the words on the block. %1, %2 are where the inputs go.
//   args0              the inputs, in order: %1 is the first one, %2 the second.
//                        field_dropdown = a dropdown menu
//                        field_number   = a number box
//                        field_input    = a text box
//                        field_label    = plain text that can't be changed
//                      "name" (like "PART") is how scriptToRules reads the value later.
//   previousStatement  this block can snap UNDER another block
//   nextStatement      another block can snap UNDER this one
//   colour             the block's color
//   tooltip            the help text when you hover over the block
//
// Hat blocks ("when ...") have no previousStatement, so nothing sits above them.
// Tooltips (shown when you hover) are written for ages 10-12.
const BLOCK_DEFINITIONS = {
    // ---- Events ----
    when_flag: {
        message0: "when %1 clicked",
        args0: [{ type: "field_label", text: "\u2691 Go" }],
        nextStatement: null, colour: EVENT_HUE,
        tooltip: "Everything under this block happens when you press Go.",
    },
    when_on: {
        message0: "when %1 is ON",
        args0: [{ type: "field_dropdown", name: "PART", options: allParts }],
        nextStatement: null, colour: EVENT_HUE,
        tooltip: "Everything under this block happens while this part is ON.",
    },

    // ---- Signals ----
    release_signal: {
        message0: "send in %1",
        args0: [{ type: "field_dropdown", name: "PART", options: signals }],
        previousStatement: null, nextStatement: null, colour: SIGNAL_HUE,
        tooltip: "Sends a signal (or a medicine) to the cell.",
    },

    // ---- Cell parts ----
    turns_on: {
        message0: "%1 turns ON",
        args0: [{ type: "field_dropdown", name: "PART", options: insideParts }],
        previousStatement: null, nextStatement: null, colour: PART_HUE,
        tooltip: "Switches a part ON so it can pass the message along.",
    },
    turns_off: {
        message0: "%1 turns OFF",
        args0: [{ type: "field_dropdown", name: "PART", options: allParts }],
        previousStatement: null, nextStatement: null, colour: PART_HUE,
        tooltip: "Keeps a part OFF for as long as the \u201cwhen\u201d part is ON.",
    },
    block_part: {
        message0: "\u{1F6AB} block %1",
        args0: [{ type: "field_dropdown", name: "PART", options: allParts }],
        previousStatement: null, nextStatement: null, colour: PART_HUE,
        tooltip: "Plugs up a part so it stays OFF. (Works just like \u201cturns OFF\u201d.)",
    },
    make_messenger: {
        message0: "make %1 %2",
        args0: [
            { type: "field_number", name: "AMOUNT", value: 10, min: 1, max: 50, precision: 1 },
            { type: "field_dropdown", name: "PART", options: messengers },
        ],
        previousStatement: null, nextStatement: null, colour: PART_HUE,
        tooltip: "Makes lots of messengers at once. One signal becomes a BIG message!",
    },

    // ---- Cell actions ----
    cell_does: {
        message0: "cell will %1",
        args0: [{ type: "field_dropdown", name: "ACTION", options: cellActions }],
        previousStatement: null, nextStatement: null, colour: CELL_HUE,
        tooltip: "What the whole cell does when it gets the message.",
    },

    // ---- Looks & sounds (just for fun: they don't change the science) ----
    say: {
        message0: "\u{1F4AC} say %1",
        args0: [{ type: "field_input", name: "TEXT", text: "Hello!" }],
        previousStatement: null, nextStatement: null, colour: LOOKS_HUE,
        tooltip: "The cell says something in a speech bubble. Keep it short!",
    },
    cell_color: {
        message0: "\u{1F3A8} cell turns %1",
        args0: [{ type: "field_dropdown", name: "COLOR", options: COLOR_CHOICES }],
        previousStatement: null, nextStatement: null, colour: LOOKS_HUE,
        tooltip: "Changes the color of the cell. Just for fun!",
    },
    play_sound: {
        message0: "\u{1F50A} play sound %1",
        args0: [{ type: "field_dropdown", name: "SOUND", options: SOUND_CHOICES }],
        previousStatement: null, nextStatement: null, colour: LOOKS_HUE,
        tooltip: "Plays a sound. Turn your volume up!",
    },

    // ---- Experiments ----
    break_part: {
        message0: "\u{1F527} break %1",
        args0: [{ type: "field_dropdown", name: "PART", options: insideParts }],
        previousStatement: null, nextStatement: null, colour: EXPERIMENT_HUE,
        tooltip: "A mistake in the cell: this part can never turn ON. Put it under \u201cwhen Go clicked\u201d.",
    },
    stuck_on: {
        message0: "\u26A0\uFE0F %1 stuck ON",
        args0: [{ type: "field_dropdown", name: "PART", options: insideParts }],
        previousStatement: null, nextStatement: null, colour: EXPERIMENT_HUE,
        tooltip: "A mistake in the cell: this part is always ON, even with no signal.",
    },
};

// =============================================================================
// CATEGORIES: the groups in the palette on the left
// =============================================================================
// Which palette category each block lives in.
const CATEGORIES = [
    { name: "Events", colour: EVENT_HUE, blocks: ["when_flag", "when_on"] },
    { name: "Signals", colour: SIGNAL_HUE, blocks: ["release_signal"] },
    { name: "Cell parts", colour: PART_HUE, blocks: ["turns_on", "turns_off", "block_part", "make_messenger"] },
    { name: "Cell actions", colour: CELL_HUE, blocks: ["cell_does"] },
    { name: "Looks & sounds", colour: LOOKS_HUE, blocks: ["say", "cell_color", "play_sound"] },
    { name: "Experiments", colour: EXPERIMENT_HUE, blocks: ["break_part", "stuck_on"] },
];

// =============================================================================
// Set up Blockly
// =============================================================================
// Tell Blockly about this mission's blocks. MISSION.blocks is a list of block
// names like ["when_flag", "turns_on", ...]. For each name, we take its
// definition and add the "type" (its name). The ... copies all the settings in.
Blockly.defineBlocksWithJsonArray(
    MISSION.blocks.map((type) => ({ type: type, ...BLOCK_DEFINITIONS[type] }))
);

// Build the palette: for each category, keep only the blocks this mission
// allows, then hide any category that ends up empty.
const toolbox = {
    kind: "categoryToolbox",
    contents: CATEGORIES
        .map((category) => ({
            kind: "category",
            name: category.name,
            colour: category.colour,
            contents: category.blocks
                .filter((type) => MISSION.blocks.includes(type))
                .map((type) => ({ kind: "block", type: type })),
        }))
        .filter((category) => category.contents.length > 0),
};

// startHats gives every block with nothing above it the rounded Scratch "hat" top.
const theme = Blockly.Theme.defineTheme("signalSnap", {
    base: Blockly.Themes.Classic,
    startHats: true,
});

// Draw the whole block editor inside <section id="blockly-area"> on the page.
// "workspace" is the area where kids build their scripts. We keep it so
// scriptToRules can read the blocks later.
const workspace = Blockly.inject("blockly-area", {
    toolbox: toolbox,
    theme: theme,
    trashcan: true,
    zoom: { controls: true, startScale: 1.0 },
});

// Start with a green-flag block on the canvas so students know where to begin.
const starter = workspace.newBlock("when_flag");
starter.initSvg();
starter.render();
starter.moveBy(30, 30);

// =============================================================================
// scriptToRules(): turn the kid's blocks into rules  <-- the most important part
// =============================================================================
// stage.js calls this when Go is pressed.
//
// A "stack" is a "when" block with other blocks snapped under it, like:
//
//     when doorbell (receptor) is ON
//         helper (G protein) turns ON
//         say "Ding dong!"
//
// That stack becomes TWO rules, one per block under the "when":
//     {trigger: "receptor", action: {type: "turn_on", target: "g_protein"}}
//     {trigger: "receptor", action: {type: "say", target: "Ding dong!"}}
//
// The "when" block gives the TRIGGER. Each block under it gives an ACTION.
// A stack only counts if its top block is a "when" block. Loose blocks lying
// around are ignored, the same way Scratch ignores them.
function scriptToRules() {
    const rules = [];

    // getTopBlocks gives the top block of every stack on the canvas.
    for (const top of workspace.getTopBlocks(true)) {
        // Work out the trigger from the "when" block on top.
        // "flag" means the Go button. Anything else is a part's name.
        let trigger;
        if (top.type === "when_flag") {
            trigger = "flag";
        } else if (top.type === "when_on") {
            trigger = top.getFieldValue("PART");
        } else {
            continue;
        }

        // Follow the chain of blocks snapped underneath, one at a time.
        // getNextBlock() returns the block snapped below, or null at the bottom,
        // which ends the loop.
        for (let block = top.getNextBlock(); block; block = block.getNextBlock()) {
            const action = blockToAction(block);
            if (action) {
                rules.push({ trigger: trigger, action: action });
            }
        }
    }

    return rules;
}

// Turns ONE block into the action object simulate.py expects.
// Different blocks can mean the same thing to the server:
//   "send in ___" and "___ turns ON"  are both  turn_on
//   "turns OFF" and "block"           are both  block
// getFieldValue("PART") reads the value the kid picked in that block's dropdown.
function blockToAction(block) {
    switch (block.type) {
        case "release_signal":
        case "turns_on":
            return { type: "turn_on", target: block.getFieldValue("PART") };
        case "make_messenger":
            return {
                type: "make",
                target: block.getFieldValue("PART"),
                amount: Number(block.getFieldValue("AMOUNT")),
            };
        case "block_part":
        case "turns_off":
            return { type: "block", target: block.getFieldValue("PART") };
        case "cell_does":
            return { type: "cell_does", target: block.getFieldValue("ACTION") };
        case "break_part":
            return { type: "break", target: block.getFieldValue("PART") };
        case "stuck_on":
            return { type: "stuck_on", target: block.getFieldValue("PART") };
        case "say":
            return { type: "say", target: block.getFieldValue("TEXT") };
        case "cell_color":
            return { type: "color", target: block.getFieldValue("COLOR") };
        case "play_sound":
            return { type: "sound", target: block.getFieldValue("SOUND") };
        default:
            return null;
    }
}
