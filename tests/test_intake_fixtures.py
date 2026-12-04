"""Offline executable specification for the synthetic fixture sequence.

This reference model is test code, not the ingestion pipeline. No database,
storage, UI, or concurrency behavior is exercised here.
"""

import csv
import io
import json
import re
import unittest
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "intake"
HEADER = (
    "source_system", "source_incident_id", "source_revision", "reported_at_utc",
    "asset_code", "venue_code", "summary", "details",
)
OPEN_STATUSES = {"NEW_PENDING", "CORRECTION_PENDING", "REVISION_CONFLICT", "BATCH_CONFLICT"}


def parse_file(contents):
    try:
        decoded = contents.decode("utf-8-sig")
    except UnicodeDecodeError:
        return "INVALID_UTF8", []
    reader = csv.reader(io.StringIO(decoded, newline=""), strict=True)
    try:
        if tuple(next(reader, ())) != HEADER:
            return "INVALID_HEADER", []
        records = list(reader)
    except csv.Error:
        return "MALFORMED_CSV", []
    return (None, records) if records else ("NO_DATA_ROWS", [])


@dataclass(frozen=True)
class Candidate:
    key: tuple[str, str]
    revision: int
    payload: tuple[str, str, str, str, str]


def validate(record, assets, venues):
    if len(record) != len(HEADER):
        return "WRONG_COLUMN_COUNT", None
    fields = dict(zip(HEADER, (value.strip(" \t\r\n") for value in record)))
    reasons = []
    for field, value in fields.items():
        if field != "details" and not value:
            reasons.append(f"REQUIRED_FIELD:{field}")
            continue
        reason = None
        if field == "source_system" and (not value.isascii() or value.upper() != "DESK_CSV"):
            reason = "UNSUPPORTED_SOURCE"
        elif field == "source_incident_id" and not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", value):
            reason = "INVALID_SOURCE_INCIDENT_ID"
        elif field == "source_revision" and not re.fullmatch(r"[1-9][0-9]{0,8}", value):
            reason = "INVALID_REVISION"
        elif field == "reported_at_utc":
            try:
                if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
                    raise ValueError("Timestamp format")
                datetime.fromisoformat(value[:-1] + "+00:00")
            except ValueError:
                reason = "INVALID_REPORTED_AT"
        elif field == "asset_code" and (not value.isascii() or value.upper() not in assets):
            reason = "UNKNOWN_ASSET"
        elif field == "venue_code" and (not value.isascii() or value.upper() not in venues):
            reason = "UNKNOWN_VENUE"
        elif field in {"summary", "details"}:
            fields[field] = value.replace("\r\n", "\n").replace("\r", "\n")
            if len(fields[field]) > (160 if field == "summary" else 2000):
                reason = f"{field.upper()}_TOO_LONG"
        if reason:
            reasons.append(f"{reason}:{field}")
    if reasons:
        return "|".join(reasons), None
    payload = (
        fields["reported_at_utc"], fields["asset_code"].upper(), fields["venue_code"].upper(),
        fields["summary"], fields["details"],
    )
    return None, Candidate(
        (fields["source_system"].upper(), fields["source_incident_id"].upper()),
        int(fields["source_revision"]), payload,
    )


