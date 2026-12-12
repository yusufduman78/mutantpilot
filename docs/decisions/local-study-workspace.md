# Keep the classroom workspace browser-based

Proposed · 12 December 2026

Related issue [#29](https://github.com/yusufduman78/mutantpilot/issues/29)

## Context and options

The selection replay and historical CSV comparison already run in a browser with bundled assets. A local FastAPI service and React client could own a study catalog and start Python training jobs. That approach would add service and client dependencies, a data migration and another process to run during class. Extending the existing HTML and JavaScript supports the initial presentation and local history features with fewer steps. The research scripts can keep their documented offline entry points.

## Decision and rationale

The first slice uses the existing pages under a single local origin. The home page links to fixed classroom scenarios and the five-fold reference benchmark. A versioned session draft records each page's configuration and reveal state so the same tab can move between views. The existing replay validator checks single-fold snapshots. For historical CSV studies, session drafts store eligible archive identifiers and reconstruct the inputs with the pinned archive. The draft includes no unrevealed test measurements.

## Consequences

A standard-library HTTP server provides a stable local origin for browser storage. The original file-based pages remain usable. Browser storage can be unavailable in some configurations, so the study pages show an inline message in that case. Issue #30 owns durable named records and legacy import. Revisit a local service if the team needs in-app training or shared storage. PR #26 and PR #28 can be wired in after they reach main. This slice uses the existing benchmark while those PRs are pending.
