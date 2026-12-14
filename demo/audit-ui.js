"use strict";

(async () => {
  const catalog = structuredClone(window.AUDIT_CATALOG);
  if (!catalog || typeof auditGuide === "undefined") throw new Error("Missing catalog or guide");
  if (!await auditGuide.verify(catalog)) {
    document.getElementById("error").hidden = false;
    document.getElementById("error").textContent =
      "Cannot verify the catalog. Restore matching files or open the workspace on localhost in a modern browser.";
    return;
  }

  const byId = id => document.getElementById(id);
  const studies = catalog.studies;
  const links = studies.map(study => {
    const link = document.createElement("a");
    link.href = "#" + study.anchor;
    link.textContent = study.name;
    byId("studies").append(link);
    return link;
  });

  const questions = Object.entries(auditGuide.questions).map(([topic, label]) => {
    const link = document.createElement("a");
    link.textContent = label;
    byId("questions").append(link);
    return { link, topic };
  });

  function showStudy() {
    const selection = auditGuide.select(studies, location.hash);
    byId("report").hidden = !selection;
    byId("error").hidden = Boolean(selection);
    if (!selection) {
      links.forEach(link => link.removeAttribute("aria-current"));
      byId("error").textContent = "Unknown evidence link. Choose a study below to continue.";
      return;
    }
    const { study, topic } = selection;
    const answer = auditGuide.explain(study, topic);
    for (const question of questions) {
      question.link.href = "#" + study.anchor + (question.topic === "finding" ? "" : "/" + question.topic);
      if (question.topic === topic) question.link.setAttribute("aria-current", "true");
      else question.link.removeAttribute("aria-current");
    }
    const citation = document.createElement("strong");
    citation.textContent = answer.citation + " " + study.name;
    byId("answer").replaceChildren(citation, " · " + answer.text);
    links.forEach((link, i) => {
      if (studies[i] === study) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    });
    const { audit, models } = study;
    byId("study").textContent = study.name + " [" + study.anchor + "]";
    byId("identity").textContent = study.dms_id;
    byId("paper").href = study.paper;
    byId("readout").textContent = study.readout + " · " + study.records.toLocaleString("en-US") + " archive records";
    byId("scores").replaceChildren();
    for (const model of models) {
      const row = byId("scores").insertRow();
      row.classList.toggle("evidence", answer.rows.includes(model.name));
      const label = document.createElement("th");
      label.scope = "row";
      label.textContent = model.name;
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
  // Preserve the study citation in the URL when skipping the navigation.
  document.querySelector(".skip-link").addEventListener("click", event => {
    event.preventDefault();
    byId("report").focus();
  });
  window.addEventListener("hashchange", showStudy);
})().catch(() => {
  document.getElementById("report").hidden = true;
  const error = document.getElementById("error");
  error.textContent = "The evidence guide could not open. Restore the matching offline files.";
  error.hidden = false;
});
