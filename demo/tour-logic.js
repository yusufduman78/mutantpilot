"use strict";

// Content and navigation rules for the optional guided introduction (#57).
// The tour keeps its position in the URL hash only. It never reads or writes
// browser storage, so saved studies and session drafts stay untouched.
window.MUTANTPILOT_TOUR = (() => {
    const steps = [
        {
            id: "question",
            title: "The research question",
            body: [
                "A laboratory can usually test only a few variants. MutantPilot asks whether a model that ranks the whole list better also finds more bright variants among the few it would pick.",
                "Every page answers this with measurements that were already published. Nothing here predicts or designs new proteins.",
            ],
            links: [],
        },
        {
            id: "data",
            title: "Two archived GFP scans",
            body: [
                "The studies reuse two published fluorescence scans: avGFP (Sarkisyan et al., 2016) with 1,084 single substitutions at 233 positions, and cgreGFP (Somermeyer et al., 2022) with 1,169 measurements at 234 positions.",
                "Positions are split into five held-out folds, so a model is always scored on positions it never saw during fitting.",
            ],
            links: [{ href: "explorer.html", label: "Open the dataset explorer" }],
            caution: "The explorer shows archived avGFP outcomes. Keep it off screen until the class has made its predictions.",
        },
        {
            id: "example",
            title: "An individual example: one held-out fold",
            body: [
                "History study compares two shortlists for a single fold. One is built from a small history of past measurements and the other from a ten times larger one.",
                "The held-out measurements stay hidden until you choose Reveal measurements. This introduction never reveals them.",
            ],
            links: [{ href: "history.html?scenario=fold-1-budget-10", label: "Open the fold 1 study" }],
        },
        {
            id: "aggregate",
            title: "The aggregate: every fold, every split",
            body: [
                "One fold is one draw. A single held-out fold can favour a different method from the average over all five folds, and ties at the selection cutoff can change one list by a record or two.",
                "Model benchmarks averages each method over all five folds, with ties averaged, so read it before drawing a conclusion from one example.",
            ],
            links: [{ href: "benchmark.html", label: "Open model benchmarks" }],
        },
        {
            id: "metrics",
            title: "Two measures can disagree",
            body: [
                "Whole-list agreement (weighted Spearman correlation) and fixed-budget recovery (bright hits among the first 25 picks) answer different questions.",
                "When the published ESM-1v score is added to a simple baseline, the two measures move in opposite directions in 18 of 30 repeated avGFP splits and 10 of 30 cgreGFP splits.",
            ],
            links: [
                { href: "benchmark.html", label: "See where they disagree" },
                { href: "disagreement.html", label: "Compare individual predictions" },
            ],
        },
        {
            id: "limits",
            title: "What this evidence cannot show",
            body: [
                "These are retrospective results. Every number replays measurements that already exist, and the repeated splits reuse the same records, so they describe sensitivity to the split rather than independent evidence.",
                "They say nothing direct about saved laboratory time or cost, or about a protein outside these two panels. The published model scores were produced by their original authors.",
            ],
            links: [{ href: "../docs/course-report.md", label: "Read the course report" }],
        },
    ];

    const DONE = "done";

    // Map a URL hash to a position: 0..steps.length-1, or DONE.
    function parse(hash) {
        const value = String(hash || "").replace(/^#/, "");
        if (value === DONE) return DONE;
        const match = /^step-(\d+)$/.exec(value);
        if (!match) return 0;
        const index = Number(match[1]) - 1;
        return index >= 0 && index < steps.length ? index : 0;
    }

    // Other in-page links, such as the skip link, also change the hash.
    function isTourHash(hash) {
        const value = String(hash || "").replace(/^#/, "");
        return value === DONE || /^step-\d+$/.test(value);
    }

    function hashFor(position) {
        return position === DONE ? "#" + DONE : "#step-" + (position + 1);
    }

    function next(position) {
        if (position === DONE) return DONE;
        return position + 1 < steps.length ? position + 1 : DONE;
    }

    function previous(position) {
        if (position === DONE) return steps.length - 1;
        return Math.max(0, position - 1);
    }

    return { steps, DONE, parse, isTourHash, hashFor, next, previous };
})();
