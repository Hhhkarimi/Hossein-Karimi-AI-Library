#!/usr/bin/env python3
"""Check a declared SPRE record locally; output rule IDs, never manuscript text."""
import argparse
import json
import re
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
MAX_ITEMS = 2000
ID = re.compile(r"[A-Z]{1,4}-?[0-9]{1,6}\Z")
DECISIONS = {"Accept", "Minor Revision", "Major Revision", "Reject", "Withheld"}


def identifier(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def check_record(record):
    issues = []

    def issue(code, location, item_id=None):
        value = {"code": code, "location": location}
        if identifier(item_id):
            value["id"] = item_id
        issues.append(value)

    def member(value, allowed):
        return isinstance(value, str) and value in allowed

    def items(name):
        value = record.get(name, [])
        if not isinstance(value, list) or len(value) > MAX_ITEMS:
            issue("invalid_collection", name)
            return []
        return value

    if not isinstance(record, dict):
        return {"status": "NEEDS_RECONCILIATION", "issues": [{"code": "object_required", "location": "$"}]}
    if record.get("schema_version") != "spre-review-record/1":
        issue("schema_version", "schema_version")
    if not member(record.get("scope"), {"full", "focused", "preliminary", "revision"}):
        issue("scope", "scope")
    decision = record.get("recommendation")
    if not member(decision, DECISIONS):
        issue("recommendation", "recommendation")

    findings = items("findings")
    by_id = {}
    for index, finding in enumerate(findings):
        loc = f"findings[{index}]"
        if not isinstance(finding, dict):
            issue("finding_object", loc)
            continue
        fid = finding.get("id")
        if not identifier(fid):
            issue("finding_id", loc + ".id")
        elif fid in by_id:
            issue("duplicate_finding", loc + ".id", fid)
        else:
            by_id[fid] = finding
        if not member(finding.get("severity"), {"Major", "Minor"}):
            issue("severity", loc + ".severity", fid)
        if not member(finding.get("evidence_status"), {"A", "B", "C", "D"}):
            issue("evidence_status", loc + ".evidence_status", fid)
        if not member(finding.get("state"), {"open", "resolved", "withdrawn", "merged", "not_assessable"}):
            issue("finding_state", loc + ".state", fid)
        for field in ["anchor", "observation", "evidence", "rationale", "consequence", "action"]:
            if not nonempty(finding.get(field)):
                issue("missing_finding_field", loc + "." + field, fid)
        if finding.get("evidence_status") == "D" and finding.get("state") == "open":
            issue("unavailable_is_not_defect", loc, fid)
        adjudication = finding.get("adjudication")
        if finding.get("severity") == "Major":
            if not isinstance(adjudication, dict) or not member(adjudication.get("outcome"), {"retained", "narrowed", "withdrawn", "unresolved"}) or not nonempty(adjudication.get("reason")):
                issue("major_adjudication", loc + ".adjudication", fid)
            elif adjudication["outcome"] == "withdrawn" and finding.get("state") != "withdrawn":
                issue("withdrawn_state", loc, fid)
        if finding.get("state") == "withdrawn" and (not isinstance(adjudication, dict) or not nonempty(adjudication.get("reason"))):
            issue("withdrawal_reason", loc, fid)

    for fid, finding in by_id.items():
        if finding.get("state") == "merged":
            target = finding.get("merged_into")
            if not identifier(target) or target == fid or target not in by_id or by_id[target].get("state") == "merged":
                issue("merge_target", "findings.merged_into", fid)

    active_major = [fid for fid, f in by_id.items() if member(f.get("state"), {"open", "not_assessable"}) and f.get("severity") == "Major"]
    if member(decision, {"Accept", "Minor Revision"}) and active_major:
        issue("decision_major_conflict", "recommendation")
    basis = items("recommendation_basis")
    if member(decision, {"Major Revision", "Reject"}) and not basis:
        issue("decision_basis_missing", "recommendation_basis")
    for i, fid in enumerate(basis):
        if not identifier(fid) or fid not in by_id or member(by_id[fid].get("state"), {"withdrawn", "merged", "resolved"}):
            issue("decision_basis_inactive", f"recommendation_basis[{i}]", fid)
    if decision == "Withheld" and not nonempty(record.get("withheld_reason")):
        issue("withheld_reason", "withheld_reason")

    seen_claims = set()
    for i, claim in enumerate(items("claims")):
        loc = f"claims[{i}]"
        if not isinstance(claim, dict):
            issue("claim_object", loc)
            continue
        cid = claim.get("id")
        if not identifier(cid) or cid in seen_claims:
            issue("claim_id", loc + ".id", cid)
        else:
            seen_claims.add(cid)
        if not nonempty(claim.get("anchor")) or not member(claim.get("support"), {"supported", "partial", "unsupported", "not_assessable"}):
            issue("claim_fields", loc, cid)
        anchors = claim.get("evidence_anchors", [])
        if not isinstance(anchors, list) or len(anchors) > MAX_ITEMS or any(not nonempty(x) for x in anchors):
            issue("claim_anchors", loc + ".evidence_anchors", cid)
        elif member(claim.get("support"), {"supported", "partial"}) and not anchors:
            issue("support_without_anchor", loc, cid)
        links = claim.get("finding_ids", [])
        if not isinstance(links, list) or len(links) > MAX_ITEMS or any(not identifier(x) or x not in by_id for x in links):
            issue("claim_finding_link", loc + ".finding_ids", cid)

    graph = {}
    for i, action in enumerate(items("roadmap")):
        loc = f"roadmap[{i}]"
        if not isinstance(action, dict):
            issue("roadmap_object", loc)
            continue
        fid = action.get("finding_id")
        if not identifier(fid) or fid not in by_id:
            issue("roadmap_finding", loc, fid)
            continue
        if not isinstance(action.get("required"), bool) or not nonempty(action.get("completion_evidence")):
            issue("roadmap_fields", loc, fid)
        if action.get("required") is True and member(by_id[fid].get("state"), {"resolved", "withdrawn", "merged"}):
            issue("closed_required_action", loc, fid)
        deps = action.get("depends_on", [])
        if not isinstance(deps, list) or len(deps) > MAX_ITEMS or any(not identifier(x) or x == fid or x not in by_id for x in deps):
            issue("roadmap_dependency", loc, fid)
        else:
            graph.setdefault(fid, set()).update(deps)
    # Iterative elimination avoids recursion on an untrusted, potentially long graph.
    pending = {key: set(value) & set(graph) for key, value in graph.items()}
    while pending:
        roots = {key for key, deps in pending.items() if not deps}
        if not roots:
            issue("roadmap_cycle", "roadmap")
            break
        pending = {key: deps - roots for key, deps in pending.items() if key not in roots}

    for i, revision in enumerate(items("revisions")):
        loc = f"revisions[{i}]"
        if not isinstance(revision, dict):
            issue("revision_object", loc)
            continue
        fid = revision.get("finding_id")
        disposition = revision.get("disposition")
        states = {"resolved": "resolved", "partial": "open", "unresolved": "open", "not_assessable": "not_assessable", "withdrawn": "withdrawn"}
        if not identifier(fid) or fid not in by_id or not member(disposition, set(states)):
            issue("revision_fields", loc, fid)
            continue
        if not nonempty(revision.get("basis")):
            issue("revision_basis", loc, fid)
        if disposition in {"resolved", "partial"} and not nonempty(revision.get("revised_anchor")):
            issue("revision_evidence_missing", loc, fid)
        if by_id[fid].get("state") != states[disposition]:
            issue("revision_state_conflict", loc, fid)
    return {
        "status": "RECORD_CONSISTENT" if not issues else "NEEDS_RECONCILIATION",
        "findings_checked": len(findings), "issues": issues,
        "scope": "Declared structure and consistency only; no evidence, permission or scientific-merit verification.",
    }


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("nonfinite number")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.record.open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("oversized input")
        record = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=strict_object, parse_constant=reject_constant)
    except (OSError, UnicodeError, ValueError, RecursionError):
        print(json.dumps({"status": "INVALID_INPUT", "issues": [{"code": "input_unreadable_or_invalid", "location": "$input"}]}))
        return 2
    result = check_record(record)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result["status"] == "RECORD_CONSISTENT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
