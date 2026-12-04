# Intake logical data model

This model separates what arrived, what the reviewer decided, and what the repair team acts on. It is a design for the [intake contract](intake-contract.md), not a deployed schema.

```mermaid
erDiagram
    INTAKE_BATCH ||--o{ RAW_ROW : contains
    RAW_ROW ||--o| STAGED_ROW : normalizes_to
    REVIEW_CANDIDATE o|--|{ STAGED_ROW : groups_sightings
    REVIEW_CANDIDATE ||--o| REVIEW_DECISION : receives
    REVIEW_DECISION ||--o| INCIDENT_VERSION : accepts
    INCIDENT ||--|{ INCIDENT_VERSION : retains
    ASSET ||--o{ INCIDENT_VERSION : identifies
    VENUE ||--o{ INCIDENT_VERSION : locates
    INCIDENT ||--o| WORK_ORDER : links
```

| Entity | Logical key | Responsibility |
| --- | --- | --- |
| Intake batch | `batch_id` | Keep upload timestamp, filename, original byte digest, source bytes or retained-object reference, and file status. A rejected file can have no rows. |
| Raw row | `(batch_id, data_record_number)` | Retain original parsed field strings in order, including wrong-width records. The stored upload retains exact quoting, encoding, and line endings. |
| Staged row | Same as raw row | Store normalized values where possible, reasons with field names, row classification, and candidate or representative-row references where applicable. |
| Review candidate | `candidate_id` with unique `(source_system, source_incident_id, source_revision, normalized payload)` | Group sightings of the same incoming value without losing lineage. A conflict group points to competing candidates for the same key and revision. |
| Review decision | `decision_id` with one final disposition per candidate | Retain outcome, selected staged-row source, reviewer, decision time, and the current version seen during review. |
| Incident | `incident_id` with unique `(source_system, source_incident_id)` | Keep the durable incident ID and a pointer to its latest accepted version. |
| Incident version | `version_id` with unique `(incident_id, version_number)` | Keep the complete accepted payload, source revision, accepted decision, and previous version. Version number increments per acceptance and is independent of source revision. |
| Asset / Venue | `asset_code` / `venue_code` | Provide fictional reference records used for validation and display. Accepted versions point to exactly one of each. |
| Work order | `work_order_id` with unique `incident_id` in the MVP | Keep repair ownership and status separate from intake. A correction can change the current accepted payload without creating a new work order. |

The diagram shows the stable relationships. A decision's checked version is optional for a new incident. The current-version pointer must refer to a version belonging to the same incident. A candidate's chosen source row must belong to that candidate, and an accepted version must trace to an **Accept incoming** decision.

The key and cardinality rules are application invariants. The implementation must validate them during writes and test them in Snowflake. A diagram alone cannot enforce them.
