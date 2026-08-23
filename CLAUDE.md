# CLAUDE.md

## Project Purpose

The AI-Assisted Railway Traffic Decision Support System (DSS) is a prototype
that ingests live railway state data, detects and predicts traffic
conflicts, explains predicted risk, generates and safety-validates
candidate actions, and ranks recommendations for human dispatchers. The
system assists — it does not replace — human decision-making. Every
recommendation must be explainable and auditable.

## Architecture

- **Style:** Modular monolith prototype. All module communication happens
  through narrow, typed, in-process Python interfaces. **Do not use
  microservices.**
- **Backend:** FastAPI + Pydantic + SQLAlchemy
- **Frontend:** React + TypeScript
- **Backend API:** REST + WebSocket
- **Core technologies:** NetworkX, SimPy, XGBoost, SHAP, OR-Tools

## Module Responsibilities

| Module | Responsibility |
|---|---|
| `models` | Shared typed domain contracts (Domain/Pydantic Models): `station`, `train`, `track`, `signal_switch`, `candidate_action`, `safety_result`, `recommendation` |
| `ingestion` | Accept raw external payloads, produce `RawRecord` |
| `validation` | Validate raw records into `ValidatedRecord` or errors |
| `graph` | Build/maintain the railway topology as a `RailwayGraph` (NetworkX) |
| `state_manager` | Own the authoritative `StateSnapshot`, versioned state |
| `simulation` | Project future timelines from state (SimPy) |
| `conflict_detection` | Detect `Conflict[]` from state/simulated timelines |
| `prediction` | Predict `RiskScore` for conflicts (XGBoost) |
| `explanation` | Explain risk predictions via `FeatureContribution[]` (SHAP) |
| `whatif` | Generate `CandidateAction[]` scenarios for a conflict |
| `optimization` | Optimize/rank candidate actions against constraints (OR-Tools) |
| `safety` | Independently validate actions for safety compliance |
| `ranking` | Produce final `Recommendation[]` from safety-passed actions |
| `orchestration` | Coordinate module calls in response to state-change events |
| `audit` | Record decision trails for all recommendation outputs |
| `db` | Persistence layer (SQLAlchemy) |

## Dependency Direction

The architecture is **not** a single linear dependency chain. Modules
depend on each other according to the following dependency map:

- `models` (Domain/Pydantic Models): shared typed contracts consumed by
  backend modules.
- `ingestion` -> `validation`
- `validation` -> `graph`, `state_manager`
- `graph` -> `state_manager`, `simulation`, `conflict_detection`,
  `optimization`, `safety`
- `state_manager` -> `simulation`, `conflict_detection`, `whatif`,
  `optimization`, `safety`
- `simulation` -> `conflict_detection`
- `conflict_detection` -> `prediction`, `whatif`
- `prediction` -> `explanation`, `ranking`
- `whatif` -> `optimization`
- `safety` is independent of `prediction` and `optimization` internals;
  it consumes `state_manager` + `graph` + explicit safety constraints.
- `optimization` consumes `CandidateAction` + `graph` + `state_manager`
  and must not bypass Safety Validation.
- `ranking` consumes safety-passed actions + risk scores + confidence.
- `orchestration` coordinates the required modules; it is **not** a
  dependency of the modules it coordinates.
- `audit` is a cross-cutting capability used at decision points; it is
  not a normal downstream business-logic dependency.
- REST API depends on orchestration/state/audit services.
- WebSocket depends on the API/application service layer.
- Frontend depends only on REST/WebSocket contracts.
- `db` (Database) is an infrastructure/persistence layer and must not
  be treated as a linear business-module dependency.

Modules may consume explicitly defined interfaces and shared domain
models according to the dependency map. They must not create circular
dependencies. `safety` must not depend on `prediction` or
`optimization` internals (see Safety Rules).

## Interface Preservation Rules

The following interface contracts are fixed and must be preserved
exactly (signature and semantics) unless a change is explicitly
requested by the user:

