#!/usr/bin/env python3
"""Validate the collected fast83 ledger audit and C83V1 replay receipts locally."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


CASES = 52_371_452
RESIDUES = 1024
SHARDS = 128
CATALOGS = {
    "triples.bin": "cde217d6c24eafca32620330df902bdf3f833fd3ede604b2d7dd14a0aef48e5f",
    "eleven.bin": "3c783e6f6637a8c9b04b4b8cd103d0d319aa8bf99cb0980e8d7e8878c27b99d4",
    "ten81.bin": "ed996d82165acf69382e6db3d22749d5afb8afdfe2187506d9e4fa29b04a0d26",
}
SHA256 = re.compile(r"[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def parse_json(data, source):
    try:
        return json.loads(data, object_pairs_hook=unique_object)
    except ValueError as error:
        raise ValueError(f"{source}: {error}") from error


def fields(value, names, source):
    require(isinstance(value, dict) and value.keys() == set(names.split()),
            f"{source}: expected fields {names}")


def integer(value, expected):
    return type(value) is int and value == expected


def digest(value):
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def in_directory(path, name):
    return path / name if path.is_dir() else path


def fast83(audit_path, manifest_path):
    raw_manifest = manifest_path.read_bytes()
    manifest_hash = hashlib.sha256(raw_manifest).hexdigest()
    manifest = parse_json(raw_manifest.decode("utf-8"), manifest_path)
    fields(manifest, "encoding population parts chunk catalogs exe code settings", manifest_path)
    require(manifest["encoding"] == "sr8-fixedtuple-v1"
            and integer(manifest["population"], CASES)
            and integer(manifest["parts"], RESIDUES)
            and integer(manifest["chunk"], 512)
            and manifest["catalogs"] == CATALOGS,
            f"{manifest_path}: unexpected fleet manifest scope or catalog pins")
    settings = manifest["settings"]
    require(isinstance(settings, list) and len(settings) == 3
            and all(integer(value, expected)
                    for value, expected in zip(settings, (1, 500_000, 1_000_000_000))),
            f"{manifest_path}: unexpected campaign settings")
    code = manifest["code"]
    fields(code, "hybrid.cpp fast.cpp rare.cpp", manifest_path)
    require(digest(manifest["exe"]) and all(digest(value) for value in code.values()),
            f"{manifest_path}: malformed executable or source digests")

    audit = parse_json(audit_path.read_text(encoding="utf-8"), audit_path)
    fields(audit, "manifest cases rare mrv full_residues witness_files first stop assigned scope_complete",
           audit_path)
    require(audit["manifest"] == manifest_hash, f"{audit_path}: manifest SHA-256 mismatch")
    require(integer(audit["first"], 0) and integer(audit["stop"], RESIDUES)
            and audit["scope_complete"] is True, f"{audit_path}: incomplete or incorrect fleet scope")
    ids = audit["full_residues"]
    require(isinstance(ids, list) and len(ids) == RESIDUES
            and all(type(value) is int for value in ids) and set(ids) == set(range(RESIDUES)),
            f"{audit_path}: expected each full residue ID 0 through {RESIDUES - 1} exactly once")
    require(integer(audit["assigned"], CASES) and integer(audit["cases"], CASES),
            f"{audit_path}: incorrect assigned or audited case count")
    rare, mrv = audit["rare"], audit["mrv"]
    require(type(rare) is int and type(mrv) is int and min(rare, mrv) >= 0 and rare + mrv == audit["cases"],
            f"{audit_path}: rare and MRV counts must sum to the audited cases")
    require(audit["witness_files"] == [] and not (audit_path.parent / "WITNESS.json").exists(),
            f"{audit_path}: fleet witness reported or present")
    return {"manifest_sha256": manifest_hash, "assigned": audit["assigned"], "cases": audit["cases"],
            "rare": rare, "mrv": mrv, "complete_residues": len(ids),
            "witness_files": audit["witness_files"], "scope_complete": audit["scope_complete"]}


def jsonl(path, size):
    lines = path.read_text(encoding="utf-8").splitlines()
    require(len(lines) == size, f"{path}: expected exactly {size} JSONL records")
    return [parse_json(line, f"{path}:{number}") for number, line in enumerate(lines, 1)]


def shard_row(row, source):
    fields(row, "shard cases chain", source)
    shard, cases, chain = row["shard"], row["cases"], row["chain"]
    require(type(shard) is int and 0 <= shard < SHARDS, f"{source}: invalid shard ID {shard!r}")
    expected = 1 + (CASES - 1 - shard) // SHARDS
    require(integer(cases, expected), f"{source}: shard {shard} must contain {expected} cases")
    require(digest(chain), f"{source}: malformed chain for shard {shard}")
    return shard, (cases, chain)


def summary(row, status, cases, complete_shards, source):
    fields(row, "status cases total complete_shards parts", source)
    require(row["status"] == status, f"{source}: expected status {status}")
    expected = {"cases": cases, "total": CASES, "complete_shards": complete_shards, "parts": SHARDS}
    for field, value in expected.items():
        require(integer(row[field], value), f"{source}: expected {field}={value}")


def coverage_rows(rows):
    result = {}
    chains = set()
    for shard, record, source in rows:
        chain = record[1]
        require(shard not in result, f"{source}: duplicate shard {shard}")
        require(chain not in chains, f"{source}: duplicate chain across shards")
        result[shard] = record
        chains.add(chain)
    require(result.keys() == set(range(SHARDS)), f"expected each C83V1 shard ID 0 through {SHARDS - 1} exactly once")
    require(sum(cases for cases, _ in result.values()) == CASES, "incorrect C83V1 coverage total")
    return result


def receipt_files(paths):
    if len(paths) == 1 and paths[0].is_dir():
        directory = paths[0]
        actual = {path.name for path in directory.glob("*.jsonl")}
        expected = {f"p{shard}.jsonl" for shard in range(SHARDS)}
        require(actual == expected,
                f"{directory}: receipt filenames differ from campaign output "
                f"(missing: {sorted(expected - actual)}, extra: {sorted(actual - expected)})")
        return [directory / f"p{shard}.jsonl" for shard in range(SHARDS)]
    require(len(paths) == SHARDS, f"supply one receipt directory or {SHARDS} individual receipt files")
    return paths


def replay_rows(paths):
    for path in receipt_files(paths):
        row, final = jsonl(path, 2)
        shard, record = shard_row(row, f"{path}:1")
        match = re.fullmatch(r"p[0-9]+\.jsonl", path.name)
        require(match is None or path.name == f"p{shard}.jsonl",
                f"{path}: filename does not match shard {shard}")
        # replay.py reserves FULL_UNDER_M_REPLAYED for a single audit of all shards.
        summary(final, "PARTIAL_REPLAY", record[0], 1, f"{path}:2")
        yield shard, record, path


def c83v1(receipt_paths, audit_path):
    receipts = coverage_rows(replay_rows(receipt_paths))
    if audit_path.is_dir():
        candidates = list(audit_path.glob("*.jsonl"))
        require(len(candidates) == 1, f"{audit_path}: expected one structure audit JSONL file")
        audit_path = candidates[0]
    *rows, final = jsonl(audit_path, SHARDS + 1)
    summary(final, "STRUCTURE_ONLY", CASES, SHARDS, f"{audit_path}:{SHARDS + 1}")

    def audited_rows():
        for line, row in enumerate(rows, 1):
            source = f"{audit_path}:{line}"
            shard, record = shard_row(row, source)
            yield shard, record, source

    audit = coverage_rows(audited_rows())
    for shard, record in receipts.items():
        require(record == audit[shard], f"{audit_path}: cases or chain disagree with receipt for shard {shard}")
    return {"cases": final["cases"], "complete_shards": final["complete_shards"],
            "forced_replay_receipts": len(receipts), "receipt_status": "PARTIAL_REPLAY",
            "structure_audit_status": final["status"], "matching_shard_chains": len(audit)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fast83-audit", required=True, type=Path, metavar="PATH",
                        help="audit-0-1024.json or its ledger directory")
    parser.add_argument("--fast83-manifest", type=Path, metavar="PATH",
                        help="trusted.json or its ledger directory (defaults to beside the fast83 audit)")
    parser.add_argument("--receipts", required=True, type=Path, nargs="+", metavar="PATH",
                        help="verified directory or 128 separate forced replay JSONL files")
    parser.add_argument("--structure-audit", required=True, type=Path, metavar="PATH",
                        help="read-only replay.py audit JSONL or a directory containing only that JSONL")
    args = parser.parse_args()
    audit_path = in_directory(args.fast83_audit, "audit-0-1024.json")
    manifest_path = (audit_path.with_name("trusted.json") if args.fast83_manifest is None
                     else in_directory(args.fast83_manifest, "trusted.json"))
    try:
        result = {"fast83": fast83(audit_path, manifest_path),
                  "c83v1": c83v1(args.receipts, args.structure_audit)}
    except (OSError, ValueError) as error:
        sys.exit(f"ERROR: {error}")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
