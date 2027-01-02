#!/usr/bin/env python3
"""
Validate all BLT CVE JSON files in public/cves/** against the JSON schema.

Checks:
  - Each file validates against public/schema/blt-cve-schema.json
  - The 'id' field matches the filename
  - The year in the 'id' matches the containing folder
  - 'published' and 'modified' are ISO-8601 date-times and references are http(s) URLs
  - No duplicate IDs across the registry
"""

import json
import os
import re
import sys
from datetime import datetime
from urllib.parse import urlparse

try:
    import jsonschema
except ImportError:
    print("ERROR: jsonschema package is required. Install with: pip install jsonschema")
    sys.exit(1)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_DIR = os.path.join(REPO_ROOT, "public")
SCHEMA_PATH = os.path.join(PUBLIC_DIR, "schema", "blt-cve-schema.json")
CVES_DIR = os.path.join(PUBLIC_DIR, "cves")

ID_PATTERN = re.compile(r"^BLT-(\d{4})-\d{4}$")
DATETIME_PATTERN = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", re.ASCII
)


# jsonschema ignores "format" unless optional packages are installed, so these formats are checked here.
def valid_datetime(value):
    if not isinstance(value, str) or not DATETIME_PATTERN.fullmatch(value):
        return False
    try:
        datetime.strptime(value[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return False
    return True


def valid_url(value):
    if not isinstance(value, str) or re.search(r"[\s<>\"'`\\]", value):
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme in ("http", "https") and bool(parsed.hostname)
    except ValueError:
        return False


def format_errors(entry):
    """Messages for date-time and URL fields that are present but malformed."""
    errors = []
    for field in ("published", "modified"):
        if field in entry and not valid_datetime(entry[field]):
            errors.append(f"'{field}' is not an ISO-8601 date-time")
    references = entry.get("references")
    for index, reference in enumerate(references if isinstance(references, list) else []):
        if not valid_url(reference):
            errors.append(f"'references.{index}' is not an http(s) URL")
    return errors


def load_schema():
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def collect_cve_files(cves_dir=CVES_DIR):
    """Yield (year_folder, filepath) for every .json file under public/cves."""
    if not os.path.isdir(cves_dir):
        return
    for year in sorted(os.listdir(cves_dir)):
        year_dir = os.path.join(cves_dir, year)
        if not os.path.isdir(year_dir):
            continue
        for fname in sorted(os.listdir(year_dir)):
            if fname.endswith(".json"):
                yield year, os.path.join(year_dir, fname)


def validate(cves_dir=CVES_DIR):
    schema = load_schema()
    validator = jsonschema.Draft7Validator(schema)

    errors = []
    seen_ids = {}

    for year_folder, filepath in collect_cve_files(cves_dir=cves_dir):
        try:
            rel = os.path.relpath(filepath, REPO_ROOT)
        except ValueError:
            rel = filepath

        # Load JSON
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                entry = json.load(f)
        except json.JSONDecodeError as exc:
            errors.append(f"{rel}: invalid JSON – {exc}")
            continue

        # Schema validation
        schema_errors = sorted(validator.iter_errors(entry), key=lambda e: e.path)
        for err in schema_errors:
            path = ".".join(str(p) for p in err.absolute_path) or "(root)"
            errors.append(f"{rel}: schema error at '{path}': {err.message}")

        if not isinstance(entry, dict):
            continue
        errors.extend(f"{rel}: {message}" for message in format_errors(entry))

        entry_id = entry.get("id", "")

        # ID must match filename (without .json)
        expected_id = os.path.splitext(os.path.basename(filepath))[0]
        if entry_id != expected_id:
            errors.append(
                f"{rel}: 'id' field '{entry_id}' does not match filename '{expected_id}'"
            )

        # Year in ID must match folder name
        match = ID_PATTERN.match(entry_id)
        if match:
            id_year = match.group(1)
            if id_year != year_folder:
                errors.append(
                    f"{rel}: year in ID '{entry_id}' ({id_year}) does not match "
                    f"folder year '{year_folder}'"
                )
        else:
            errors.append(
                f"{rel}: 'id' field '{entry_id}' does not match BLT-YYYY-NNNN pattern"
            )

        # Duplicate ID check
        if entry_id in seen_ids:
            errors.append(
                f"{rel}: duplicate ID '{entry_id}' (already seen in {seen_ids[entry_id]})"
            )
        else:
            seen_ids[entry_id] = rel

    return errors


def main():
    if not os.path.isdir(CVES_DIR):
        print("No public/cves directory found - nothing to validate.")
        sys.exit(0)

    print("Validating BLT CVE entries...")
    errors = validate()

    if errors:
        print(f"\nFound {len(errors)} validation error(s):\n")
        for err in errors:
            print(f"  ✗ {err}")
        sys.exit(1)
    else:
        print("All entries are valid ✓")
        sys.exit(0)


if __name__ == "__main__":
    main()
