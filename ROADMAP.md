# ROADMAP.md

This roadmap defines the module build sequence for the AI-Assisted
Railway Traffic Decision Support System. Phases are ordered so that a
module's actual dependencies (see "Dependency Direction" in
`CLAUDE.md`, which is a dependency map, not a single linear chain) are
built before it. A phase should not begin until its required upstream
modules are complete (see `PROJECT_STATE.md` for current status).

| Phase | Name | Notes |
|---|---|---|
| 01 | Foundation | Repo structure, docs, tooling baseline |
| 02 | Domain / Pydantic Models (`models`) | Shared typed contracts: `station`, `train`, `track`, `signal_switch`, `candidate_action`, `safety_result`, `recommendation` |
| 03 | Database | SQLAlchemy schema and persistence layer (`db`) |
| 04 | Ingestion | `ingest(raw_payload) -> RawRecord` |
| 05 | Validation | `validate(raw_record) -> ValidatedRecord \| ValidationError[]` |
| 06 | Graph / NetworkX | `build_graph`, `get_graph` — railway topology |
| 07 | State Manager | `apply_update`, `get_current_state`, `get_state_at` |
| 08 | Simulation / SimPy | `run_projection(state_snapshot, horizon_minutes) -> SimulatedTimeline` |
| 09 | Conflict Detection | `detect_conflicts(state_snapshot, simulated_timeline=None) -> Conflict[]` |
| 10 | XGBoost Prediction | `predict_risk(conflict, features) -> RiskScore` |
| 11 | SHAP Explanation | `explain(risk_model, features) -> FeatureContribution[]` |
| 12 | What-If Engine | `generate_scenarios(conflict, state_snapshot) -> CandidateAction[]` |
| 13 | Safety Validation | `validate_action(candidate_action, state_snapshot) -> SafetyValidationResult` (independent of prediction/optimization internals) |
| 14 | OR-Tools Optimization | `optimize(candidate_actions, constraints, objective) -> RankedCandidateAction[]` |
| 15 | Ranking | `rank(safety_passed_actions, risk_scores, confidence) -> Recommendation[]` |
| 16 | Orchestration | `handle_state_change(event) -> Recommendation[]` |
| 17 | Audit | Decision-trail recording for auditability |
| 18 | FastAPI REST API | Expose backend functionality over REST |
| 19 | WebSocket | Real-time state/recommendation streaming |
| 20 | Frontend | React + TypeScript UI, communicates only via REST/WebSocket |
| 21 | Integration Testing | Cross-module integration test coverage |
| 22 | Evaluation | End-to-end system evaluation against project goals |

## Current Status

See `PROJECT_STATE.md` for the current phase, completed work, and next
module.
