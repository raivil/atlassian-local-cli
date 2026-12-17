import sys
import time

from atlassian.errors import ApiError

from .clients import create_confluence

# CLI flag -> the `position` value the web UI's move dialog sends.
POSITIONS = {"parent": "append", "before": "above", "after": "below"}

TASK_POLLS = 60
TASK_POLL_SECONDS = 1


def _fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)


def _fetch(confluence, content_id):
    try:
        content = confluence.get_page_by_id(content_id, expand="ancestors,space")
    except ApiError as e:
        _fail(f"Error: {content_id}: {e}")
    # Comment and attachment ids look the same as page ids.
    if content.get("type") != "page":
        _fail(f"Error: {content_id} is a {content.get('type')}, not a page.")
    return content


def _label(content):
    return f"{content['title']} ({content['id']})"


def _location(ancestors, space_key):
    if not ancestors:
        return f"top level of {space_key}"
    return f"{_label(ancestors[-1])} in {space_key}"


def _restricts_viewing(confluence, content_id):
    read = (confluence.get_all_restrictions_for_content(content_id) or {}).get("read") or {}
    subjects = read.get("restrictions") or {}
    return any((subjects.get(kind) or {}).get("size") for kind in ("user", "group"))


def _wait_for_task(confluence, task_id):
    for _ in range(TASK_POLLS):
        try:
            task = confluence.check_long_task_result(task_id) or {}
        except ApiError:
            return
        if task.get("successful") is False:
            messages = "; ".join(m.get("translation", "") for m in task.get("messages") or [])
            _fail(f"Error: move task {task_id} failed: {messages or 'no reason given'}")
        if task.get("percentageComplete", 0) >= 100:
            return
        time.sleep(TASK_POLL_SECONDS)
    _fail(
        f"Error: move task {task_id} was still running after {TASK_POLLS * TASK_POLL_SECONDS}s. "
        "The move may yet complete; check the page before retrying."
    )


def wiki_move(args):
    kind, target_id = next((k, getattr(args, k)) for k in POSITIONS if getattr(args, k))

    confluence = create_confluence()
    page = _fetch(confluence, args.page_id)
    target = _fetch(confluence, target_id)

    if page["id"] == target["id"]:
        _fail(f"Refusing to move page {page['id']} relative to itself.")
    if any(a["id"] == page["id"] for a in target["ancestors"]):
        _fail(f"Refusing to move page {page['id']}: {_label(target)} is inside the page being moved.")

    old_chain = page["ancestors"]
    new_chain = target["ancestors"] + ([target] if kind == "parent" else [])

    # A page inherits view restrictions from every ancestor, and its space's
    # permissions on top, so leaving either can widen who reads the page and
    # everything under it.
    kept = {a["id"] for a in new_chain}
    left = [a for a in old_chain if a["id"] not in kept and _restricts_viewing(confluence, a["id"])]
    old_space, new_space = page["space"]["key"], target["space"]["key"]
    exposures, warnings = [], []
    if old_space != new_space:
        exposures.append(
            f"it would go from space {old_space} to {new_space}, whose permissions then decide who can view it"
        )
        warnings.append(f"are now governed by the permissions of space {new_space}")
    if left:
        left_names = ", ".join(_label(a) for a in left)
        exposures.append(f"it would leave {left_names}, which restricts who can view it")
        warnings.append(f"no longer inherit the view restriction of {left_names}")
    if exposures and not args.allow_exposure:
        _fail(
            f"Refusing to move page {page['id']}: {'; and '.join(exposures)}. "
            "The page and its children could become visible to more people. "
            "Re-run with --allow-exposure to move anyway."
        )

    result = confluence.move_page(new_space, page["id"], target_id=target["id"], position=POSITIONS[kind])
    # movepage.action answers 200 whether or not it moved anything: a refusal is
    # either its HTML "Not Permitted" page (parsed to None) or a JSON error list.
    if not isinstance(result, dict):
        _fail(
            f"Error: Confluence refused to move page {page['id']} without giving a reason. "
            "Usually you lack permission to edit the page or to add pages at the destination."
        )
    errors = (result.get("actionErrors") or []) + (result.get("validationErrors") or [])
    if errors:
        _fail(f"Error: Confluence refused to move page {page['id']}: {'; '.join(errors)}")
    if result.get("longTaskId"):
        _wait_for_task(confluence, result["longTaskId"])

    moved = _fetch(confluence, page["id"])
    landed = _location(moved["ancestors"], moved["space"]["key"])
    expected_parent = new_chain[-1]["id"] if new_chain else None
    actual_parent = moved["ancestors"][-1]["id"] if moved["ancestors"] else None
    if actual_parent != expected_parent:
        _fail(
            f"Error: Confluence reported success, but page {page['id']} is at {landed}, "
            f"not {_location(new_chain, new_space)}."
        )

    beside = "" if kind == "parent" else f", {kind} {_label(target)}"
    print(f"Moved page {page['id']}: {page['title']}")
    print(f"  from: {_location(old_chain, old_space)}")
    print(f"  to:   {landed}{beside}")
    for warning in warnings:
        print(f"Warning: page {page['id']} and its children {warning}.", file=sys.stderr)
