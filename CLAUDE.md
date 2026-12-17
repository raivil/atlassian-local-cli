# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

CLI tool (`atlassian-local-cli`) for interacting with Confluence and Jira. Uses `atlassian-python-api` for API calls, `html2text` for HTML→MD export, and `markdown` for MD→HTML upload.

## Commands

```bash
make setup                                                  # Install dependencies (uv sync)
make test                                                   # Run tests
make test-cov                                               # Run tests with coverage (terminal + HTML)
uv run pytest tests/test_converters.py::TestMdToConfluenceHtml::test_status_badge  # Run a single test
make build                                                  # Build standalone binary (PyInstaller)
make clean                                                  # Remove build artifacts
make wiki-export PAGE=<id> [OUTPUT=out.md] [ATTACHMENTS=1]  # Export Confluence page
make wiki-update PAGE=<id> INPUT=<file.md>                  # Update Confluence page
make wiki-search [CQL='...'] [TEXT=...] [SPACE=...] [JSON=1]  # Search Confluence with CQL/filters
make wiki-attachments PAGE=<id> [OUTPUT=<dir>]              # List or download page attachments
make wiki-attach PAGE=<id> FILES="<f> [f...]" [REPLACE=1]   # Attach local files to a page
make wiki-attachment-delete PAGE=<id> NAME=<file> YES=1     # Delete a page attachment
make wiki-comments PAGE=<id> [LOCATION=footer] [JSON=1]     # List page comments
make wiki-comment PAGE=<id> BODY="<markdown>"               # Add a page comment
make wiki-comment-delete COMMENT=<id> YES=1                 # Delete a page comment
make wiki-raw PAGE=<id> [MACROS=1]                          # Dump raw page HTML / list macros (debug exports)
make wiki-create SPACE=<key> TITLE="title" INPUT=<file.md>  # Create Confluence page
make wiki-move PAGE=<id> PARENT=<id> | BEFORE=<id> | AFTER=<id>  # Move a page under another, or beside a sibling
make wiki-delete PAGE=<id> YES=1 [CASCADE=1]                # Delete Confluence page (moves to trash)
make jira-create PROJECT=<key> SUMMARY="..."                 # Create a Jira issue
make jira-link-epic ISSUES="A-1 A-2" EPIC=<key>              # Link issues to an epic
make jira-get ISSUE=<key>                                   # Display a Jira issue
make jira-my-tasks [JSON=1] [LIMIT=50]                      # List your assigned tasks
make jira-transition ISSUE=<key> [STATUS="<status>"] [RESOLUTION="Won't Do"]  # Transition issue (omit STATUS to list options)
make jira-update ISSUE=<key> [SUMMARY=...] [PRIORITY=...]   # Update individual attributes
make jira-me                                                # Print current user
make jira-open ISSUE=<key>                                  # Open issue in browser
make jira-search [JQL=...] [ASSIGNEE=me] [PROJECT=...]      # Search Jira with JQL/filters
make jira-comment ISSUE=<key> BODY="..."                    # Add a comment
make jira-comments ISSUE=<key>                              # List comments
make jira-comment-update ISSUE=<key> COMMENT=<id> BODY="..." # Replace a comment body
make jira-comment-delete ISSUE=<key> COMMENT=<id> YES=1     # Delete a comment
make jira-link FROM=<key> TO=<key> TYPE=Blocks              # Link two issues
make jira-unlink LINK_ID=<id>                               # Remove a link
make jira-link-types                                        # List link types
make jira-worklog ISSUE=<key> TIME="2h 30m"                 # Log work
make jira-sprints BOARD=<id>                                # List sprints on a board
make jira-sprint-add SPRINT=<id> ISSUES="A-1 A-2"           # Add issues to sprint
make jira-sprint-issues SPRINT=<id>                         # List issues in sprint
make jira-clone ISSUE=<key> [REPLACE="old:new"]             # Clone an issue
make jira-delete ISSUE=<key> YES=1 [CASCADE=1]              # Delete an issue
make jira-epics [PROJECT=PROJ]                              # List epics
make jira-epic-issues EPIC=<key>                            # List children of an epic
make context-add NAME=<name>                                # Create a new context (prompts for values)
make context-list                                           # List configured contexts (active marked with *)
make context-current                                        # Print active context name
make context-use NAME=<name>                                # Set persistent default context
make context-show [NAME=<name>]                             # Show resolved config (tokens masked)
make context-unset                                          # Revert persistent default to 'default'
uv tool install . --reinstall                               # Install/update globally as `atlassian-local-cli`
```

