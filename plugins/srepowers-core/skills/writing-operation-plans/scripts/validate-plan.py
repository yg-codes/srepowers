#!/usr/bin/env python3
"""Optional structure check. No plan commands run and no approvals are granted."""

import argparse
from pathlib import Path
import re
import subprocess
import sys

try:
    import yaml
except ImportError:
    sys.exit("validate-plan: PyYAML is unavailable; use the manual execution-contract checks")


TASK_BRIEF = Path(__file__).resolve().parents[2] / "subagent-driven-operation/scripts/task-brief"
ENVIRONMENTS = ("local", "sit", "uat", "prod", "mgmt")
PRODUCTION = ("prod", "mgmt")
RECOVERY = ("read-only", "reversible", "recoverable", "irreversible")
CONTROLS = ("Environment", "Target", "Depends On", "Approval Gate", "Recovery Type", "Rollback")
RUNBOOK = ("Runbook", "Runbook Revision", "Runbook Scope")
SHA = re.compile(r"[0-9a-f]{7,40}")
FIELD = re.compile(r"\*\*([^:*]+):\*\*[ \t]*(.*)")
STOP = re.compile(r"STOP:[ \t]+([A-Za-z][A-Za-z0-9_-]*)(?:[ \t]|:|$)")
STATUS_ROW = re.compile(
    r" {0,3}- Task ([^:\s]+): \[([ xX])\] (pending|completed)(?:\s+\((.*)\))?"
)
EVIDENCE = re.compile(r"(?:evidence:\s*\S.*|commit [a-f0-9]{7,64})")


def frontmatter(lines):
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("expected YAML frontmatter delimited by ---")
    raw = "\n".join(lines[1:lines.index("---", 1)])
    root = yaml.compose(raw, Loader=yaml.SafeLoader)
    if not isinstance(root, yaml.MappingNode):
        raise ValueError("frontmatter must be a mapping")
    keys = set()
    for key, _ in root.value:
        if key.tag != "tag:yaml.org,2002:str":
            raise ValueError("frontmatter keys must be strings (no merge keys)")
        if key.value in keys:
            raise ValueError(f"duplicate frontmatter key: {key.value}")
        keys.add(key.value)
    return yaml.safe_load(raw)


def task_index(path):
    result = subprocess.run(
        ["bash", str(TASK_BRIEF), "--index", str(path)],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or f"task-brief exited {result.returncode}")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    for row in result.stdout.splitlines():
        name, first, last, parent, canonical = row.split("\t")
        yield name, int(first), int(last), parent, canonical == "1"


def task_controls(lines, first, markers, name, version):
    fields, stops = {}, set()
    header_end = first
    for index, line in enumerate(lines, first):
        if line.strip() and (index not in markers or not FIELD.fullmatch(line.lstrip(" "))):
            break
        header_end = index + 1

    for index in sorted(markers):
        line = lines[index - first].lstrip(" ")
        if match := STOP.match(line):
            stops.add(match[1])
        if (match := FIELD.fullmatch(line)) and match[1] in CONTROLS + RUNBOOK:
            field, value = match.groups()
            if index >= header_end:
                if version == 2:
                    raise ValueError(f"Task {name} has {field} outside its header")
                continue
            if field in fields or not value.strip():
                raise ValueError(f"Task {name} has a duplicate or empty {field}")
            fields[field] = value.strip()
    return fields, stops


def execution_status(lines, tasks, state, version):
    if lines is None and version == 1 and state == "pending":
        return dict.fromkeys(tasks, False)
    progress = {}
    for line in lines or ():
        stripped = line.strip()
        if stripped in ("", "---") or (stripped.startswith("<!--") and stripped.endswith("-->")):
            continue
        row = STATUS_ROW.fullmatch(line.rstrip())
        if not row or (row[2] != " ") != (row[3] == "completed"):
            raise ValueError(
                "Execution Status requires '- Task ID: [ ] pending' or '[x] completed' rows"
            )
        name = row[1]
        if name not in tasks:
            raise ValueError(f"status for unknown Task {name}")
        if name in progress:
            raise ValueError(f"duplicate status for Task {name}")
        progress[name] = row[2] != " "
        if version == 2 and progress[name] and not EVIDENCE.fullmatch(row[4] or ""):
            raise ValueError(f"completed Task {name} needs an evidence reference")
    if missing := tasks.keys() - progress.keys():
        raise ValueError(f"missing Execution Status rows: {', '.join(sorted(missing))}")
    if state == "pending" and any(progress.values()):
        raise ValueError("pending plan has completed tasks")
    if state == "completed" and not all(progress.values()):
        raise ValueError("completed plan has pending tasks")
    return progress


