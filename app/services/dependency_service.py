"""FR-06: dependency rules. Pure functions. Edges are (task_id, prerequisite_id)."""
from __future__ import annotations


class DependencyError(ValueError):
    pass


def would_create_cycle(task_id: int, prerequisite_id: int, edges: list[tuple[int, int]]) -> bool:
    """Adding 'task depends on prerequisite' is cyclic if prerequisite already (transitively) depends on task."""
    prereqs: dict[int, list[int]] = {}
    for t, p in edges:
        prereqs.setdefault(t, []).append(p)
    stack, seen = [prerequisite_id], set()
    while stack:
        node = stack.pop()
        if node == task_id:
            return True
        if node in seen:
            continue
        seen.add(node)
        stack.extend(prereqs.get(node, []))
    return False


def validate_new_dependency(task_id: int, prerequisite_id: int, edges: list[tuple[int, int]]) -> None:
    if task_id == prerequisite_id:
        raise DependencyError("A task cannot depend on itself.")
    if (task_id, prerequisite_id) in edges:
        raise DependencyError("This dependency already exists.")
    if would_create_cycle(task_id, prerequisite_id, edges):
        raise DependencyError("This dependency would create a circular chain.")


def incomplete_prerequisites(prerequisites: list[dict]) -> list[dict]:
    return [p for p in prerequisites if p["status"] != "Done"]


def validate_completion(prerequisites: list[dict]) -> None:
    """A task may be marked Done only when every prerequisite is Done."""
    blocking = incomplete_prerequisites(prerequisites)
    if blocking:
        names = ", ".join(f"'{p['title']}'" for p in blocking)
        raise DependencyError(f"Cannot complete this task yet. Finish its prerequisites first: {names}.")


def validate_reopen(dependents: list[dict]) -> None:
    """A Done prerequisite cannot be reopened while a dependent task is already Done."""
    done = [d for d in dependents if d["status"] == "Done"]
    if done:
        names = ", ".join(f"'{d['title']}'" for d in done)
        raise DependencyError(f"Cannot reopen this task because dependent tasks are already completed: {names}.")
