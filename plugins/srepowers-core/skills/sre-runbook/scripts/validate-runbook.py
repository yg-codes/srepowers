#!/usr/bin/env python3
"""Optional structure check for runbooks and execution records.

Read-only: no runbook command runs and no approval is granted. Checks the
document contract (metadata, hierarchy, per-step fields, gates, recovery,
status rows); it cannot judge whether a command is correct or an undo is real.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

ENVIRONMENTS = ("local", "sit", "uat", "prod", "mgmt")
PRODUCTION = ("prod", "mgmt")
RECOVERY = ("read-only", "reversible", "recoverable", "irreversible")
RISK = ("low", "medium", "high")
LIFECYCLE = ("pre-checks", "preparation", "execution", "verification", "post-checks")
DONE = ("passed", "skipped")  # the only statuses a completed record may hold
OUTCOMES = ("in_progress", "succeeded", "recovered", "aborted", "failed")
DENIAL = re.compile(r"\b(?:denied|refused|rejected|revoked|declined|withdrawn|cancelled|canceled)\b|"
                     r"\bnot\s+(?:been\s+)?approved\b|\bnever\s+approved\b|\bawaiting\s+approval\b|"
                     r"\bpending\s+approval\b|\bwithout\s+approval\b", re.IGNORECASE)
META = ("document", "runbook id / version", "owner", "environment / target",
        "risk level / blast radius", "recovery type", "operator", "started", "ended",
        "change ticket", "approved by", "outcome")
STEP_FIELDS = ("command", "expected", "on failure", "result")
META_LABELS = {key: key.title() for key in META}
META_LABELS["runbook id / version"] = "Runbook ID / Version"
ALWAYS_REQUIRED = ("purpose", "prerequisites", "constraints", "procedure", "summary")
MUTATING_SECTIONS = ("recovery", "escalation", "notifications")
SECTIONS = {
    "metadata": ("metadata",),
    "purpose": ("purpose and applicability", "purpose", "overview"),
    "prerequisites": ("prerequisites",),
    "constraints": ("global constraints",),
    "procedure": ("procedure",),
    "recovery": ("recovery procedure", "rollback plan", "rollback", "recovery"),
    "escalation": ("escalation",),
    "notifications": ("notifications",),
    "summary": ("completion summary", "execution summary"),
}
SECTION_NAMES = {name: key for key, names in SECTIONS.items() for name in names}
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
PHASE = re.compile(r"(?:phase|part)\s+(\d+)\s*[:.—\-]\s*(.+)$", re.IGNORECASE)
STEP = re.compile(r"step\s+([a-z]?\d+(?:\.\d+)*)\s*[:.—\-]\s*(.+)$", re.IGNORECASE)
FIELD = re.compile(r"^\s*\*\*([^*]+?)\s*:?\*\*:?\s*(.*)$")
STOP = re.compile(r"^\s*STOP:\s*(\S*)\s*(.*)$")
LABEL = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
STATUS_ROW = re.compile(
    r"^- Step ([a-z]?\d+(?:\.\d+)*): (pending|passed|failed|blocked|skipped|unknown)"
    r"(?: \((evidence|reason): (.+)\))?$", re.IGNORECASE
)
PENDING = re.compile(r"^(?:⏳\s*)?pending\b", re.IGNORECASE)
PLACEHOLDER = re.compile(r"[<\[{][^>\]}]*[>\]}]")


def normalize(label):
    return re.sub(r"\s+", " ", label).strip().rstrip(":").lower()


class Step:
    def __init__(self, step_id, title, level, phase, phase_level, section, lineno):
        self.id, self.title, self.level = step_id, title, level
        self.phase, self.phase_level, self.section = phase, phase_level, section
        self.lineno = lineno
        self.fields, self.code, self.stops = {}, {}, []

    @property
    def recovery(self):
        """A step under the Recovery Procedure section. Structural, not a
        title heuristic: a forward pre-check whose title mentions recovery is
        not a recovery step, and a numbered step inside Recovery Procedure
        is one even with a plain title."""
        return self.section == "recovery"


def parse(text):
    """Return (metadata, sections, phases, steps). Raises ValueError."""
    meta, sections, phases, steps = {}, {}, [], []
    title = section = phase = step = field = None
    phase_level = 0
    pending_stops = []
    fence = None
    comment = False
    for lineno, line in enumerate(text.split("\n"), 1):
        if comment:
            if "-->" in line:
                comment = False
            continue
        if "<!--" in line:
            if "-->" not in line.split("<!--", 1)[1]:
                comment = True
            continue
        if fence:
            if line.strip().startswith(fence):
                fence = None
            elif step is not None and field in STEP_FIELDS:
                step.code.setdefault(field, []).append(line)
            elif section is not None:
                sections[section]["code"] += 1
            continue
        if match := FENCE.match(line):
            fence = match[1][0] * len(match[1])
            if step is None and section is not None:
                sections[section]["code"] += 1
            continue
        if heading := HEADING.match(line):
            level, text_ = len(heading[1]), heading[2]
            step = field = None
            if comment:
                raise ValueError(f"line {lineno}: HTML comment is not closed before this heading")
            if title is None:
                if level != 1:
                    raise ValueError(f"line {lineno}: the document needs a title (level-1 heading)")
                title, section = text_, "metadata"
                continue
            if match := PHASE.fullmatch(text_):
                if phase is not None and level != phase_level:
                    raise ValueError(f"line {lineno}: Phase headings must share one level")
                phases.append((int(match[1]), normalize(match[2])))
                phase, phase_level = normalize(match[2]), level
                continue
            if match := STEP.fullmatch(text_):
                if phase is not None and level <= phase_level:
                    raise ValueError(f"line {lineno}: Step {match[1]} must be deeper than its Phase heading")
                step = Step(match[1], match[2], level, phase, phase_level, section, lineno)
                step.stops, pending_stops = pending_stops, []
                steps.append(step)
                continue
            if pending_stops:
                raise ValueError(f"line {pending_stops[0][1]}: STOP marker is not followed by a step")
            if phase is not None and level <= phase_level:
                phase = None
            section = SECTION_NAMES.get(normalize(re.sub(r"^\d+\s*[:.—\-]\s*", "", text_)))
            if section is not None and section != "metadata":
                sections.setdefault(section, {"code": 0, "lines": []})
            continue
        if re.fullmatch(r"\s*(?:-{3,}|\*{3,}|_{3,})\s*", line):  # thematic break ends the section
            if pending_stops:
                raise ValueError(f"line {pending_stops[0][1]}: STOP marker is not followed by a step")
            step = field = phase = section = None
            continue
        if match := STOP.match(line):
            if section in ("procedure", "recovery"):
                pending_stops.append((match[1], lineno))
            continue
        if step is not None:
            if match := FIELD.match(line):
                field = normalize(match[1])
                if field in STEP_FIELDS:
                    step.fields[field] = match[2].strip()
            elif not line.strip():
                field = None
            elif field in STEP_FIELDS:
                step.fields[field] += " " + line.strip()
            continue
        if section == "metadata":
            if match := FIELD.match(line):
                key = normalize(match[1])
                if key in META:
                    if key in meta:
                        raise ValueError(f"duplicate metadata field **{match[1]}:**")
                    meta[key] = match[2].strip()
            continue
        if section is not None:
            sections[section]["lines"].append(line)
    if fence:
        raise ValueError("unterminated code fence")
    if comment:
        raise ValueError("unterminated HTML comment")
    if pending_stops:
        raise ValueError(f"line {pending_stops[0][1]}: STOP marker is not followed by a step")
    if title is None:
        raise ValueError("the document needs a title (level-1 heading)")
    return meta, sections, phases, steps


def require(condition, message):
    if not condition:
        raise ValueError(message)


def split(value, what):
    left, sep, right = value.partition("/")
    require(sep and left.strip() and right.strip(), f"{what} must read '<x> / <y>'")
    return left.strip(), right.strip()


def check_phases(phases):
    named = [name for _, name in phases if name in LIFECYCLE]
    repeated = {name for name in named if named.count(name) > 1}
    require(not repeated, "the document repeats the phase name %r" % next(iter(repeated), None))
    order = [LIFECYCLE.index(name) for name in named]
    require(order == sorted(order), "default phases must follow the lifecycle order "
            "pre-checks, preparation, execution, verification, post-checks")


def check_steps(steps, legacy):
    seen = set()
    for step in steps:
        require(step.id not in seen, f"duplicate Step {step.id}")
        seen.add(step.id)
        require(step.code.get("command"), f"Step {step.id} requires a Command with a fenced code block")
        require(step.fields.get("expected"), f"Step {step.id} requires an Expected")
        require(step.fields.get("result"), f"Step {step.id} requires a Result")
        if not legacy:
            require(step.phase not in ("execution", "verification") or step.fields.get("on failure"),
                    f"Step {step.id} requires an On Failure branch")


def check_gates(meta, steps, recovery):
    environment, _ = split(meta["environment / target"], "Environment / Target")
    envs = [env.strip().lower() for env in environment.split(",")]
    bad = [env for env in envs if env not in ENVIRONMENTS]
    require(not bad, f"Environment labels must come from {', '.join(ENVIRONMENTS)}; got {', '.join(bad)}")
    labels = []
    for step in steps:
        for label, lineno in step.stops:
            require(LABEL.fullmatch(label), f"line {lineno}: invalid STOP label {label!r}")
            labels.append(label)
    duplicated = {label for label in labels if labels.count(label) > 1}
    require(not duplicated, "duplicate STOP label %r" % next(iter(duplicated), None))
    production = bool(set(envs) & set(PRODUCTION))
    if production:
        require(steps[0].stops, f"production access needs STOP before Step {steps[0].id} (the first step)")
    execution = [step for step in steps if step.phase == "execution"]
    if recovery != "read-only" and (production or recovery in RECOVERY[2:]):
        require(execution, "a gated action needs an Execution phase holding the step to approve")
        require(execution[0].stops, f"missing STOP before Step {execution[0].id}: the first Execution step "
                "needs an approval gate")
    return envs, production


def check_sections(sections, steps, recovery):
    required = ALWAYS_REQUIRED + (MUTATING_SECTIONS if recovery != "read-only" else ())
    for key in required:
        require(key in sections, f"missing section: {SECTIONS[key][0].title()}")
    body = " ".join(line.strip() for line in sections.get("recovery", {"lines": []})["lines"] if line.strip())
    plain = re.sub(r"[*_`\s]+", " ", body).strip().casefold()
    if recovery == "read-only":
        require("recovery" not in sections or plain.startswith("n/a (read-only)"),
                "read-only requires Recovery Procedure to start with 'N/A (read-only)'")
    else:
        require(recovery == "irreversible" or sections["recovery"]["code"]
                or any(step.section == "recovery" for step in steps),
                "Recovery Procedure needs a step or a command")


def approved_for(label, approved):
    """True when Approved By carries an affirmative, non-denied approval of label.

    Approval is an explicit verb attached to the label, not a bare mention:
    'approved <label> …' or '<label> … approved'. Denials and pending states
    ('denied', 'not approved', 'awaiting approval') do not count, clause by
    clause. Advisory only — current authorization is still confirmed at
    execution time.
    """
    label_q = re.escape(label)
    affirmative = r"(?:approved|ok'?d|okayed|signed\s*off|authorised|authorized|cleared)"
    for match in re.finditer(rf"(?<![A-Za-z0-9_-]){label_q}(?![A-Za-z0-9_-])", approved):
        clause_start = max(approved.rfind(";", 0, match.start()), approved.rfind(".", 0, match.start())) + 1
        clause_end = next((at for at in (approved.find(";", match.end()),
                                          approved.find(".", match.end())) if at != -1),
                           len(approved))
        clause = approved[clause_start:clause_end]
        if not (re.search(rf"{affirmative}\s+[^;]*{label_q}", clause, re.IGNORECASE)
                or re.search(rf"{label_q}[^;]*?\b(?:was\s+)?{affirmative}\b", clause, re.IGNORECASE)):
            continue
        if DENIAL.search(clause):
            continue
        return True
    return False


def check_summary(sections, steps, kind, meta):
    outcome = meta.get("outcome", "").lower()
    if outcome and kind != "execution record":
        require(False, "**Outcome:** belongs to an execution record, not to a runbook")
    if outcome and outcome not in OUTCOMES:
        require(False, f"invalid Outcome {meta['outcome']!r}: use {', '.join(OUTCOMES)}")
    rows = {}
    for line in sections.get("summary", {"lines": []})["lines"]:
        if match := STATUS_ROW.match(line):
            step_id, status, detail = match[1], match[2].lower(), match[3].lower() if match[3] else None
            require(step_id not in rows, f"duplicate Completion Summary row for Step {step_id}")
            rows[step_id] = (status, detail, match[4] or "")
        elif line.lstrip().startswith("- Step"):
            raise ValueError(f"invalid Completion Summary row: {line.strip()!r}")
    known = {step.id for step in steps}
    unknown = sorted(rows.keys() - known)
    require(not unknown, "Completion Summary row for unknown step %s" % (unknown[0] if unknown else ""))
    missing = sorted(known - rows.keys())
    require(not missing, f"missing Completion Summary rows: {', '.join(missing)}")
    approved = meta.get("approved by", "")
    for step in steps:
        status, detail, reason = rows[step.id]
        pending_result = bool(PENDING.match(step.fields["result"]))
        if kind == "runbook":
            require(status == "pending" and detail is None,
                    f"runbook must stay pending: Step {step.id} reads '{status}'")
            continue
        if status in ("passed", "failed", "unknown"):
            if status == "unknown":
                require(detail == "reason", f"Step {step.id} is unknown and needs a reason")
            else:
                require(detail == "evidence", f"Step {step.id} is {status} and needs evidence")
            require(not pending_result, f"Step {step.id} is {status} but its Result is still Pending")
            for label, _ in step.stops:
                require(approved_for(label, approved),
                        f"Step {step.id} was {'attempted' if status == 'unknown' else 'executed'} "
                        f"without recorded approval for {label}")
        elif status == "pending":
            require(detail is None, f"Step {step.id} is pending and carries '{detail}'; use a plain pending row")
            require(pending_result, f"Step {step.id} is pending but carries a Result: {step.fields['result']!r}")
        else:
            require(detail == "reason", f"Step {step.id} is {status} and needs a reason")
            require(not pending_result, f"Step {step.id} is {status} but its Result is still Pending")
    if kind == "execution record":
        statuses = [rows[step.id][0] for step in steps]
        failures = [step.id for step in steps if rows[step.id][0] == "failed"]
        unknown = [step.id for step in steps if rows[step.id][0] == "unknown"]
        recovery = [step for step in steps if step.recovery]
        recovery_run = [step for step in recovery if rows[step.id][0] == "passed"]
        # Per-outcome invariants; terminal outcomes must not erase evidence.
        if outcome == "succeeded":
            require(not failures, "Outcome succeeded contradicts a failed step; use recovered or failed")
            require(any(status == "passed" and not step.recovery for status, step in zip(statuses, steps)),
                    "Outcome succeeded requires at least one forward step passed; "
                    "a record where nothing ran cannot succeed")
            require(not recovery_run, "Outcome succeeded contradicts an executed recovery step; use recovered")
        elif outcome == "recovered":
            require(failures, "Outcome recovered requires at least one failed step")
            require(recovery and all(rows[step.id][0] == "passed" for step in recovery),
                    "Outcome recovered requires its recovery step(s) passed")
        elif outcome == "aborted":
            require(not unknown, "Outcome aborted must resolve every unknown step first")
        elif outcome == "failed":
            require(failures or unknown, "Outcome failed requires a failed or unknown step")
        if outcome in OUTCOMES[1:]:
            # recovered and failed preserve failed evidence; the rest do not carry it.
            closing = DONE + ("failed",) if outcome in ("recovered", "failed") else DONE
            require(all(status in closing for status in statuses),
                    f"Outcome {outcome} closes the record: every step must be "
                    f"{', '.join(closing)}")
            require(meta.get("ended"), f"Outcome {outcome} requires **Ended:**")
        if outcome == "in_progress":
            require(not meta.get("ended"), "Outcome in_progress must not carry **Ended:**")
        if outcome == "" and any(status not in DONE for status in statuses):
            outcome = "in_progress"  # an open record without an Outcome line
        elif outcome == "":
            require(meta.get("ended"),
                    "a completed execution record requires **Ended:** and an **Outcome:** "
                    "(in_progress, succeeded, recovered, aborted, failed)")
    return rows, outcome


def validate(text, strict=False):
    meta, sections, phases, steps = parse(text)
    kind = meta.get("document", "").lower()
    require(steps, "the document has no steps")
    if not kind:
        require(not strict, "legacy document: the contract is not declared "
                "(missing **Document:** runbook or execution record)")
        check_steps(steps, legacy=True)
        return {"kind": "legacy", "steps": steps, "rows": None, "meta": meta}
    require(kind in ("runbook", "execution record"),
            f"invalid Document {kind!r}: use 'runbook' or 'execution record'")
    for key in META[1:6]:
        require(meta.get(key), f"missing metadata field **{META_LABELS[key]}:**")
    _, version = split(meta["runbook id / version"], "Runbook ID / Version")
    require(re.fullmatch(r"\d+(?:\.\d+)*", version), "Runbook ID / Version must read '<id> / <version>'")
    risk, _ = split(meta["risk level / blast radius"], "Risk Level / Blast Radius")
    require(risk.lower() in RISK, f"Risk Level must be one of {', '.join(RISK)}")
    recovery = meta["recovery type"].lower()
    require(recovery in RECOVERY, f"invalid Recovery Type {meta['recovery type']!r}: use {', '.join(RECOVERY)}")
    check_phases(phases)
    check_steps(steps, legacy=False)
    envs, production = check_gates(meta, steps, recovery)
    if kind == "execution record":
        _, target = split(meta["environment / target"], "Environment / Target")
        require(len(envs) == 1, "an execution record resolves exactly one environment")
        require(not PLACEHOLDER.search(target), f"execution record has an unresolved placeholder target: {target}")
        for key in ("operator", "started"):
            require(meta.get(key), f"execution record requires **{META_LABELS[key]}:**")
    else:
        for step in steps:
            require(PENDING.match(step.fields["result"]),
                    f"runbook carries an execution result in Step {step.id}; "
                    "keep actual results in an execution record")
    require(recovery != "read-only" or not any(step.phase == "execution" for step in steps),
            "a read-only runbook cannot have an Execution phase")
    check_sections(sections, steps, recovery)
    rows, outcome = check_summary(sections, steps, kind, meta)
    return {"kind": kind, "steps": steps, "rows": rows, "meta": meta, "recovery": recovery,
            "outcome": outcome}


def show_next(state):
    steps, rows, meta = state["steps"], state["rows"], state["meta"]
    stops = []
    if state["kind"] == "legacy":
        print("STOP: legacy document — confirm target, recovery and approval manually before each mutating step.")
        return 3
    if state["kind"] == "runbook":
        print("No candidate: this is the reusable runbook, not an execution record.")
        stops.append("reusable runbook — create an execution record with the resolved target, "
                     "operator and start time before executing")
    else:
        outcome = state["outcome"]
        for step in steps:
            status, _, reason = rows[step.id]
            if outcome in OUTCOMES[1:]:
                break  # a closed record reports its outcome; the rows already carry the evidence
            if status == "unknown":
                stops.append(f"reconcile Step {step.id} — actual state is unknown; "
                             "inspect live state and evidence before any retry")
            elif status == "failed":
                stops.append(f"Step {step.id} failed — resolve it or run the approved Recovery "
                             "Procedure before continuing")
            elif status == "blocked":
                stops.append(f"Step {step.id} blocked ({reason})")
        pending = [step for step in steps if rows[step.id][0] == "pending"]
        if outcome in OUTCOMES[1:]:
            # The record is closed; recovery is never selected, only reported.
            print(f"Record is closed (Outcome {outcome}); no next candidate.")
            if pending:
                stops.append(f"Outcome {outcome} closes the record, but still pending: "
                             + ", ".join(f"Step {step.id}" for step in pending)
                             + " — a conditional recovery step left pending on a closed record "
                               "is closed as skipped, not executed")
            elif not stops and outcome == "recovered":
                print("Recovery verified: closeout. The failed verification stays in the "
                      "record as evidence.")
                return 0
            elif not stops:
                return 0
        elif pending:
            forward = [step for step in pending if not step.recovery]
            if forward:
                candidate = forward[0]
                print(f"Next candidate: Step {candidate.id} ({candidate.phase or candidate.section}). "
                      "Verify the resolved target against current state before acting.")
            else:
                # Only conditional recovery steps remain: a decision, not a suggestion.
                for step in pending:
                    if any(rows[other.id][0] in ("failed", "unknown") for other in steps
                           if steps.index(other) < steps.index(step)):
                        stops.append(f"Step {step.id} (recovery) runs only on the approved recovery "
                                     "decision after a failed step; do not run it on a healthy run")
                if not any("recovery" in stop for stop in stops):
                    stops.append("only conditional recovery step(s) remain pending "
                                 "(" + ", ".join(f"Step {step.id}" for step in pending) + ") — "
                                 "close them as skipped once forward execution is verified; "
                                 "do not run them on a healthy run")
        elif not stops and outcome in ("", "in_progress"):
            print("No pending step: verify the final checks and close out with **Outcome:** "
                  "succeeded or recovered.")
            return 0
    approved = meta.get("approved by", "")
    for step in steps:
        if state["kind"] == "runbook" or (rows[step.id][0] == "pending"
                                          and state["outcome"] in ("", "in_progress")):
            for label, _ in step.stops:
                if not approved_for(label, approved):
                    stops.append(f"current operator approval: {label}")
    for stop in stops:
        print(f"STOP: {stop}")
    return 3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runbook", type=Path)
    parser.add_argument("--next", action="store_true",
                        help="list the next candidate step and the checks still owed; grants no permission")
    parser.add_argument("--strict", action="store_true",
                        help="reject documents that do not declare **Document:** (new runbooks and records)")
    args = parser.parse_args()
    try:
        state = validate(args.runbook.read_text(encoding="utf-8"), strict=args.strict)
    except (OSError, ValueError) as error:
        print(f"validate-runbook: {error}", file=sys.stderr)
        return 1
    if state["kind"] == "legacy":
        print(f"Structure valid (legacy document, {len(state['steps'])} step(s)); contract metadata not declared.")
    else:
        suffix = f", outcome {state['outcome']}" if state["outcome"] else ""
        print(f"Structure valid: {len(state['steps'])} step(s), {state['kind']}, "
              f"recovery {state['recovery']}{suffix}.")
    return show_next(state) if args.next else 0


if __name__ == "__main__":
    sys.exit(main())
