# Requirements

Status: planning baseline. All requirements below are unimplemented.

## Problem and users

Incident details arrive from different venues at different times. An incomplete report should stay visible without turning into an incorrect work order, and a repeated import should not inflate the repair backlog.

- **Crew lead:** submits a batch of incident reports and checks what needs correction.
- **Intake reviewer:** resolves incomplete rows and duplicates before promotion.
- **Repair coordinator:** tracks linked equipment and work orders and reviews the open queue.

These are workflow personas, not a claim that the MVP implements authentication or role-based access control.

## MVP acceptance criteria

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| BRD-01 | Batch intake and lineage | A documented synthetic CSV loads into Snowflake raw storage. Every row remains traceable to a batch and source row. Malformed files and validation failures have distinguishable, actionable outcomes. |
| BRD-02 | Staging and validation | Raw input stays intact. Staging normalizes types and flags missing required data, unrecognized asset or venue references, and invalid values. A mixed batch exposes row numbers and reason codes without promoting blocked rows. |
| BRD-03 | Duplicate review | Matching submissions with the same source identity cannot create two curated incidents. Contradictory payloads for one identity go to review. The reviewer can explicitly keep the existing record or accept a correction, with a recorded disposition. |
| BRD-04 | Corrected upload and replay | A corrected submission updates the intended incident using deterministic SQL MERGE with at most one eligible source row per target. An identical replay leaves curated counts, links, and business values unchanged. A stale submission cannot undo an accepted correction. |
| BRD-05 | Asset, venue, and work-order links | An accepted incident displays its linked asset and venue. A reviewer can create or open one linked work order per incident in the MVP. Repeated submission of the creation action does not create a second work order. |
| BRD-06 | Type-specific follow-up | At least two fictional equipment categories use distinct required follow-up fields. The record retains those answers, and the UI identifies what is missing before marking work resolved. |
| BRD-07 | Streamlit review and repair workflow | A reviewer can move from intake queue to flagged row to linked work order. The interface includes explicit empty, error, and success states, keyboard-operable controls, and status labels that do not rely on color. |
| BRD-08 | Operations reporting | One report shows open work orders by venue and status, with documented status inclusion rules and totals that reconcile to curated work-order rows. |
| BRD-09 | Reproducible demo | The repo includes an ERD, setup and reset steps, synthetic fixtures, expected results, and a walkthrough. Automated checks cover clean, rejected, duplicate, corrected, and replayed cases. Document separately what ran against Snowflake and what ran locally. |

## Data flow

Raw preserves submitted content and provenance. Staging parses rows, checks references, and classifies exceptions. Curated contains accepted incidents, assets, venues, and work orders. Streamlit makes exceptions and work orders usable by a crew. Reporting reads curated data.

The [intake contract](intake-contract.md) defines source identity, revision precedence, and validation codes. The [logical model](intake-model.md) describes the review and acceptance records. The review design will show the submitted and existing values together before someone accepts a conflicting correction.

## Scope boundaries

The public demo will use synthetic CSVs and original implementation only. It will not use employer data, code, internal schema, screenshots, credentials, or branding. Inventory purchasing, production identity integration, notifications, and automated warehouse scheduling are outside the MVP.
