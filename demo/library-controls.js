"use strict";

window.mountStudySave = function (host, getStudy, onSave) {
    const library = window.MUTANTPILOT_LIBRARY;
    const form = document.createElement("form");
    form.className = "library-save";
    form.innerHTML = `<div class="form-field">
        <label for="library-title">Study title</label>
        <input id="library-title" name="title" maxlength="80" required value="avGFP study">
      </div>
      <button class="button button-secondary" type="submit" value="save">Save named study</button>
      <button class="button button-quiet" type="submit" value="copy">Save as copy</button>
      <a href="library.html">Study library</a>
      <p role="status"></p>`;
    const status = form.querySelector("[role='status']");
    const title = form.elements.title;
    const initial = getStudy();
    try {
        if (initial?.namedStudy) {
            const record = library.list().find(item => item?.id === initial.namedStudy.id);
            if (record) title.value = record.title;
        }
    } catch (error) {
        status.textContent = error.message;
    }
    form.addEventListener("submit", async event => {
        event.preventDefault();
        const buttons = form.querySelectorAll("button[type=submit]");
        for (const button of buttons) button.disabled = true;
        try {
            const active = getStudy();
            if (!active) throw new Error("Build a study before saving it.");
            const copy = event.submitter?.value === "copy";
            const saved = await library.save(title.value, active.kind, active.snapshot, copy ? null : active.namedStudy);
            onSave(saved);
            status.textContent = `Saved “${saved.title}” in the study library.`;
        } catch (error) {
            status.textContent = error.message;
        } finally {
            for (const button of buttons) button.disabled = false;
        }
    });
    host.append(form);
};