class FixtureReference:
    def __init__(self, assets, venues):
        self.assets, self.venues = assets, venues
        self.current = {}
        self.decisions = {}
        self.open = set()

    def classify(self, candidate, competing):
        existing, _ = self.current.get(candidate.key, (None, 0))
        if existing and candidate.revision < existing.revision:
            return "STALE_REVISION"
        if candidate == existing:
            return "REPLAY"
        if candidate in self.decisions:
            return "SUPERSEDED_PAYLOAD" if self.decisions[candidate] == "accept" else "KEPT_CURRENT"
        if candidate in self.open:
            return "PENDING_REPLAY"
        if competing:
            return "BATCH_CONFLICT"
        if not existing:
            return "NEW_PENDING"
        return "REVISION_CONFLICT" if candidate.revision == existing.revision else "CORRECTION_PENDING"

    def submit(self, records):
        statuses, candidates, by_key = {}, {}, defaultdict(list)
        for number, record in enumerate(records, 1):
            reasons, candidate = validate(record, self.assets, self.venues)
            if reasons:
                statuses[number] = reasons
            else:
                candidates[number] = candidate
                by_key[candidate.key].append(number)
        conflict_groups = {}
        for numbers in by_key.values():
            highest = max(candidates[n].revision for n in numbers)
            representatives = {}
            for number in numbers:
                candidate = candidates[number]
                if candidate.revision < highest:
                    statuses[number] = "STALE_IN_BATCH"
                elif candidate in representatives:
                    statuses[number] = "DUPLICATE_IN_BATCH"
                else:
                    representatives[candidate] = number
            competing = len(representatives) > 1
            for candidate, number in representatives.items():
                statuses[number] = self.classify(candidate, competing)
                if statuses[number] in OPEN_STATUSES:
                    self.open.add(candidate)
                if competing:
                    conflict_groups[number] = set(representatives)
        return [statuses[n] for n in range(1, len(records) + 1)], candidates, conflict_groups

    def accept(self, candidate, conflict_group):
        existing, version = self.current.get(candidate.key, (None, 0))
        if candidate not in self.open or (existing and candidate.revision < existing.revision):
            raise ValueError("Candidate is no longer eligible")
        self.current[candidate.key] = (candidate, version + 1)
        self.decisions[candidate] = "accept"
        self.open.remove(candidate)
        for competitor in (conflict_group - {candidate}) & self.open:
            self.open.remove(competitor)
            self.decisions[competitor] = "keep"


def codes(file, column):
    with (FIXTURES / file).open(encoding="utf-8", newline="") as stream:
        values = [row[column] for row in csv.DictReader(stream)]
    if not values or any(not value for value in values) or len(set(values)) != len(values):
        raise ValueError(f"Invalid reference codes in {file}")
    return set(values)


class IntakeFixturesTest(unittest.TestCase):
    def test_expected_review_sequence(self):
        expected = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
        model = FixtureReference(codes("assets.csv", "asset_code"), codes("venues.csv", "venue_code"))
        for upload in expected:
            with self.subTest(run=upload["run"]):
                error, records = parse_file((FIXTURES / upload["file"]).read_bytes())
                self.assertEqual(upload.get("file_error"), error)
                before = model.current.copy()
                statuses, candidates, conflicts = model.submit(records)
                self.assertEqual(upload["rows"], statuses)
                self.assertEqual(before, model.current, "Intake must not promote without review")
                for row in upload["accept_rows"]:
                    self.assertIn(statuses[row - 1], OPEN_STATUSES)
                    model.accept(candidates[row], conflicts.get(row, set()))
                actual = {
                    key[1]: [candidate.revision, version]
                    for key, (candidate, version) in model.current.items()
                }
                self.assertEqual(upload["accepted_versions"], actual)
                self.assertEqual(upload["open_candidates"], len(model.open))
                if not upload["accept_rows"]:
                    self.assertEqual(before, model.current, "Without a decision, curated state is unchanged")
        incident, _ = model.current[("DESK_CSV", "RD-101")]
        self.assertEqual("Verified at both inputs.", incident.payload[-1])

    def test_file_boundaries(self):
        header = (",".join(HEADER) + "\r\n").encode()
        for data, reason in [
            (b"\xff", "INVALID_UTF8"),
            (b"", "INVALID_HEADER"),
            (header, "NO_DATA_ROWS"),
            (header + b'"unclosed\r\n', "MALFORMED_CSV"),
        ]:
            with self.subTest(reason=reason):
                self.assertEqual((reason, []), parse_file(data))
        mixed = (FIXTURES / "01-mixed.csv").read_bytes()
        self.assertEqual(parse_file(mixed), parse_file(b"\xef\xbb\xbf" + mixed))

    def test_payload_normalization_not_identity(self):
        _, records = parse_file((FIXTURES / "01-mixed.csv").read_bytes())
        assets = codes("assets.csv", "asset_code")
        venues = codes("venues.csv", "venue_code")
        _, first = validate(records[0], assets, venues)
        _, copy = validate(records[1], assets, venues)
        self.assertEqual(first, copy)
        corrected = records[0].copy()
        corrected[4] = "ASSET-MIC-02"
        _, next_value = validate(corrected, assets, venues)
        self.assertEqual(first.key, next_value.key)
        self.assertNotEqual(first.payload, next_value.payload)


if __name__ == "__main__":
    unittest.main()
