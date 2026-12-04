# Roadmap and future features

These are target windows, not release promises. Land reviewable changes as they are completed and tested. Use the changelog for what shipped and the roadmap for what is next.

| Target window | Milestone | Suggested commits | Evidence |
| --- | --- | --- | --- |
| Dec 1–4, 2026 | Planning baseline | `docs: establish Backstage Repair Desk planning baseline` | README, requirements, changelog, roadmap |
| Dec 7–11 | Intake contract and model | `docs: define intake contract and ERD`, `test: add synthetic intake fixtures` | Stable keys and revision rules, expected results for clean and messy batches (BRD-01–04) |
| Dec 14–18 | Snowflake raw and staging | `feat: add raw Snowflake batch intake`, `feat: validate and classify intake rows` | Reconciled counts and reproducible reason codes (BRD-01–02) |
| Dec 21–24 | Curated records and replay | `feat: merge reviewed intake into curated records`, `test: verify corrections and replay` | Duplicate, conflict, stale revision, and replay scenarios (BRD-03–05) |
| Dec 28–Jan 1, 2027 | Streamlit intake review | `feat: build intake review queue`, `feat: add duplicate comparison and disposition` | Mixed batch walkthrough with empty and error states (BRD-03, BRD-07) |
| Jan 4–8 | Work orders and report | `feat: link work orders and category follow-ups`, `feat: report open repairs by venue` | End-to-end workflow and reconciled reporting (BRD-05–08) |
| Jan 11–15 | Verification and portfolio preview | `test: verify end-to-end demo scenarios`, `docs: publish reproducible walkthrough` | Test results by environment, setup/reset instructions, walkthrough, optional preview tag once criteria pass (BRD-09) |

The intake design and fixture milestone was completed on Dec 4. See the [intake contract](intake-contract.md), [logical model](intake-model.md), and [synthetic fixture runs](../fixtures/intake/README.md). BRD-01–04 still require pipeline implementation and Snowflake evidence.

## Future feature implementation list

| Feature | Possible first slice | Revisit when |
| --- | --- | --- |
| Multi-source intake | Add a second CSV contract with source-specific identity and validation. | The initial contract and correction behavior are stable. |
| Batch operations | Validate a proposed batch resolution and preview its effect before applying it. | Single-row decisions are reliable and repetitive review is measurable. |
| Repair history and turnaround | Add a timeline and report elapsed time from intake to resolution. | Work-order status transitions have dependable timestamps. |
| Role-specific permissions | Separate submit, review, and repair capabilities and record decision authors. | The app needs shared access beyond a fictional portfolio demo. |
| Snowflake Streams and Tasks | Prototype incremental scheduling and retain replay and failure visibility. | Measured batch volume or latency justifies the added machinery. |
| Notifications | Send a digest for aging or high-priority repairs. | Priority rules and ownership are stable. |

## Definition of done

Tie each implementation change to a requirement or defect, record how it was tested, and distinguish a local pass from a Snowflake or deployment pass. Use small, coherent commits with their real dates. Update the changelog when behavior changes and the roadmap when sequencing changes. Leave unrelated portfolio launch work independent.
