# Project State

## Current Phase

Prototype decision-support extension and regression validation

## Status

ACTIVE / STABLE

## Completed Work

- Preserved the existing ML risk prediction flow at `/predict`.
- Added demo railway network, train, block, and signal data for the local DSS prototype.
- Added planning and recommendation endpoints for block work requests and corridor conflict handling.
- Added frontend dashboard elements for network visualization, train detail rendering, and AI recommendation review.
- Fixed the date parsing issue in the planning workflow by normalizing ISO timestamps to UTC before comparison.
- Added algorithm-backed DSS services:
  - SimPy projects train movement and block occupancy.
  - XGBoost predicts risk from the existing processed feature data.
  - SHAP explains the XGBoost risk prediction with feature contributions.
  - OR-Tools CP-SAT selects the best action from generated alternatives.
- Added simulation-aware work allocation: requests are moved to a free window
  with no projected train occupancy or overlapping department work, targeting
  zero added train delay and low collision risk.

## Verification

- Backend regression suite passed:
  - `python -m pytest backend/tests/test_dss_api.py -q`
  - Result: `3 passed in 3.68s`

## Notes

- The project remains a prototype using demo railway data rather than live telemetry.
- The persisted legacy model remains the implementation behind `/predict`; the XGBoost model powers the new DSS analysis path.
- Human controller approval remains required before operational action.

## Next Module

Additional backend/frontend refinement and integration validation.