Every make target accepts `CONTEXT=<name>` to override the active context for that single invocation (e.g., `make jira-get ISSUE=FOO-1 CONTEXT=work`).

## Configuration

Env vars loaded from `~/.config/atlassian-local-cli/.env` (the "default" context). See `.env.example`.

- `WIKI_URL` — defaults to `https://wiki.example.com/`
- `WIKI_USERNAME` / `WIKI_TOKEN` — Confluence auth (basic auth when username set, Bearer otherwise)
- `JIRA_URL` / `JIRA_TOKEN` — Jira auth
- `JIRA_USERNAME` — account email, required for Atlassian Cloud (basic auth). Ignored on Server/DC.
- `JIRA_AUTH` — `basic` or `bearer`, forcing the auth mode. Only needed for Cloud on a custom domain (which URL detection can't spot) or to opt a `*.atlassian.net` host out of basic auth.
- `WIKI_AUTH` — same override for Confluence.

### Contexts (multi-account)

Multiple accounts are supported kubectl-style. Storage layout:

```
~/.config/atlassian-local-cli/
  .env                       # the "default" context
  contexts/
    work.env                 # named context, selected via --context work
    personal.env
  current-context            # plain text; persistent default set via `context use`
```

Resolution order (highest priority first):
1. `--context <name>` flag passed on the command line
2. `current-context` file contents (set via `atlassian-local-cli context use <name>`)
3. `default` (i.e. `.env`)

Shell env vars (e.g. `JIRA_TOKEN=...`) still win over file values, matching prior behavior.

Create a context with `atlassian-local-cli context add <name>`: it prompts for any value not passed as a flag (tokens via `getpass`), writes `0600`, and refuses to overwrite without `--force`. Prompting is TTY-gated so scripted use works. It does not switch the active context.

The `--context` flag must appear **before** the subcommand: `atlassian-local-cli --context work jira-get FOO-1`. Management commands: `context list | current | use <name> | unset | show [name]`.

## Architecture

Python package in `src/atlassian_local_cli/` with `main.py` as a backward-compat shim for PyInstaller. Entry point `atlassian_local_cli.cli:main`. Managed with `uv` and built with `hatchling`.

- **`config.py`** — `Config` dataclass + `get_config()` with lazy loading/caching. `reset_config()` for test isolation. Multi-context: `set_active_context(name)` (from `--context` flag, clears cache), `set_current_context(name)` (persists to `current-context` file), `list_contexts()`, `context_env_path(name)`, `context_exists(name)`, `resolve_context_name()`, `validate_context_name()` (rejects names that would escape `CONTEXTS_DIR`), `write_context_env()` (backs `context add`; `0600` file in a `0700` dir, double-quoted/escaped values), `ContextNotFoundError`, `ContextExistsError`, `InvalidContextNameError`. Uses `dotenv_values` (not `load_dotenv`) so context switches don't pollute `os.environ` across calls within a single process.
- **`clients.py`** — `create_confluence()` / `create_jira()` factory functions. Both resolve auth through `_auth_override()` (validates `WIKI_AUTH`/`JIRA_AUTH`) then `_is_cloud_host()`. Confluence: a set `WIKI_USERNAME` **or** a Cloud host means basic auth; Cloud without the username exits with a message naming the key, because Bearer gets a 403 there. A Server username still implies basic — Confluence has always chosen auth that way, so existing configs keep working. Jira picks by **URL** only, not username: `_jira_uses_basic_auth()` sends basic auth for `*.atlassian.net` (Cloud wants email + API token and 401s on Bearer) and a Bearer PAT otherwise (Server/DC 401s on basic). `JIRA_AUTH=basic|bearer` overrides the detection. Keying off `JIRA_USERNAME` instead would break the many Server configs carrying a stray, previously-unread username line.
- **`converters.py`** — all pure transformation functions:
  - `preprocess_export_html()` — converts Confluence HTML to markdown tokens before html2text (status badges → `{status:TITLE|colour}`, user mentions → `@username`)
  - `md_to_confluence_html()` — converts markdown to Confluence storage format. Processes status badges and `@username` *before* the markdown parser (to avoid `|` in `{status:X|colour}` breaking table parsing), then transforms `<pre><code>` into `ac:structured-macro` code macros
  - Colspan table section headers: `|| TEXT ||` in markdown ↔ `<th colspan="N">` in Confluence. Column count auto-detected from thead.
  - Page Properties (`details` macro) ↔ `<!-- page-properties[ id=X] -->` directive above a markdown table. The first row is a cosmetic header (discarded on upload); each subsequent row becomes a property (`<th>` key + `<td>` value). Upload builds the macro in `extract_page_properties()`/`_build_details_macro()` (cell values reuse `{status}`/`@user`/`{date}`/links; block content like a list may be written as inline HTML in the cell). Export (`find_details_ids()` + `extract_page_property_divs()`) rewrites the rendered `plugin-tabmeta-details` div back into the directive — reading the `id` from `body.storage` and correlating divs by order — which also removes the rendered copy from the body so `details` is no longer duplicated on round-trip.
  - Page Properties Report (`detailssummary` macro) ↔ `<!-- page-properties-report key=value key="quoted" -->` (each key becomes an `ac:parameter`). Export via `find_report_params()`/`extract_report_macros()` (matches the rendered `metadata-summary-macro` table; handles both `ac:macro` and `ac:structured-macro` storage forms).
  - Passthrough (`extract_unknown_macros`) now also captures legacy top-level `<ac:macro>` elements (`_find_legacy_macros`) so older macros aren't silently dropped. `details`/`detailssummary` are in `KNOWN_MACRO_TYPES` so they're handled by the dedicated logic above, not the generic footer. (Truly arbitrary unknown macros still duplicate on export — there is no reliable anchor for them in `export_view`.)
  - Inline text formatting. Upload converts GFM `~~x~~` to `<s>` before the markdown parser (Python-Markdown has no strikethrough), skipping fenced blocks and code spans via `_sub_outside_code()`. Export normalises Confluence's `text-decoration` spans to `<s>`/`<u>`, then `_shield_inline_html()` hides `<u>`/`<ins>`/`<sup>`/`<sub>` behind `\x01` sentinels that `_restore_inline_html()` turns back into literal HTML after html2text — html2text folds `<u>` into emphasis (silently turning underline into *italic*) and drops `<sup>`/`<sub>` while keeping their text. Only the tags are shielded, never their contents, so nested formatting still converts.
  - Strikethrough substitutes through `_sub_masking_code()`, not `_sub_outside_code()`. The latter runs `re.sub` per non-code segment, which splits a ``~~`x`~~`` pair across two scopes: neither half finds its partner, and the orphans then pair with the next span's — in a table row that swallows the ` | ` separator into `<s>` and emits a tag opening in one `<td>` and closing in the next. `_sub_masking_code()` masks code regions, substitutes across the whole text, then restores. The token substitutions (`{status}`/`{jira}`/`{date}`) stay on `_sub_outside_code()`: they are self-contained and can never straddle a code region.
  - `_protect_space_before_inline()` (last step of `preprocess_export_html`) stands `SPACE_SENTINEL` in for a space html2text would drop, and `postprocess_export_md()` restores it first, before `_restore_inline_html()` does its own space juggling. html2text discards the space that *ends a text run* inside emphasis when an inline element follows: `<s>tags to <code>x</code></s>` exports as ``~~tags to`x`~~``. Only that shape qualifies — where the space follows a closing tag (`<strong>TLS:</strong> <code>x</code>`, or a lone space between `</em>` and `<code>` inside a `<strong>`) html2text supplies its own and protecting it yields ``**TLS:**  `x` ``. That regression was caught by diffing a real 50KB page, not by the unit tests; the narrowed guard re-exports it unchanged. The guard runs after every structural rewrite in `preprocess_export_html`, because those match on `\s*` between tags and a sentinel standing in for a space defeats them.
  - `strip_frontmatter_and_title()` — strips YAML frontmatter and `# Title` heading from markdown before upload
- **`wiki.py`** — `_page_url()` builds page links from the *client's* base URL, not `WIKI_URL`: Cloud serves Confluence under `/wiki`, which `Confluence.__init__` appends (along with `cloud=True`) but `WIKI_URL` never carries. Using `WIKI_URL` made exported frontmatter URLs and `wiki-create` output 404 on Cloud.
- **`wiki.py`** — `wiki-export --attachments` (requires `-o`) rewrites image links to bare filenames via `rewrite_attachment_images()` and downloads just those files beside the markdown, so `wiki-export` → `wiki-update` round-trips images. Rewriting without downloading is *worse* than not rewriting: `rewrite_local_images()` skips a src whose file is missing, so the upload would carry a relative `<img>` Confluence can't resolve — hence the two are coupled and `--attachments` errors without `-o`. A referenced file that isn't an attachment of this page (cross-page `ri:page` reference) is named on stderr.
- **`wiki.py`** — `_warn_unresolved_images()` warns on update *and* create when a relative `<img src>` has no file on disk, so that failure is loud instead of silently uploading a broken image.
- **`wiki.py`** — export prepends YAML frontmatter (page_id, space, version, author, dates, url) and `# Title`; update/create strip both before uploading. Export replaces Page Properties / Report output with editable directives (token placeholders substituted after html2text)
  - `wiki-attachments` lists a page's attachments, or downloads them with `-o <dir>` (`--match <glob>` filters, `--json` for scripting). Attachments referenced by the page body are *not* rewritten to local paths on export, so `wiki-export` → `wiki-update` still doesn't round-trip them.
  - `_iter_attachments()` pages through `get_attachments_from_content` 50 at a time. The library's own `download_attachments_from_page` never pages past the first batch, silently dropping files 51+, which is why it isn't used.
  - `_safe_attachment_name()` basenames and sanitizes the server-supplied title (it lands in an `open()` path) and dedupes post-sanitization collisions with a ` (1)` suffix; a download whose resolved path leaves the target dir is skipped. Existing files are overwritten, so re-running picks up newer attachment versions.
- **`wiki.py`** — `wiki-attach` uploads local files as attachments; `wiki-attachment-delete` removes one.
  - `attach_file` upserts on filename, so an unguarded upload silently supersedes whatever is already there, including a file someone else put on the page. `wiki-attach` lists the page's attachments first and refuses a colliding name unless `--replace`, then reports the bump (`Replaced report.pdf (v2 -> v3)`) from the version read during that preflight rather than a second lookup.
  - `_resolve_uploads()` stats every path and rejects `--name` with more than one FILE *before* the client is built. The uploads are sequential and not transactional, so validating per-file would leave the page holding a partial set; the running `Uploaded`/`Replaced` output is what records which files landed when a later upload fails.
  - Two FILEs that would land on the same attachment name are refused too: the collision map is built once, before the first upload, so a name repeated within one run would version-bump past `--replace` and leave only the last file.
  - `_content_type()` types the upload from the name Confluence stores it under, via `mimetypes`. The library's own map covers 8 image and Office extensions, so live testing showed a `.csv` and a `.sql` both landing as `application/binary` — served as opaque downloads, with no preview. `mimetypes` returns the library's own answer for all 8, so the fallback (a `None` guess) cannot regress them. Typing from the local path instead would mistype `--name rows.csv` applied to an extension-less temp file.
  - `--name` renames on upload and is what the collision check runs against — checking the local filename instead would let `--name` overwrite an existing attachment silently.
  - `wiki-attachment-delete` targets a filename (unique per page — the same key `attach_file` upserts on) or an `--id` from `wiki-attachments --json`, requires exactly one of the two, and prints the attachment before removing it. `--yes` is checked before `create_confluence()`, matching `wiki-delete`/`wiki-comment-delete`: building the client first reports a missing token instead of the actual problem.
- **`wiki_search.py`** — `wiki-search`. `build_search_cql()` follows `build_search_jql()`: `--cql` is AND-combined with the filter flags, and values go through `_quote()`, which escapes `"` and `\`.
  - `_split_order_by()` lifts a trailing `ORDER BY` out of `--cql` before the parenthesised wrap; left inside the parentheses it is a parse error. The scan matches quoted strings alongside the keyword, so `text ~ "sort order by date"` is not split. `--order-by` alongside a raw `ORDER BY` is refused. No default order, so `--text` keeps relevance ranking.
  - `_search()` pages on `start`, because `confluence.cql()` is a single request. It stops at `--limit`, at `totalSize`, or on an empty page; Server returns no `_links.next` for search. `expand=content.space` supplies the space key.
  - Rows strip the `@@@hl@@@` highlight markers and HTML entities from excerpts. Without a `--type`, hits include spaces (no `content`, so `id` is null) and attachments.
  - The library turns a 400 into `ApiValueError("The query cannot be parsed")`. The server's actual reason (`Missing closing quote … near field title`) survives only on `e.reason`, so it is printed together with the CQL that was sent. That is what lets an agent correct its own query.
- **`wiki_comments.py`** — `wiki-comments` (list), `wiki-comment` (add), `wiki-comment-delete`.
  - Listing renders the **rendered** body (`body.export_view`, falling back to `body.view` then `body.storage`) through html2text. Storage format keeps a code block as an `ac:structured-macro`, which html2text reduces to the bare language name while dropping the CDATA payload — caught in live testing, where a SQL block listed as just `sql`. `--json` still returns the full payload including `body.storage`.
  - Adding converts the markdown body with `md_to_confluence_html()` first: `add_comment()` posts its argument as `body.storage`, so raw markdown lands on the page as literal `**` and `- `.
  - `wiki-comment-delete` requires `--yes` and first fetches the id to confirm `type == "comment"`. `remove_content` deletes a *page* just as happily, and comment and page ids are indistinguishable by eye.
  - `_iter_comments()` pages 50 at a time (`get_page_comments` defaults to 25 and doesn't page). `--location footer|inline|resolved` passes through; `all` omits the param. Replies are indented by their `ancestors` depth. No `--reply-to`: `add_comment()` hardcodes `container` with no `ancestors`, though a raw POST with `ancestors` was confirmed working on this Server version.
- **`wiki_move.py`** — `wiki-move`, through the web UI's `/pages/movepage.action` (the library's `move_page`). `--parent`/`--before`/`--after` map to the action's `append`/`above`/`below`; exactly one is required.
  - The action answers HTTP 200 whether or not it moved anything. A refusal is either a JSON `actionErrors`/`validationErrors` list or its HTML "Not Permitted" page, which the client parses to `None`. So the handler checks the answer, waits on the `longTaskId` (`check_long_task_result`, 60 polls of 1s), then re-reads the page and fails unless its parent is the expected one. A task the server no longer lists is not an error: the re-read decides.
  - Both ids are fetched first (`expand=ancestors,space`). That gives the old location for the output (what an undo needs), a clear message for an unknown id or a comment id, and the refusal for a target inside the moved subtree — which the server only answers with "The state of the tree is unknown and being reloaded".
  - Leaving an ancestor that restricts viewing is refused without `--allow-exposure`: view restrictions are inherited, so the move would widen who can read the page and its children. Only ancestors the page actually leaves are checked (`get_all_restrictions_for_content`, `read` operation, user or group). A target in another space is refused the same way, without comparing the two spaces' permissions: another space is another audience. With the flag, the warnings print after the move succeeds.
  - No version bump, unlike re-parenting through `PUT rest/api/content` with `ancestors`. `spaceKey` is ignored when `targetId` is sent (a wrong key still moved the page live); the target's own space key is passed anyway. Verified live on Data Center 9.2.26 within one space. Cross-space and Cloud are untested. The REST `content/{id}/move/{position}/{targetId}` endpoint looks absent on this server: a GET answers 404, the same as a made-up path, where an existing PUT-only resource would answer 405.
- **`text_input.py`** — `resolve_body(inline, file_path)`, shared by `jira-comment` and `wiki-comment` (`-` reads stdin). Lived private in `jira_extras.py` until `wiki_comments.py` needed it; a wiki module importing from `jira_extras` is the wrong dependency direction.
- **`jira_commands.py`** — `build_jql()` constructs JQL from filter params; `jira-my-tasks` supports `--json` for integrations; `jira-transition` matches by status name (case-insensitive) or transition ID, then posts the resolved id via `set_issue_status_by_transition_id` (the library's `issue_transition`/`set_issue_status` re-resolve the arg as a *status name* and crash on our int id). `--resolution "Won't Do"` sets a resolution during the transition (validated case-insensitively against `get_all_resolutions`, posted as a `fields.resolution` payload; only works on transitions whose screen includes the resolution field); `jira-update` patches individual attributes (summary/description/priority/assignee/type/labels/epic/raw fields). `--label` replaces, `--add-label`/`--remove-label` mutate; pass `--field key=value` with JSON parsing for raw custom fields. Pass `--assignee none` or `--epic none` to clear.
- **`jira_extras.py`** — additional commands inspired by `ankitpokhrel/jira-cli`:
  - `jira-me`, `jira-open` (uses `webbrowser`), `jira-search` (rich JQL + filters, `--csv`/`--json`/`--order-by`/`--reverse`; `--jql` and filters AND together)
  - `jira-comment` / `jira-comments` / `jira-comment-update` / `jira-comment-delete` (add, list, replace and remove comments; `--body` or `--body-file -`). Update and delete both read the comment first via `issue_get_comment` and echo it: an edit in Jira leaves no user-visible copy of the previous body, so the printed one is all that survives, and an id that isn't on this issue becomes a message instead of a raw 404. `--no-notify` maps to the edit endpoint's `notifyUsers=false` (the library defaults it to true, so a typo fix would otherwise email every watcher). Delete requires `--yes`, refuses before building the client, and issues a raw `DELETE` on `{resource_url}/issue/{key}/comment/{id}` — the library has no delete-comment method.
  - `jira-link` / `jira-unlink` / `jira-link-types` (generic `create_issue_link` with inward/outward keys)
  - `jira-worklog` — `parse_time_spec()` parses Jira time strings (`"1w 2d 3h 30m"`) using `1w=5d, 1d=8h`; bare integers are minutes
  - `jira-sprints` / `jira-sprint-add` / `jira-sprint-issues` (uses Agile API via `get_all_sprints_from_board`/`add_issues_to_sprint`/`get_sprint_issues`)
  - `jira-clone` — copies summary/description/issuetype/priority/labels from source; `--replace find:replace` runs across summary+description
  - `jira-delete` — requires `--yes`; `--cascade` toggles sub-task deletion
  - `jira-epics` (JQL `issuetype = Epic`) / `jira-epic-issues` (tries Agile API first, falls back to JQL on Epic Link field)
- **`cli.py`** — argparse subcommands dispatching to wiki/jira handlers
