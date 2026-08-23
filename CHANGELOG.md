# CHANGELOG.md

All notable changes to this project are documented in this file.

## [unreleased]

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
