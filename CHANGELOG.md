# CHANGELOG.md

All notable changes to this project are documented in this file.

## [unreleased]

### 2026-08-25 — DSS prototype stability and validation

- Preserved the existing `/predict` risk-prediction route and ML model usage.
- Added demo railway network, train, signal, and block data for the decision-support prototype.
- Added block-planning logic for corridor conflict analysis, feasible-window evaluation, and AI recommendation generation.
- Added frontend dashboard enhancements for the network graph, selected train details, and recommendation cards.
- Fixed ISO datetime normalization so request windows are compared correctly in UTC.
- Added SimPy movement simulation, XGBoost DSS risk prediction, SHAP explanations,
  and OR-Tools CP-SAT action optimization.
- Added free-window allocation that checks projected block occupancy and work
  overlaps before assigning a department request.
- Verified the backend regression suite passes: `4 passed`.

### 2026-08-24 — Domain / Pydantic Models Completed

- Completed Phase 02 — Domain / Pydantic Models.
- Implemented shared domain models:
  - `station`
  - `train`
  - `track`
  - `signal_switch`
  - `candidate_action`
  - `safety_result`
  - `recommendation`
- Added unit tests covering all Phase 02 domain models.
- All 38 unit tests passed.
- Preserved the fixed domain interfaces and framework-independent model boundary.

- Replaced the linear "Dependency Direction" chain in `CLAUDE.md` with
  a non-linear dependency map reflecting actual module relationships
  (graph/state_manager as shared upstream dependencies, safety and
  audit as independent/cross-cutting, orchestration as a coordinator
  rather than a dependency, db as infrastructure).
- Added `models` (Domain/Pydantic Models) to Module Responsibilities:
  `station`, `train`, `track`, `signal_switch`, `candidate_action`,
  `safety_result`, `recommendation`.
- Updated dependency rule wording to permit consumption of shared
  domain models per the dependency map, prohibiting circular
  dependencies.
- Updated `ROADMAP.md` phase 02 description and framing for
  consistency; existing interface contracts unchanged.

### 2026-08-23 — Project Initialization

- Initialized repository documentation: `CLAUDE.md`, `ROADMAP.md`,
  `PROJECT_STATE.md`, `CHANGELOG.md`.
- Established architecture as source of truth: modular monolith
  prototype (FastAPI + Pydantic + SQLAlchemy backend, React + TypeScript
  frontend, REST + WebSocket API).
- Recorded 22-phase module dependency order in `ROADMAP.md`.
- Recorded existing interface contracts and AI-agent rules in
  `CLAUDE.md`.
- No application code, dependencies, or folder structure changed.
