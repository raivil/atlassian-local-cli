from argparse import Namespace
from unittest.mock import MagicMock, patch

import pytest
from atlassian.errors import ApiError

from atlassian_local_cli.wiki_move import wiki_move

MOVE_ACCEPTED = {"longTaskId": "task-1", "validationErrors": [], "successful": True, "complete": False}
TASK_DONE = {"percentageComplete": 100, "successful": True, "messages": [{"translation": "Page move complete."}]}
TASK_RUNNING = {"percentageComplete": 40, "successful": True, "messages": []}


def _tree():
    return {
        "1": {"title": "Dev Home", "space": "DEV", "parent": None},
        "10": {"title": "Alpha", "space": "DEV", "parent": "1"},
        "11": {"title": "Alpha Child", "space": "DEV", "parent": "10"},
        "12": {"title": "Alpha Grandchild", "space": "DEV", "parent": "11"},
        "20": {"title": "Beta", "space": "DEV", "parent": "1"},
        "21": {"title": "Beta Child", "space": "DEV", "parent": "20"},
        "100": {"title": "Ops Home", "space": "OPS", "parent": None},
        "900": {"title": "", "space": "DEV", "parent": "10", "type": "comment"},
    }


def _client(tree, *, move_result=MOVE_ACCEPTED, applies=True, tasks=None, restricted=()):
    """A client over an in-memory page tree. move_page re-parents the page the way
    the server does, so a test can assert on where the page ends up, and
    `applies=False` models a server that answers success without moving anything."""
    confluence = MagicMock()

    def get_page(page_id, expand=None):
        if page_id not in tree:
            raise ApiError("There is no content with the given id")
        node = tree[page_id]
        chain, parent = [], node["parent"]
        while parent:
            chain.insert(0, {"id": parent, "title": tree[parent]["title"]})
            parent = tree[parent]["parent"]
        return {
            "id": page_id,
            "type": node.get("type", "page"),
            "title": node["title"],
            "space": {"key": node["space"]},
            "ancestors": chain,
        }

    def move_page(space_key, page_id, target_id=None, position="append"):
        if applies and isinstance(move_result, dict) and not move_result.get("actionErrors"):
            tree[page_id]["parent"] = target_id if position == "append" else tree[target_id]["parent"]
            tree[page_id]["space"] = tree[target_id]["space"]
        return move_result

    def restrictions(content_id):
        size = 1 if content_id in restricted else 0
        return {"read": {"restrictions": {"user": {"size": size}, "group": {"size": 0}}}}

    confluence.get_page_by_id.side_effect = get_page
    confluence.move_page.side_effect = move_page
    confluence.get_all_restrictions_for_content.side_effect = restrictions
    confluence.check_long_task_result.side_effect = tasks or (lambda task_id: TASK_DONE)
    return confluence


def _args(page_id, parent=None, before=None, after=None, allow_exposure=False):
    return Namespace(page_id=page_id, parent=parent, before=before, after=after, allow_exposure=allow_exposure)


@pytest.fixture(autouse=True)
def _no_sleep():
    with patch("atlassian_local_cli.wiki_move.time.sleep") as sleep:
        yield sleep


@patch("atlassian_local_cli.wiki_move.create_confluence")
class TestWikiMove:
    def test_parent_appends_under_the_target(self, mock_create, capsys):
        tree = _tree()
        confluence = mock_create.return_value = _client(tree)

        wiki_move(_args("11", parent="20"))

        confluence.move_page.assert_called_once_with("DEV", "11", target_id="20", position="append")
        assert tree["11"]["parent"] == "20"
        out = capsys.readouterr().out
        assert "Moved page 11: Alpha Child" in out
        assert "from: Alpha (10) in DEV" in out
        assert "to:   Beta (20) in DEV" in out

    def test_before_places_the_page_above_a_sibling(self, mock_create, capsys):
        tree = _tree()
        confluence = mock_create.return_value = _client(tree)

        wiki_move(_args("11", before="21"))

        confluence.move_page.assert_called_once_with("DEV", "11", target_id="21", position="above")
        assert "to:   Beta (20) in DEV, before Beta Child (21)" in capsys.readouterr().out

    def test_after_places_the_page_below_a_sibling(self, mock_create, capsys):
        tree = _tree()
        confluence = mock_create.return_value = _client(tree)

        wiki_move(_args("11", after="21"))

        confluence.move_page.assert_called_once_with("DEV", "11", target_id="21", position="below")
        assert "to:   Beta (20) in DEV, after Beta Child (21)" in capsys.readouterr().out

    def test_reordering_beside_a_top_level_page_reports_the_space_root(self, mock_create, capsys):
        mock_create.return_value = _client(_tree())

        wiki_move(_args("11", after="1"))

        assert "to:   top level of DEV, after Dev Home (1)" in capsys.readouterr().out

    def test_move_into_another_space_reports_both_spaces(self, mock_create, capsys):
        confluence = mock_create.return_value = _client(_tree())

        wiki_move(_args("11", parent="100", allow_exposure=True))

        confluence.move_page.assert_called_once_with("OPS", "11", target_id="100", position="append")
        captured = capsys.readouterr()
        assert "from: Alpha (10) in DEV" in captured.out
        assert "to:   Ops Home (100) in OPS" in captured.out
        assert "Warning" in captured.err and "OPS" in captured.err