def validate(path):
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    metadata = frontmatter(lines)
    version = metadata.get("schema_version", 1)
    if type(version) is not int or version not in (1, 2):
        raise ValueError("unsupported schema_version")
    if ("environment" in metadata) == ("environments" in metadata):
        raise ValueError("declare exactly one of environment or environments")
    scope = [metadata["environment"]] if "environment" in metadata else metadata["environments"]
    if not isinstance(scope, list) or not scope or any(env not in ENVIRONMENTS for env in scope):
        raise ValueError("invalid environment scope")
    if len(set(scope)) != len(scope) or (version == 1 and "environments" in metadata):
        raise ValueError("environments requires schema_version: 2 and distinct values")
    state = metadata.get("status")
    if state not in ("pending", "in_progress", "completed", "rolled_back"):
        raise ValueError("invalid plan status")
    if metadata.get("risk_level") not in ("low", "medium", "high"):
        raise ValueError("invalid risk_level")

    ranges, markers, nested = {}, {}, {}
    status_lines = None
    for name, first, last, parent, canonical in task_index(path):
        if name == "@status":
            status_lines = lines[first:last]
        elif name == "@control":
            markers.setdefault(parent, set()).add(first - 1)
        elif version == 2 and (parent or not canonical):
            raise ValueError(f"Task {name} must use ### Task under ## Tasks")
        elif parent:
            nested[name] = parent
        else:
            ranges[name] = (first, last)
    tasks = {
        name: task_controls(lines[first:last], first, markers.get(name, set()), name, version)
        for name, (first, last) in ranges.items()
    }
    if path.read_text(encoding="utf-8") != text:
        raise ValueError("plan changed during validation; re-read before using it")
    count = metadata.get("tasks_count")
    if not tasks or type(count) is not int or count != len(tasks):
        raise ValueError(f"tasks_count must equal {len(tasks)} runnable tasks")
    progress = execution_status(status_lines, tasks, state, version)

    earlier = set()
    for name, (fields, stops) in tasks.items():
        if version == 2:
            for field in ("Environment", "Target", "Recovery Type", "Rollback"):
                if field not in fields:
                    raise ValueError(f"Task {name} requires a {field}")
        env = fields.get("Environment", scope[0])
        if env not in scope:
            raise ValueError(f"Task {name} environment is outside declared scope: {env}")
        recovery = fields.get("Recovery Type")
        if recovery is not None and recovery not in RECOVERY:
            raise ValueError(f"Task {name} has an invalid Recovery Type: {recovery}")
        gate = fields.get("Approval Gate")
        if gate and not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", gate):
            raise ValueError(f"Task {name} Approval Gate must be a single label")
        if version == 2:
            if not gate and (env in PRODUCTION or recovery in RECOVERY[2:]):
                raise ValueError(f"Task {name} requires an Approval Gate")
            if gate and gate not in stops:
                raise ValueError(f"Task {name} is missing STOP: {gate}")
            rollback_na = fields["Rollback"] == "N/A (read-only)"
            if recovery == "read-only" and not rollback_na:
                raise ValueError(f"Task {name}: read-only requires Rollback: N/A (read-only)")
            if recovery != "read-only" and rollback_na:
                raise ValueError(f"Task {name} cannot declare read-only rollback")

        dependencies = []
        if "Depends On" in fields:
            dependencies = [item.strip() for item in fields["Depends On"].split(",")]
        if len(dependencies) != len(set(dependencies)):
            raise ValueError(f"Task {name} repeats a prerequisite")
        for dependency in dependencies:
            if dependency not in tasks:
                raise ValueError(f"Task {name} references unknown Task {dependency}")
            if dependency not in earlier:
                raise ValueError(
                    f"Task {name} depends on a task that does not precede it: {dependency}"
                )
            if state != "rolled_back" and progress[name] and not progress[dependency]:
                raise ValueError(
                    f"completed Task {name} has pending prerequisite Task {dependency}"
                )
        if gate:
            stops.add(gate)
        if any(field in fields for field in RUNBOOK):
            missing = [field for field in RUNBOOK if field not in fields]
            if missing:
                raise ValueError(f"Task {name} runbook reference needs {', '.join(missing)}")
            if not SHA.fullmatch(fields["Runbook Revision"]):
                raise ValueError(f"Task {name} Runbook Revision must be a commit SHA")
        if not stops and (env in PRODUCTION or recovery in RECOVERY[2:]):
            stops.add("target and action")
        tasks[name] = (env, sorted(stops), dependencies)
        earlier.add(name)
    return state, tasks, progress, nested


def show_next(state, tasks, progress, nested):
    if state in ("completed", "rolled_back"):
        print(f"No next task: plan is {state}.")
        return 0
    name = next((name for name in tasks if not progress[name]), None)
    if name is None:
        print("STOP: No pending tasks; reconcile evidence before final verification and closeout.")
        return 3
    env, gates, dependencies = tasks[name]
    print(f"Next candidate: Task {name} ({env}); verify targets before acting.")
    stops = []
    if state == "in_progress":
        stops.append("reconcile interrupted state and re-check relevant gates")
    stops.extend(f"reverify Task {dep}" for dep in dependencies)
    for child, parent in nested.items():
        while parent in nested:
            parent = nested[parent]
        if parent == name:
            stops.append(f"check target and gates of nested legacy Task {child}")
    stops.extend(f"current operator approval: {gate}" for gate in gates)
    for stop in stops:
        print(f"STOP: {stop}")
    return 3 if stops else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument(
        "--next", action="store_true",
        help="list candidate and required rechecks, not permission",
    )
    args = parser.parse_args()
    try:
        state, tasks, progress, nested = validate(args.plan.resolve())
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"validate-plan: {error}", file=sys.stderr)
        return 1
    print(f"Structure valid: {len(tasks)} task(s), status {state}.")
    return show_next(state, tasks, progress, nested) if args.next else 0


if __name__ == "__main__":
    sys.exit(main())
