# Incident CSV intake contract v1

Design baseline for [BRD-01 through BRD-05](requirements.md). See the [logical data model](intake-model.md). This defines expected behavior. The loader, review queue, and Snowflake SQL are not implemented yet.

## File and row format

Accept UTF-8 CSV with an optional UTF-8 BOM, a comma delimiter, and standard double-quote escaping. The header must match this list exactly and in order. A file with no data records, invalid UTF-8, an invalid header, or malformed CSV quoting is rejected as a file and does not enter review. A successfully parsed record with the wrong number of fields is a row-level error. Data record numbers are one-based and exclude the header. A quoted multiline record counts as one record.

| Column | Required | Normalization and validation |
| --- | --- | --- |
| `source_system` | Yes | Trim and uppercase. Only `DESK_CSV` in v1. |
| `source_incident_id` | Yes | Trim and uppercase. One to 40 ASCII letters, digits, hyphens, or underscores. |
| `source_revision` | Yes | Trim. Positive base-10 integer, at most nine digits, no leading zero. |
| `reported_at_utc` | Yes | Trim. A valid calendar date and time in exact `YYYY-MM-DDTHH:MM:SSZ` format. |
| `asset_code` | Yes | Trim and uppercase. Must resolve to a seeded asset. |
| `venue_code` | Yes | Trim and uppercase. Must resolve to a seeded venue. |
| `summary` | Yes | Trim. One to 160 characters. Preserve internal spacing and case. Normalize CRLF and CR to LF. |
| `details` | No | Trim. At most 2,000 characters. Preserve internal spacing and case. Normalize CRLF and CR to LF. Blank becomes an empty string. |

Trim only spaces, tabs, CR, and LF at the boundaries. Case-insensitive code fields accept ASCII characters only. Retain original submitted values and record positions before applying any normalization. For rejected files retain batch metadata, hash, original bytes, and the file reason for diagnosis. Calculate a SHA-256 hash of the exact original bytes for every upload. A repeated upload gets a separate batch ID for traceability. The file hash is evidence, not the deduplication key.

| Scope | Reason codes |
| --- | --- |
| File | `INVALID_UTF8`, `INVALID_HEADER`, `MALFORMED_CSV`, `NO_DATA_ROWS` |
| Row | `WRONG_COLUMN_COUNT`, `REQUIRED_FIELD`, `UNSUPPORTED_SOURCE`, `INVALID_SOURCE_INCIDENT_ID`, `INVALID_REVISION`, `INVALID_REPORTED_AT`, `UNKNOWN_ASSET`, `UNKNOWN_VENUE`, `SUMMARY_TOO_LONG`, `DETAILS_TOO_LONG` |

Publish field names alongside applicable row reasons. Use `REQUIRED_FIELD` for a blank required value instead of additionally reporting that value as unknown or invalid. A wrong-width record is blocked without field-level checks. An invalid row never competes with a valid candidate.

## Identity and payload

The business key is the pair `(source_system, source_incident_id)`. Revisions are scoped to this key. Asset, venue, reported time, and summary are not identity. A correction carries the complete replacement payload for the same key at a higher revision. Report time and upload time do not decide which revision wins. A blank field is not a patch instruction.

Compare payload equality over this ordered tuple of normalized strings: `(reported_at_utc, asset_code, venue_code, summary, details)`. A payload fingerprint can index the comparison, but the normalized tuple defines equality. Fingerprints must not include batch ID, row number, identity, or revision. If persisted, encode each tuple field as its UTF-8 byte count in decimal, an ASCII colon, then the original UTF-8 bytes. Concatenate the five frames and hash with SHA-256. This avoids collisions caused by delimiters embedded in text.

## Classification and review

1. Validate rows first. Group valid rows by business key and keep only the highest valid revision in that batch eligible. Classify lower rows as `STALE_IN_BATCH`. Do not fall back to a lower valid revision when the highest has competing payloads.
2. At the highest revision, group identical payloads. The earliest data record is the representative for each distinct payload. Keep subsequent copies with their row-level lineage and mark them `DUPLICATE_IN_BATCH`. If multiple distinct payloads compete, the batch cannot choose between them. Compare each representative to curated state and send otherwise promotable representatives to a `BATCH_CONFLICT` group.
3. Compare each representative against the current accepted revision for the key.
   - Lower revision → `STALE_REVISION`, even if it was once accepted.
   - Same revision and same payload → `REPLAY`. Keep the raw and staging evidence. Do not change any curated data, including timestamps and work-order links.
   - Same revision and different payload → `REVISION_CONFLICT`, unless a prior decision already applies to that exact candidate.
   - Greater revision → `CORRECTION_PENDING`. If the key has no curated row → `NEW_PENDING`.
4. For an eligible candidate, use `(business key, revision, exact normalized payload)` to reuse an open review or a prior decision. Classify extra sightings of an open candidate as `PENDING_REPLAY`. If a reviewer already kept the current record for that candidate, classify repeat sightings as `KEPT_CURRENT`. If the current record has since replaced a previously accepted candidate at the same revision, classify its repeat sightings as `SUPERSEDED_PAYLOAD`. None creates a new review or changes curated data.
5. The reviewer sees incoming and current values side by side and chooses **Accept incoming** or **Keep current**. If nothing is accepted yet, **Keep current** means leaving the incident uncreated. On a batch conflict, accepting one candidate closes the group and records **Keep current** for the other open candidates in that group. Keeping one candidate does not resolve the others. Check the current accepted revision and version again when saving. If either changed since the reviewer opened the record, refresh the comparison before applying a decision. Never apply an older revision.

Promotion uses a single resolved incoming candidate per business key in a write. Accepting an incoming candidate inserts an incident or updates its current normalized payload in place. It records the source row, revision, prior accepted version if any, decision author, and decision time. Replacing an existing payload does not recreate the incident or its work order. To preserve this contract, the promotion step must commit the decision and accepted version together and reject a stale reviewer action rather than letting the last write win.

## Acceptance evidence

The [fixture walkthrough](../fixtures/intake/README.md) covers clean input, blocked rows, in-batch duplicates and conflicts, higher revisions, same-revision conflicts, stale input, and replay. The offline check exercises the fixture expectations against a test-only interpretation of the contract. Snowflake loading, transactional review, and SQL writes need separate verification.
