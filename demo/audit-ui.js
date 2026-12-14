"use strict";

(() => {
  const catalog = window.AUDIT_CATALOG;
  if (catalog?.schema !== 1 || !catalog.studies?.length) return;

  const byId = id => document.getElementById(id);
  const studies = catalog.studies;
  const links = studies.map(study => {
    const link = document.createElement("a");
    link.href = "#" + study.anchor;
    link.textContent = study.name;
    byId("studies").append(link);
    return link;
  });

  function showStudy() {
    const study = studies.find(s => "#" + s.anchor === location.hash) || studies[0];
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
  byId("report").hidden = false;
  byId("error").hidden = true;
  // Preserve the study citation in the URL when skipping the navigation.
  document.querySelector(".skip-link").addEventListener("click", event => {
    event.preventDefault();
    byId("report").focus();
  });
  window.addEventListener("hashchange", showStudy);
})();
