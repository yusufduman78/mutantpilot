# Guided introduction: usability checklist

Refs [#57](https://github.com/yusufduman78/mutantpilot/issues/57). The [guided introduction](../demo/tour.html) is an optional six-step route for a first-time reader. It opens from **New to MutantPilot?** on the workspace page and does not replace the [rehearsal guide](course-rehearsal.md) or the presenter route.

## What it covers

1. The research question: whether a better whole-list ranking also finds more bright variants in a small shortlist.
2. The two archived GFP scans and the five held-out position folds.
3. An individual example: one held-out fold in **History study**, with outcomes sealed until the presenter reveals them.
4. The aggregate: why one fold can differ from the five-fold average in **Model benchmarks**.
5. Why weighted Spearman and bright hits at 25 can move in opposite directions (18 of 30 avGFP splits, 10 of 30 cgreGFP splits, from `demo/metric-conflict-data.js`).
6. The limits of retrospective evidence.

## Design rules

- The position lives only in the URL hash (`#step-1` … `#step-6`, `#done`). The page never reads or writes browser storage and loads no archived measurements, so it cannot overwrite a draft, change a saved study or reveal a sealed result.
- Back, Next, Exit and Restart are always in the same place. Exit returns to the workspace at any step. Browser Back and Forward follow the steps.
- The Left and Right arrow keys move between steps unless a link or button has focus. Focus moves to the new step heading after each move.
- The page works offline from `file://` and from `scripts/launch_workspace.py`. It uses no new dependencies.
- The step fade is shown only when the system allows motion. The layout fits a 390 px phone screen.
- Returning users are unaffected: the workspace navigation and all other pages are unchanged, and the introduction never opens on its own.

## Automated checks

`node --test tests/test_tour.cjs` checks the step rules, local-only links, the storage ban and that the quoted split counts match the archived data. `tests/browser/tour.spec.cjs` checks completion, early exit, Back, Restart, reload, the skip link, keyboard use, a 390 px viewport with reduced motion, the loopback launcher and unchanged storage in Chromium.

## Human usability check

These items need a person. Automated checks do not complete them, and they do not complete [#37](https://github.com/yusufduman78/mutantpilot/issues/37).

- [ ] A reader who has not seen the project finishes the six steps and can explain the difference between one fold and the aggregate.
- [ ] The text is readable on the presentation projector at the back of the room.
- [ ] The tour is tried once with a screen reader (Narrator or VoiceOver) and the step changes are announced.
- [ ] A teammate runs it on Windows from a clean checkout, both from the file and through the launcher.

Record the reviewer, platform and commit here or on #57.

## Remaining presentation risks

- The tour links to the dataset explorer, which shows archived avGFP outcomes. Step 2 warns about this, but a presenter who clicks through during the talk will show outcomes before the class predicts them.
- The course report link opens a Markdown file. Browsers show it as plain text.
- The rest of the workspace targets a 1280 px window. Only the introduction is checked on a narrow screen.
