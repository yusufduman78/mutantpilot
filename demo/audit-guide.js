"use strict";

// This pin covers the reviewed data object, including citations and source URLs.
// It catches mismatched assets. It does not authenticate executable JavaScript.
const auditGuide = (() => {
  const expected = "b47572b6b93f0a16698e8bbca4388957d7912e4de4f3c06b1a1170ecd8b2e489";
  const questions = {
    finding: "What changed?",
    coverage: "What is missing?",
    ties: "Why count ties?",
    limits: "What can’t we tell?",
  };

  async function verify(catalog) {
    if (!catalog || !globalThis.crypto?.subtle) return false;
    const bytes = new TextEncoder().encode(JSON.stringify(catalog));
    const hash = await crypto.subtle.digest("SHA-256", bytes);
    const hex = Array.from(new Uint8Array(hash), n => n.toString(16).padStart(2, "0")).join("");
    return hex === expected;
  }

  function select(studies, hash) {
    if (!hash) return { study: studies[0], topic: "finding" };
    const match = /^#(T[0-9]+)(?:\/([a-z]+))?$/.exec(hash);
    if (!match) return null;
    const study = studies.find(s => s.anchor === match[1]);
    const topic = match[2] || "finding";
    return study && Object.hasOwn(questions, topic) ? { study, topic } : null;
  }

  function explain(study, topic) {
    const { models, audit } = study;
    let rows = [];
    let text;
    if (topic === "coverage") {
      const withRho = models.filter(m => m.rho !== null).length;
      const withRecall = models.filter(m => m.recall !== null).length;
      rows = models.filter(m => m.rho === null || m.recall === null);
      text = `Spearman appears for ${withRho} models and recall for ${withRecall}. ` +
        `${audit.shared_models} have both values, giving ${audit.pairs} distinct pairs. ` +
        (rows.length
          ? `The comparison excludes ${rows.map(m => m.name).join(", ")}. An empty cell means unreported, not zero.`
          : "Every model in this panel has both values.") +
        " This counts models. Their underlying records may differ.";
    } else if (topic === "limits") {
      text = `The archive contains ${study.records.toLocaleString("en-US")} records, including ` +
        `${study.singles.toLocaleString("en-US")} single substitutions. The summaries do not identify the records ` +
        "shared by all models. Recall includes ties at the percentile boundary, so it cannot establish " +
        "how many hits a fixed number of selections would recover.";
    } else if (topic === "finding" || topic === "ties") {
      const ties = topic === "ties";
      const pair = audit.exceptions.find(p => p.outcome === (ties ? "tied" : "reverse"));
      if (pair) {
        rows = pair.models.map(name => models.find(m => m.name === name));
        const [a, b] = rows;
        const comparison = key => a[key].toFixed(3) +
          (a[key] === b[key] ? " = " : a[key] > b[key] ? " > " : " < ") + b[key].toFixed(3);
        text = `Read ${a.name} and ${b.name} in that order. Spearman gives ${comparison("rho")} ` +
          `and recall gives ${comparison("recall")}. ` + (ties
            ? "Equality on either metric counts as one tie at published precision. Unrounded values may differ."
            : "The higher value switches sides. That counts as one reversal.");
      } else if (ties) {
        text = `None of the ${audit.pairs} pairs tie at published precision. Equality on either metric ` +
          "would count as one tie, even if the other values differ.";
      } else {
        text = `The two metrics agree on the order of ${audit.agree} of ${audit.pairs} model pairs. ` +
          "Agreement between model summaries does not mean that the models agree on individual records.";
      }
    } else {
      return null;
    }
    return { citation: `[${study.anchor}]`, text, rows: rows.map(m => m.name) };
  }

  return { questions, verify, select, explain };
})();

if (typeof module !== "undefined") module.exports = auditGuide;
