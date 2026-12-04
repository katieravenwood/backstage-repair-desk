# Synthetic intake fixtures

All equipment, venues, and incident records are fictional. The header and reason codes follow the [intake contract v1](../../docs/intake-contract.md).

Load `assets.csv` and `venues.csv` as reference data. Then follow the eight runs in [expected.json](expected.json) in order. Each run describes the file to submit, row outcomes **before review**, explicit reviewer acceptances by data-record number, accepted version counts, and the remaining review queue. The pair for each accepted incident is `[source revision, accepted version number]`. File replays use the original file again deliberately.

The first batch includes an escaped quote and comma, an embedded newline, a short row, a missing key reference, two unknown references, and a duplicate that normalizes to the same payload. It also tests that an invalid newer record cannot block an older valid record. In the conflict for `RD-104`, accepting record 6 closes record 7 without creating a second incident.

For the later walkthrough, link a work order to `RD-101` after its first acceptance. Confirm that both accepted corrections keep the same incident and work-order IDs. Before and after a replay, compare the full curated state, including timestamps, even though the upload receives a new batch ID. The fixture check below does not exercise work orders or a warehouse.

Run the offline fixture check from the repository root with Python 3.10 or newer.

```sh
python -m unittest discover -s tests -v
```
