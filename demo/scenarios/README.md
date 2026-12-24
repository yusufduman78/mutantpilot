# Prepared demo scenarios

Open [New study](../history.html) in a local browser. Pick a prepared scenario and select **Load scenario** to set the fold, budget, and both histories together. Each shortlist marks shared records and records unique to that history. Use **Reveal measurements** after comparing the lists.

To demonstrate file upload, first set the fold and budget shown below. Upload each CSV to its matching history panel. Download the files below or use the selected scenario’s download links on the study screen.

| Scenario | Test fold | Selection budget | History A | History B |
| --- | --- | --- | --- | --- |
| Fold 1 · 10 selections | 1 | 10 | [84 past measurements](fold-1-budget-10/history-a-10-percent.csv) | [840 past measurements](fold-1-budget-10/history-b-100-percent.csv) |
| Fold 2 · 25 selections | 2 | 25 | [88 past measurements](fold-2-budget-25/history-a-10-percent.csv) | [880 past measurements](fold-2-budget-25/history-b-100-percent.csv) |

## Expected results

| Scenario | Shared selections | Bright hits in A | Bright hits in B | Expected random bright hits |
| --- | --- | --- | --- | --- |
| Fold 1 · 10 selections | 0 of 10 | 0 | 1 | 1.02 |
| Fold 2 · 25 selections | 3 of 25 | 2 | 3 | 2.57 |

Ask which selections changed before revealing the results. Then compare the bright-hit counts with the random expectation for that fold. Both histories use archived avGFP measurements from the same eligible training pool. History A contains the recorded 10% subset and History B contains the full pool. See the [course report](../../report/mutantpilot-report.md#recovery-with-fewer-training-measurements) for results aggregated across folds and repeated draws.
