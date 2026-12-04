// guide.js — the "Show next step" hint button in the mission guide.
//
// =============================================================================
// WHAT THIS FILE DOES
// =============================================================================
// In each guide (templates/guides/1.html to 5.html), the build steps start
// HIDDEN, so students try on their own first. Each click on "Show next step"
// reveals one more step. "Hide steps" hides them all again.
//
// It works with one counter, `shown`: how many steps are visible right now.
// Step number `shown` (counting from 0) is always the next one to reveal.
//
// AI CITATION: This file was generated with the help of Claude (an AI assistant
// made by Anthropic), then reviewed, tested and edited by
// Kyna Patel and Pragathi Kasani-Akula.
// See the "AI disclosure" section of DESIGN.md for details.

// Find the pieces on the page.
// querySelectorAll("#steps .step") finds every element with class="step"
// inside the element with id="steps", and gives back a list of them.
const steps = document.querySelectorAll("#steps .step");
const nextButton = document.getElementById("next-step");
const hideButton = document.getElementById("hide-steps");
let shown = 0;   // how many steps are currently visible

// Update both buttons to match the counter.
function updateButtons() {
    // When every step is showing, grey out the "next" button.
    nextButton.disabled = shown === steps.length;
    // The ? : is a short if/else: (question) ? (if yes) : (if no).
    // It says "That's every step!" at the end, or "Show step 3 of 6" otherwise.
    nextButton.textContent = shown === steps.length
        ? "That's every step!"
        : `\u{1F4A1} Show step ${shown + 1} of ${steps.length}`;
    // Only show "Hide steps" once at least one step is visible.
    hideButton.hidden = shown === 0;
}

// When "Show next step" is clicked: reveal the next hidden step.
nextButton.addEventListener("click", () => {
    if (shown < steps.length) {
        steps[shown].hidden = false;   // un-hide it
        // Scroll a little if needed, so the new step is on screen.
        steps[shown].scrollIntoView({ behavior: "smooth", block: "nearest" });
        shown++;                       // one more step is now visible
    }
    updateButtons();
});

// When "Hide steps" is clicked: hide every step and reset the counter.
hideButton.addEventListener("click", () => {
    steps.forEach((step) => (step.hidden = true));
    shown = 0;
    updateButtons();
});

// Set the buttons up correctly when the page first loads.
updateButtons();
