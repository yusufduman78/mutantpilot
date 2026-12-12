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

    return { read, write };
})();
