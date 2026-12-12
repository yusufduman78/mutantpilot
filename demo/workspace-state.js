"use strict";

// Keep active drafts available as the presenter moves between local pages.
window.MUTANTPILOT_SESSION = (() => {
    function read(view) {
        try {
            return JSON.parse(window.sessionStorage.getItem("mutantpilot.active.v1." + view));
        } catch {
            return null;
        }
    }

    function write(view, value) {
        try {
            window.sessionStorage.setItem("mutantpilot.active.v1." + view, JSON.stringify(value));
            return true;
        } catch {
            return false;
        }
    }

    function namedStudy(draft) {
        if (typeof draft.namedStudy?.id === "string") return draft.namedStudy;
        return typeof draft.namedId === "string" ? { id: draft.namedId } : null;
    }

    return { namedStudy, read, write };
})();
