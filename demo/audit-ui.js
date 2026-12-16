"use strict";

// Index only the four fields used as display metadata. The page builds this
// index after verification; the filter never decides which studies may appear.
function createStudyFilter(studies) {
  const index = studies.map(({ name, anchor, dms_id, readout }) => ({
    anchor,
    text: [name, anchor, dms_id, readout].join(" ").toLowerCase(),
  }));
  return query => {
    const terms = query.toLowerCase().match(/\S+/g) || [];
    const matchingAnchors = new Set();
    for (const { anchor, text } of index) {
      if (terms.every(term => text.includes(term))) matchingAnchors.add(anchor);
    }
    return { matchingAnchors, isFiltered: terms.length > 0 };
  };
}

if (typeof module !== "undefined") module.exports = { createStudyFilter };

if (typeof window !== "undefined") (async () => {
  const byId = id => document.getElementById(id);
  // Preserve the citation even while loading or when the catalog fails verification.
  document.querySelector(".skip-link").addEventListener("click", event => {
    event.preventDefault();
    if (!byId("report").hidden) byId("report").focus();
    else if (!byId("error").hidden) byId("error").focus();
    else byId("main-content").focus();
  });

  const catalog = structuredClone(window.AUDIT_CATALOG);
  if (!catalog || typeof auditGuide === "undefined") throw new Error("Missing catalog or guide");
  if (!await auditGuide.verify(catalog)) {
    byId("error").hidden = false;
    byId("error").textContent =
      "Cannot verify the catalog. Restore matching files or open the workspace on localhost in a modern browser.";
    return;
  }

  const studies = catalog.studies;
  const findStudies = createStudyFilter(studies);
  const filter = byId("study-filter");
  const clear = byId("clear-study-filter");
  const status = byId("study-filter-status");
  const studyNav = byId("studies");
  let currentStudy;

  const links = studies.map(study => {
    const link = document.createElement("a");
    link.href = "#" + study.anchor;
    link.textContent = study.name;
    link.setAttribute("aria-controls", "report");
    studyNav.append(link);
    return { link, study };
  });

  function filterStudies() {
    const { matchingAnchors, isFiltered } = findStudies(filter.value);
    const matches = matchingAnchors.size;
    for (const { link, study } of links) {
      const hidden = !matchingAnchors.has(study.anchor);
      if (link.hidden !== hidden) link.hidden = hidden;
    }
    studyNav.hidden = matches === 0;
    clear.disabled = filter.value === "";
    let message;
    if (!isFiltered) message = matches + (matches === 1 ? " study available." : " studies available.");
    else if (matches) message = matches + " of " + links.length + " studies match.";
    else message = "No studies match. Clear the filter or try another term.";
    if (currentStudy && !matchingAnchors.has(currentStudy.anchor)) message += " The current study remains open below.";
    if (status.textContent !== message) status.textContent = message;
  }

  function clearFilter() {
    filter.value = "";
    filter.focus();
    filterStudies();
  }

  filter.addEventListener("input", filterStudies);
  filter.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.isComposing || !filter.value) return;
    event.preventDefault();
    clearFilter();
  });
  clear.addEventListener("click", clearFilter);

  const questions = Object.entries(auditGuide.questions).map(([topic, label]) => {
    const link = document.createElement("a");
    link.textContent = label;
    link.setAttribute("aria-controls", "answer scores");
    byId("questions").append(link);
    return { link, topic };
  });

  const copyButton = byId("copy-evidence-link");
  const copyStatus = byId("copy-evidence-status");
  const copyFallback = byId("copy-evidence-fallback");
  const evidenceLink = byId("evidence-link");
  const offlineFile = location.protocol === "file:";
  // A file link should remain usable after moving the bundle and never include a local path.
  const shareBase = offlineFile ? "audit.html" : location.origin + location.pathname;

  copyButton.addEventListener("click", async () => {
    const value = evidenceLink.value;
    copyStatus.textContent = "";
    try {
      await navigator.clipboard.writeText(value);
      if (evidenceLink.value !== value) return;
      copyFallback.hidden = true;
      copyStatus.textContent = offlineFile ? "Relative evidence link copied for the offline bundle." : "Evidence link copied.";
    } catch {
      if (evidenceLink.value !== value) return;
      copyFallback.hidden = false;
      copyStatus.textContent = "Automatic copying unavailable. Copy the evidence link from the field below.";
      if (document.activeElement === copyButton) {
        evidenceLink.focus();
        evidenceLink.select();
      }
    }
  });

  function showStudy() {
    const selection = auditGuide.select(studies, location.hash);
    currentStudy = selection?.study;
    for (const { link, study } of links) {
      if (study === currentStudy) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    }
    filterStudies();
    byId("report").hidden = !selection;
    byId("error").hidden = Boolean(selection);
    evidenceLink.value = "";
    copyFallback.hidden = true;
    copyStatus.textContent = "";
    if (!selection) {
      byId("error").textContent = "Unknown evidence link. Choose a study below to continue.";
      return;
    }
    const { study, topic } = selection;
    const answer = auditGuide.explain(study, topic);
    for (const question of questions) {
      question.link.href = "#" + study.anchor + (question.topic === "finding" ? "" : "/" + question.topic);
      if (question.topic === topic) {
        question.link.setAttribute("aria-current", "true");
        evidenceLink.value = shareBase + question.link.hash;
      } else question.link.removeAttribute("aria-current");
    }
    const citation = document.createElement("strong");
    citation.textContent = answer.citation + " " + study.name;
    byId("answer").replaceChildren(citation, " · " + answer.text);
    const { audit, models } = study;
    byId("study").textContent = study.name + " [" + study.anchor + "]";
    byId("identity").textContent = study.dms_id;
    byId("paper").href = study.paper;
    byId("readout").textContent = study.readout + " · " + study.records.toLocaleString("en-US") + " archive records";
    byId("scores").replaceChildren();
    for (const model of models) {
      const row = byId("scores").insertRow();
      const label = document.createElement("th");
      label.scope = "row";
      label.textContent = model.name;
      if (answer.rows.includes(model.name)) {
        row.classList.add("evidence");
        label.setAttribute("aria-describedby", "evidence-note");
      }
      row.append(label);
      for (const value of [model.rho, model.recall]) {
        const cell = row.insertCell();
        cell.classList.toggle("missing", value === null);
        cell.textContent = value === null ? "Unreported" : value.toFixed(3);
      }
    }
    byId("coverage").textContent = audit.shared_models + " of " + models.length +
      " models have both scores. Only these models enter the comparison.";
    byId("finding").textContent = audit.reverse + " of " + audit.pairs + " pairs reverse order";
    const counts = [audit.agree, audit.reverse, audit.tied];
    document.querySelectorAll(".bar span").forEach((span, i) => { span.style.flex = counts[i]; });
    byId("legend").replaceChildren();
    ["agree", "reverse", "tied"].forEach((label, i) => {
      const item = document.createElement("span");
      item.textContent = counts[i] + " " + label;
      byId("legend").append(item);
    });
    byId("exceptions").replaceChildren();
    for (const pair of audit.exceptions) {
      const item = document.createElement("li");
      const type = document.createElement("strong");
      type.textContent = pair.outcome === "tied" ? "Tie" : "Reversal";
      item.append(type, " · " + pair.models.join(" / "));
      byId("exceptions").append(item);
    }
    byId("agreement").hidden = audit.exceptions.length !== 0 || !audit.pairs;
    byId("scope").textContent = (study.singles === study.records
      ? "All records in this archive are single substitutions."
      : "The full archive mixes single and multiple substitutions. Only " +
        study.singles.toLocaleString("en-US") + " are singles.") +
      " Recall uses percentile thresholds. It cannot tell us how many hits a fixed budget would recover.";
  }

  byId("rho-source").href = catalog.sources.Spearman.url;
  byId("recall-source").href = catalog.sources.Top_recall.url;
  showStudy();
  byId("study-finder").hidden = false;
  window.addEventListener("hashchange", showStudy);
})().catch(() => {
  document.getElementById("report").hidden = true;
  const error = document.getElementById("error");
  error.textContent = "The evidence guide could not open. Restore the matching offline files.";
  error.hidden = false;
});