@patch("atlassian_local_cli.wiki_move.create_confluence")
class TestWikiMoveRefusals:
    def test_refuses_a_page_as_its_own_target(self, mock_create, capsys):
        confluence = mock_create.return_value = _client(_tree())

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="11"))

        assert exc.value.code == 1
        confluence.move_page.assert_not_called()
        assert "itself" in capsys.readouterr().err

    @pytest.mark.parametrize("flag", ["parent", "before", "after"])
    def test_refuses_a_target_inside_the_moved_subtree(self, mock_create, capsys, flag):
        confluence = mock_create.return_value = _client(_tree())

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("10", **{flag: "12"}))

        assert exc.value.code == 1
        confluence.move_page.assert_not_called()
        assert "Alpha Grandchild (12) is inside the page being moved" in capsys.readouterr().err

    @pytest.mark.parametrize("page_id, target", [("900", "20"), ("11", "900")])
    def test_refuses_content_that_is_not_a_page(self, mock_create, capsys, page_id, target):
        confluence = mock_create.return_value = _client(_tree())

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args(page_id, parent=target))

        assert exc.value.code == 1
        confluence.move_page.assert_not_called()
        assert "900 is a comment, not a page" in capsys.readouterr().err

    def test_unknown_id_is_named_in_the_error(self, mock_create, capsys):
        confluence = mock_create.return_value = _client(_tree())

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="404404"))

        assert exc.value.code == 1
        confluence.move_page.assert_not_called()
        assert "404404" in capsys.readouterr().err


@patch("atlassian_local_cli.wiki_move.create_confluence")
class TestWikiMoveFailures:
    def test_action_errors_fail_with_the_servers_reason(self, mock_create, capsys):
        mock_create.return_value = _client(_tree(), move_result={"actionErrors": ["Can't move the page here."]})

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="20"))

        assert exc.value.code == 1
        captured = capsys.readouterr()
        assert "Can't move the page here." in captured.err
        assert "Moved" not in captured.out

    def test_validation_errors_fail_too(self, mock_create, capsys):
        mock_create.return_value = _client(
            _tree(), move_result={"validationErrors": ["A page with this title already exists"], "longTaskId": "t"}
        )

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="100", allow_exposure=True))

        assert exc.value.code == 1
        assert "A page with this title already exists" in capsys.readouterr().err

    def test_html_answer_is_a_refusal_not_a_success(self, mock_create, capsys):
        """The action answers 200 with its 'Not Permitted' page, which the client
        parses to None; treating that as success would report a move that never happened."""
        mock_create.return_value = _client(_tree(), move_result=None)

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="20"))

        assert exc.value.code == 1
        captured = capsys.readouterr()
        assert "refused" in captured.err
        assert "Moved" not in captured.out

    def test_fails_when_the_page_did_not_actually_move(self, mock_create, capsys):
        mock_create.return_value = _client(_tree(), applies=False)

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="20"))

        assert exc.value.code == 1
        captured = capsys.readouterr()
        assert "reported success" in captured.err
        assert "is at Alpha (10) in DEV, not Beta (20) in DEV" in captured.err
        assert "Moved" not in captured.out


