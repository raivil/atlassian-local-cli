import sys
from unittest.mock import patch

import pytest

from atlassian_local_cli.cli import main


class TestCliParsing:
    def test_no_command_exits(self):
        with pytest.raises(SystemExit):
            sys.argv = ["atlassian-local-cli"]
            main()

    def test_help_exits(self):
        with pytest.raises(SystemExit) as exc_info:
            sys.argv = ["atlassian-local-cli", "--help"]
            main()
        assert exc_info.value.code == 0

    @pytest.mark.parametrize("flag", ["--version", "-v"])
    def test_version_flag_exits_zero_and_prints_version(self, flag, capsys):
        with pytest.raises(SystemExit) as exc_info:
            sys.argv = ["atlassian-local-cli", flag]
            main()
        assert exc_info.value.code == 0
        assert "atlassian-local-cli" in capsys.readouterr().out

    @patch("atlassian_local_cli.cli.jira_get")
    def test_dispatch_calls_handler(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "jira-get", "PROJ-1"]
        main()
        mock_handler.assert_called_once()

    @patch("atlassian_local_cli.cli.wiki_attachments")
    def test_wiki_attachments_parses_flags(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-attachments", "12345", "-o", "att", "--match", "*.txt"]
        main()
        args = mock_handler.call_args[0][0]
        assert args.page_id == "12345"
        assert args.output == "att"
        assert args.match == "*.txt"
        assert args.json is False

    @patch("atlassian_local_cli.cli.wiki_comments")
    def test_wiki_comments_parses_flags(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-comments", "12345", "--location", "resolved"]
        main()
        args = mock_handler.call_args[0][0]
        assert args.page_id == "12345"
        assert args.location == "resolved"
        assert args.json is False

    @patch("atlassian_local_cli.cli.wiki_comments")
    def test_wiki_comments_defaults_to_all_locations(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-comments", "12345"]
        main()
        assert mock_handler.call_args[0][0].location == "all"

    @patch("atlassian_local_cli.cli.wiki_comment")
    def test_wiki_comment_parses_body(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-comment", "12345", "--body", "hi"]
        main()
        args = mock_handler.call_args[0][0]
        assert args.page_id == "12345"
        assert args.body == "hi"
        assert args.body_file is None

    @patch("atlassian_local_cli.cli.wiki_comment_delete")
    def test_wiki_comment_delete_parses_yes(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-comment-delete", "9001", "--yes"]
        main()
        args = mock_handler.call_args[0][0]
        assert args.comment_id == "9001"
        assert args.yes is True

    @patch("atlassian_local_cli.cli.wiki_export")
    def test_wiki_export_attachments_flag(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-export", "12345", "-o", "p.md", "--attachments"]
        main()
        args = mock_handler.call_args[0][0]
        assert args.output == "p.md"
        assert args.attachments is True

    @patch("atlassian_local_cli.cli.wiki_export")
    def test_wiki_export_attachments_defaults_off(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-export", "12345"]
        main()
        assert mock_handler.call_args[0][0].attachments is False

    @patch("atlassian_local_cli.cli.wiki_attach")
    def test_wiki_attach_parses_several_files_and_flags(self, mock_handler):
        sys.argv = [
            "atlassian-local-cli", "wiki-attach", "12345", "a.pdf", "b.csv",
            "--replace", "--comment", "quarterly refresh",
        ]
        main()
        args = mock_handler.call_args[0][0]
        assert args.page_id == "12345"
        assert args.files == ["a.pdf", "b.csv"]
        assert args.replace is True
        assert args.comment == "quarterly refresh"
        assert args.name is None

    @patch("atlassian_local_cli.cli.wiki_attach")
    def test_wiki_attach_defaults_to_refusing_replacement(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-attach", "12345", "a.pdf"]
        main()
        assert mock_handler.call_args[0][0].replace is False

    @patch("atlassian_local_cli.cli.wiki_attachment_delete")
    def test_wiki_attachment_delete_parses_name_and_yes(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-attachment-delete", "12345", "report.pdf", "--yes"]
        main()
        args = mock_handler.call_args[0][0]
        assert args.page_id == "12345"
        assert args.name == "report.pdf"
        assert args.id is None
        assert args.yes is True

    @patch("atlassian_local_cli.cli.wiki_attachment_delete")
    def test_wiki_attachment_delete_takes_an_id_without_a_name(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-attachment-delete", "12345", "--id", "att7", "--yes"]
        main()
        args = mock_handler.call_args[0][0]
        assert args.name is None
        assert args.id == "att7"

    @patch("atlassian_local_cli.cli.wiki_search")
    def test_wiki_search_parses_filters(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-search", "--text", "pentest", "--space", "HG",
                    "--type", "page", "--contributor", "me", "--modified-since", "2026-11-01",
                    "--parent", "982417416", "--order-by", "lastmodified", "--reverse", "--limit", "5", "--json"]
        main()
        args = mock_handler.call_args[0][0]
        assert (args.text, args.space, args.type, args.contributor) == ("pentest", "HG", "page", "me")
        assert (args.modified_since, args.parent, args.order_by) == ("2026-11-01", "982417416", "lastmodified")
        assert args.reverse is True and args.json is True
        assert args.limit == 5

    @patch("atlassian_local_cli.cli.wiki_search")
    def test_wiki_search_defaults(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-search", "--cql", "label = runbook"]
        main()
        args = mock_handler.call_args[0][0]
        assert args.cql == "label = runbook"
        assert args.limit == 25
        assert args.json is False and args.reverse is False
        assert args.title is None and args.order_by is None

    def test_wiki_search_rejects_an_unknown_type(self):
        sys.argv = ["atlassian-local-cli", "wiki-search", "--type", "pages"]
        with pytest.raises(SystemExit) as exc_info:
            main()
        assert exc_info.value.code == 2

    @patch("atlassian_local_cli.cli.wiki_move")
    def test_wiki_move_parses_a_new_parent(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-move", "12345", "--parent", "678"]
        main()
        args = mock_handler.call_args[0][0]
        assert (args.page_id, args.parent, args.before, args.after) == ("12345", "678", None, None)
        assert args.allow_exposure is False

    @patch("atlassian_local_cli.cli.wiki_move")
    def test_wiki_move_parses_sibling_position_and_exposure_flag(self, mock_handler):
        sys.argv = ["atlassian-local-cli", "wiki-move", "12345", "--before", "678", "--allow-exposure"]
        main()
        args = mock_handler.call_args[0][0]
        assert (args.parent, args.before, args.after) == (None, "678", None)
        assert args.allow_exposure is True

    @pytest.mark.parametrize("destination", [[], ["--parent", "1", "--after", "2"]])
    def test_wiki_move_needs_exactly_one_destination(self, destination):
        sys.argv = ["atlassian-local-cli", "wiki-move", "12345", *destination]
        with pytest.raises(SystemExit) as exc_info:
            main()
        assert exc_info.value.code == 2
