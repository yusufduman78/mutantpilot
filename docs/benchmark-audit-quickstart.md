# Audit a published result offline

The catalog contains four frozen ProteinGym study summaries. It reads bundled files, not uploaded data or live leaderboards. No model or Python packages are needed to read it.

## Trace a value

1. Extract the whole folder and open [demo/audit.html](../demo/audit.html) in a browser with JavaScript enabled. GitHub’s file viewer shows the source, not the app.
2. In **Filter studies**, enter `growth t3`, then select **Yeast Hsp82** and **What is missing?** The address should end in [#T3/coverage](../demo/audit.html#T3/coverage).
3. Open **Source extract · CSV** and **Audit & hashes · JSON** at the bottom of the page. In the [CSV extract](../results/benchmark_extract.csv), find `HSP82_YEAST_Mishra_2016` and the exact model name. In the [JSON catalog](../results/benchmark_catalog.json), find the same `dms_id` under `studies`, then check its `models` entries.

The filter narrows the study links, not the open evidence panel. For example, typing `t4` shows the T4 link but leaves T3 open until you select T4. Check the study heading before copying a value. Choose **Clear filter** to show every study link.

| Model | CSV: Spearman / Top_recall | JSON: rho / recall | Browser |
| --- | --- | --- | --- |
| ESM-1v (ensemble) | 0.556 / 0.192 | 0.556 / 0.192 | 0.556 / 0.192 |
| Protriever | both blank | null / null | Unreported / Unreported |

Recall 0.192 means 19.2%. A blank is not zero. Four models report both metrics, so there are six distinct pairs. This counts **models**, not records shared by the models.

## Cite the evidence

**Copy evidence link** keeps the currently open study and question. If automatic copy is unavailable, the field is selected for manual copying. The JSON button may open the data in a tab instead of downloading; you can save it there or open it in the extracted `results/` folder.

Share the fragment, not a local `file:` or `localhost` URL. For example: **T3/coverage · HSP82_YEAST_Mishra_2016 · ESM-1v (ensemble) · Top_recall = 0.192**. Include the catalog `revision` so the reader can find the same source snapshot. The revision identifies the upstream ProteinGym snapshot, not this checkout. The catalog’s `extract_sha256` covers the local CSV. Each `sources` entry identifies a full upstream metric table by URL and SHA-256. These hashes do not verify the separately transcribed study labels, counts or DOIs. [Reproduction checks](research/2026-12-14-benchmark-audit-landscape.md#reproduction-and-limits) distinguish local checks from network verification.

Finding more studies in the menu is a navigation feature, not more evidence for a claim. Even two studies matching `growth` have different readouts and underlying records. Keep results separate; do not pool them or infer transfer to another study. Recall includes boundary ties; it cannot establish recovery at a fixed budget.

## If the browser cannot verify the catalog

If you extracted the audit-only ZIP, follow the loopback instructions in `START-HERE.txt`. From a full checkout, run `python3 scripts/launch_workspace.py --port 0` (Windows: `py -3 scripts/launch_workspace.py --port 0`). Append `demo/audit.html#T3/coverage` to the printed address ending in `/`. Stop with Ctrl+C. If verification still fails, restore matching files from the same revision rather than bypassing the check.
