"use strict";

// Render the guided introduction and keep it in step with the URL hash.
(() => {
    const tour = window.MUTANTPILOT_TOUR;
    const total = tour.steps.length;
    const $ = id => document.getElementById(id);
    const stepView = $("tour-step");
    const doneView = $("tour-done");
    const heading = $("tour-step-title");
    const body = $("tour-step-body");
    const links = $("tour-step-links");
    const caution = $("tour-step-caution");
    const counter = $("tour-counter");
    const bar = $("tour-progress");
    const back = $("tour-back");
    const nextButton = $("tour-next");
    const restart = $("tour-restart");

    let position = tour.parse(window.location.hash);
    let moved = false;

    function render() {
        const done = position === tour.DONE;
        stepView.hidden = done;
        doneView.hidden = !done;
        const shown = done ? total : position + 1;
        counter.textContent = done ? "Introduction complete" : `Step ${shown} of ${total}`;
        bar.value = shown;
        bar.setAttribute("aria-valuetext", counter.textContent);
        back.disabled = !done && position === 0;
        nextButton.hidden = done;
        restart.hidden = !done && position === 0;
        document.title = (done ? "Introduction complete" : tour.steps[position].title) + " · MutantPilot";
        if (!done) {
            const step = tour.steps[position];
            heading.textContent = step.title;
            body.replaceChildren(...step.body.map(text => {
                const paragraph = document.createElement("p");
                paragraph.textContent = text;
                return paragraph;
            }));
            links.replaceChildren(...step.links.map(link => {
                const anchor = document.createElement("a");
                anchor.className = "button button-secondary";
                anchor.href = link.href;
                anchor.textContent = link.label;
                return anchor;
            }));
            links.hidden = step.links.length === 0;
            caution.textContent = step.caution || "";
            caution.hidden = !step.caution;
            nextButton.textContent = position + 1 === total ? "Finish" : "Next";
        }
        // Move focus only after the reader acts, so a fresh load starts at the top.
        if (moved) (done ? $("tour-done-title") : heading).focus();
    }

    function go(target) {
        // Update at once so quick repeated key presses count from the new step.
        moved = true;
        position = target;
        render();
        // A history entry per step keeps browser Back and Forward in step with the tour.
        if (window.location.hash !== tour.hashFor(target)) window.location.hash = tour.hashFor(target);
    }

    window.addEventListener("hashchange", () => {
        if (!tour.isTourHash(window.location.hash)) return;
        const target = tour.parse(window.location.hash);
        if (target === position) return;
        position = target;
        moved = true;
        render();
    });
    back.addEventListener("click", () => go(tour.previous(position)));
    nextButton.addEventListener("click", () => go(tour.next(position)));
    restart.addEventListener("click", () => go(0));
    document.addEventListener("keydown", event => {
        if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
        if (event.target.closest("input, select, textarea, a, button")) return;
        if (event.key === "ArrowRight" && position !== tour.DONE) go(tour.next(position));
        if (event.key === "ArrowLeft" && !back.disabled) go(tour.previous(position));
    });

    bar.max = total;
    render();
})();