@patch("atlassian_local_cli.wiki_move.create_confluence")
class TestWikiMoveLongTask:
    def test_waits_for_the_move_task_to_finish(self, mock_create, capsys, _no_sleep):
        tasks = iter([TASK_RUNNING, TASK_RUNNING, TASK_DONE])
        confluence = mock_create.return_value = _client(_tree(), tasks=lambda task_id: next(tasks))

        wiki_move(_args("11", parent="20"))

        confluence.check_long_task_result.assert_called_with("task-1")
        assert _no_sleep.call_count == 2
        assert "Moved page 11" in capsys.readouterr().out

    def test_failed_task_reports_its_messages(self, mock_create, capsys):
        failed = {"percentageComplete": 60, "successful": False, "messages": [{"translation": "Move failed: locked"}]}
        mock_create.return_value = _client(_tree(), tasks=lambda task_id: failed)

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="20"))

        assert exc.value.code == 1
        captured = capsys.readouterr()
        assert "Move failed: locked" in captured.err
        assert "Moved" not in captured.out

    def test_gives_up_on_a_task_that_never_finishes(self, mock_create, capsys):
        mock_create.return_value = _client(_tree(), tasks=lambda task_id: TASK_RUNNING)

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="20"))

        assert exc.value.code == 1
        captured = capsys.readouterr()
        assert "task-1" in captured.err
        assert "Moved" not in captured.out

    def test_unreadable_task_falls_back_to_checking_the_page(self, mock_create, capsys):
        """A task the server no longer lists says nothing about the move; where
        the page actually sits does."""

        def gone(task_id):
            raise ApiError("There is no task with the given key")

        mock_create.return_value = _client(_tree(), tasks=gone)

        wiki_move(_args("11", parent="20"))

        assert "Moved page 11" in capsys.readouterr().out

    def test_answer_without_a_task_id_is_still_verified(self, mock_create, capsys):
        confluence = mock_create.return_value = _client(_tree(), move_result={"validationErrors": []})

        wiki_move(_args("11", parent="20"))

        confluence.check_long_task_result.assert_not_called()
        assert "Moved page 11" in capsys.readouterr().out


@patch("atlassian_local_cli.wiki_move.create_confluence")
class TestWikiMoveInheritedRestrictions:
    def test_refuses_to_leave_an_ancestor_that_restricts_viewing(self, mock_create, capsys):
        tree = _tree()
        confluence = mock_create.return_value = _client(tree, restricted={"10"})

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="20"))

        assert exc.value.code == 1
        confluence.move_page.assert_not_called()
        assert tree["11"]["parent"] == "10"
        err = capsys.readouterr().err
        assert "Alpha (10)" in err
        assert "--allow-exposure" in err

    def test_allow_exposure_moves_and_still_warns(self, mock_create, capsys):
        tree = _tree()
        mock_create.return_value = _client(tree, restricted={"10"})

        wiki_move(_args("11", parent="20", allow_exposure=True))

        assert tree["11"]["parent"] == "20"
        captured = capsys.readouterr()
        assert "Moved page 11" in captured.out
        assert "Warning" in captured.err
        assert "Alpha (10)" in captured.err

    def test_restricted_ancestor_the_page_stays_under_does_not_block(self, mock_create, capsys):
        tree = _tree()
        confluence = mock_create.return_value = _client(tree, restricted={"1"})

        wiki_move(_args("11", parent="20"))

        assert tree["11"]["parent"] == "20"
        checked = [call.args[0] for call in confluence.get_all_restrictions_for_content.call_args_list]
        assert checked == ["10"]

    def test_group_restrictions_count(self, mock_create):
        confluence = mock_create.return_value = _client(_tree())
        confluence.get_all_restrictions_for_content.side_effect = lambda content_id: {
            "read": {"restrictions": {"user": {"size": 0}, "group": {"size": 2}}}
        }

        with pytest.raises(SystemExit):
            wiki_move(_args("11", parent="20"))

        confluence.move_page.assert_not_called()

    def test_refuses_to_change_space_without_the_flag(self, mock_create, capsys):
        """Space permissions decide who can view a page, so another space is
        another audience even when no ancestor carries a restriction."""
        tree = _tree()
        confluence = mock_create.return_value = _client(tree)

        with pytest.raises(SystemExit) as exc:
            wiki_move(_args("11", parent="100"))

        assert exc.value.code == 1
        confluence.move_page.assert_not_called()
        assert tree["11"]["space"] == "DEV"
        err = capsys.readouterr().err
        assert "DEV" in err and "OPS" in err
        assert "--allow-exposure" in err