```
ingest(raw_payload) -> RawRecord
validate(raw_record) -> ValidatedRecord | ValidationError[]
build_graph(topology_data) -> RailwayGraph
get_graph() -> RailwayGraph
apply_update(validated_record) -> StateSnapshot
get_current_state() -> StateSnapshot
get_state_at(version) -> StateSnapshot
run_projection(state_snapshot, horizon_minutes) -> SimulatedTimeline
detect_conflicts(state_snapshot, simulated_timeline=None) -> Conflict[]
predict_risk(conflict, features) -> RiskScore
explain(risk_model, features) -> FeatureContribution[]
generate_scenarios(conflict, state_snapshot) -> CandidateAction[]
optimize(candidate_actions, constraints, objective) -> RankedCandidateAction[]
validate_action(candidate_action, state_snapshot) -> SafetyValidationResult
rank(safety_passed_actions, risk_scores, confidence) -> Recommendation[]
handle_state_change(event) -> Recommendation[]
```

- Do not rename, remove, or change the signature of any existing
  interface.
- New modules must **consume** existing interfaces rather than
  duplicating their logic.
- Do not implement future modules early (see `ROADMAP.md` phase order).
- Do not rewrite working modules or modify unrelated modules.
- Do not refactor unrelated code.

## API Contract Rules

The following endpoints are fixed:

```
GET  /health
GET  /network
GET  /trains
GET  /state
POST /state/update
POST /predict-risk
POST /what-if
POST /optimize
POST /validate-action
GET  /suggestions
POST /suggestions/{id}/approve
POST /suggestions/{id}/reject
WS   /ws/operations
```

Endpoint paths, HTTP methods, and their intended responsibilities must
not be changed unless explicitly requested.

## Canonical Folder Structure

This is the canonical repository structure:

```
backend/
  app/
    main.py
    api/
      routes_network.py
      routes_state.py
      routes_prediction.py
      routes_optimization.py
      routes_suggestions.py
      ws_operations.py
    core/
      config.py
      logging_config.py
    models/
    ingestion/
    validation/
    graph/
    state_manager/
    simulation/
    conflict_detection/
    prediction/
    explanation/
    whatif/
    optimization/
    safety/
    ranking/
    orchestration/
    audit/
    db/
      models.py
      session.py
      migrations/
  tests/
    unit/
    integration/
  data/
    synthetic/
    trained_models/
  requirements.txt
  pyproject.toml
frontend/
  src/
    components/
      NetworkView/
      SuggestionFeed/
      ExplanationPanel/
      DataQualityBanner/
      AuditTrailViewer/
    hooks/
      useOperationsSocket.ts
    api/
    App.tsx
  package.json
  tsconfig.json
docs/
  architecture.md
  api_contract.md
  db_schema.md
  ethics_and_safety.md
  limitations.md
  evaluation_methodology.md
```

Agents must not rename, move, or create alternative module directories
unless explicitly requested.

## Safety Rules

- `safety` (Safety Validation) must remain **independent** from the
  internal logic of `prediction` and `optimization`. It validates
  candidate actions against explicit safety constraints, not against
  model internals or optimizer heuristics.
- All decision outputs that reach a human dispatcher must be traceable
  through `audit`.
- Never commit secrets, API keys, passwords, credentials, or `.env`
  files.

## Testing Rules

- Every module requires unit tests.
- Integration tests are required where module boundaries interact.
- Existing tests must remain passing at all times.
- Do not implement a module without also implementing its tests.

## Documentation Rules

- Keep documentation synchronized with implementation.
- Update `PROJECT_STATE.md` and `CHANGELOG.md` whenever a module's
  status changes.
- Do not generate large explanations or unnecessary files.

## Git Rules

- GitHub is the source of truth for project state.
- Do not commit secrets, credentials, or `.env` files.
- Keep commits scoped to the module being worked on.

## AI-Agent Rules

1. **Read `CLAUDE.md` and `PROJECT_STATE.md` before writing any code.**
2. **Implement only the module explicitly requested** — do not
   implement future modules early, and do not touch unrelated modules.
3. Preserve the existing folder structure.
4. Preserve existing interfaces exactly as specified above.
5. Prefer small, typed, testable functions/classes.
6. Avoid unnecessary dependencies.
7. Do not install dependencies unless the task explicitly requires it.
8. Do not generate large explanations or unnecessary files.
9. After changes, update `PROJECT_STATE.md` and `CHANGELOG.md`.

## Token-Efficiency Rules

- Keep responses and generated documentation minimal and scoped to the
  request.
- Do not restate unchanged context.
- Do not produce speculative code, docs, or explanations for
  out-of-scope modules.
- Prefer concise diffs over full-file rewrites when editing existing
  files.
