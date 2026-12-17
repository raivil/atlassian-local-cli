# Changelog

## v2.17.1 (2026-12-17)

### Security
- Five locked dependencies move to patched versions, closing all 15 open Dependabot alerts. The release binaries bundle these packages, so a binary older than this release still carries the old versions; download this one. An install from source picks them up on `uv sync`.
  - `certifi` 2026.4.22 → 2026.10.19 (critical, CVE-2026-144304): the old bundle trusts emSign root CAs whose intermediate CA keys were compromised. This is the trust store behind every HTTPS call to Jira and Confluence.
  - `urllib3` 2.7.0 → 2.8.0 (2 high, 1 medium): HTTPS proxy TLS configuration could be ignored or overridden (CVE-2026-97687), and a server could exhaust memory or loop forever through chunked responses (CVE-2026-97689, CVE-2026-97688).
  - `soupsieve` 2.8.4 → 4.0 (2 high, 4 medium): denial of service in CSS selector compilation and matching. It is installed as a dependency of BeautifulSoup; this CLI searches with `find_all` and passes no CSS selectors, so it does not run the affected code.
  - `oauthlib` 3.3.1 → 4.0.1 (2 high, 2 medium): flaws in OAuth server-side endpoints. It is installed as a dependency of `atlassian-python-api`; this CLI authenticates with tokens and runs none of those endpoints.
  - `setuptools` 83.0.0 → 84.1.0 (low): a Windows path escape during legacy wheel installation. Build-time only, through PyInstaller.

No code changed. `soupsieve` and `oauthlib` are major-version bumps; the test suite, a PyInstaller build, and live export, search and page moves against Confluence Data Center 9.2.26 all pass on the new versions.

## v2.17.0 (2026-12-17)

### Added
- `wiki-move` moves a Confluence page: `--parent <id>` makes it the last child of another page, `--before <id>` / `--after <id>` place it beside a sibling (and under that sibling's parent). Before this the CLI could not move a page at all, which an agent reported as a gap. The page's children move with it. It uses the same `movepage.action` as the web UI's move dialog, so the page's version does not change.

That action answers HTTP 200 even when it refuses: with a JSON error list, or with its HTML "Not Permitted" page. `wiki-move` reads the answer for errors, waits for the server's move task, then re-reads the page and fails unless it sits under the expected parent. The output names the old and the new location, so a move can be undone.

Refused before anything is sent: an id that is not a page (comment ids look the same), a page moved relative to itself, and a target inside the page being moved. Also refused: a move that takes the page out from under an ancestor that restricts viewing, and a move into another space. Pages inherit view restrictions from their ancestors and permissions from their space, so either move can make the page and its children visible to more people; `--allow-exposure` moves anyway and warns.

Verified live on Confluence Data Center 9.2.26 within one space: all three positions, each refusal, and an unchanged version number. A target in another space is sent the same way but was not tested live. Cloud is untested.

## v2.16.1 (2026-11-13)

### Fixed
- The macOS release binary took 2.4s to print `--version`, and 8.8s on its first run; it now takes 0.5s, and 1.15s on its first run. CI built it with `actions/setup-python`'s Python, which ships ~60 standard-library extension modules as separate dylibs, and a onefile binary unpacks every one of them on each run. It now builds with uv's managed Python, which links them into libpython. Nothing changes for users except the speed.

### Removed
- The `atlassian-local-cli-macos-x86_64` asset. It was built on `macos-15`, an Apple Silicon runner, so it was an arm64 binary that never ran on an Intel Mac; no Intel user had a working binary to lose. Intel Macs install from source. The build now fails when a runner's architecture doesn't match the artifact name.

### Added
- MIT license (`LICENSE`, and `license` in `pyproject.toml`). The README notes that the release binaries bundle dependencies under their own licenses, including `html2text` (GPL-3.0-or-later).

## v2.16.0 (2026-11-13)

### Added
- `wiki-search` searches Confluence with CQL (`--cql`), filter flags (`--text`, `--title`, `--space`, `--type`, `--contributor`, `--modified-since`, `--parent`), or both, AND-combined the same way as `jira-search`. Before this the CLI had no search at all, so an agent needing one built a Confluence client itself on each attempt, and the weekly-report skill keeps its own CQL script for the same reason. Each hit carries the content id that `wiki-export` takes, its type, space key, last-modified date, URL, and an excerpt with the highlight markers and HTML entities removed. `--json` returns the same fields as a list.

`confluence.cql()` sends a single request, and this server returns at most 500 hits per page however many are asked for. `wiki-search` keeps paging on `start` until it reaches `--limit`, `totalSize`, or an empty page. When more matched than were shown, `Showing N of M` goes to stderr, keeping `--json` output parseable. Verified live: `--limit 600` returned 600 distinct pages where a single call stops at 500.

Filter values are quoted with `"` and `\` escaped. An `ORDER BY` at the end of `--cql` is moved after the filter flags; left inside the parentheses that combine them, it is a parse error. An `ORDER BY` inside a quoted string is left alone, and passing `--order-by` together with a raw `ORDER BY` is refused. With no `--order-by`, results keep Confluence's relevance ranking.

When Confluence can't parse a query, the library raises only "The query cannot be parsed". The server's actual reason (`Missing closing quote on string ... near field title`) is printed together with the CQL that was sent, so the query can be corrected without guessing.

## v2.15.0 (2026-09-17)

### Fixed
- Strikethrough wrapping an inline code span (``~~`old_tag`~~``) reached Confluence as literal tildes. `_sub_outside_code()` substitutes each non-code segment separately, so the pair straddling a code region left neither half with a partner. In a table it was worse than cosmetic: the orphaned delimiters then paired with the next cell's, swallowing the ` | ` separator into `<s>` and emitting a tag that opened in one `<td>` and closed in the next. Strikethrough now substitutes through `_sub_masking_code()`, which masks code regions and matches across them.
- Export dropped the space before a code span or link inside emphasis, so `<s>tags to <code>x</code></s>` came back as ``~~tags to`x`~~`` with the words joined. The loss is html2text's, upstream of this tool, and it only fires inside emphasis — which is why it stayed invisible until a page struck or italicised a run containing code. `_protect_space_before_inline()` stands a sentinel in for that space and `postprocess_export_md()` restores it.

Both were reported together from one live page, as a single strikethrough problem. They are independent: the second fires for `**bold**` and `_italic_` just as readily, so avoiding strikethrough would not have prevented it.

The space guard applies only where the space *ends a text run* inside emphasis. Where it follows a closing tag instead — `<strong>TLS:</strong> <code>x</code>`, or the lone space between `</em>` and `<code>` inside a `<strong>` — html2text emits a space of its own and protecting that one too produced ``**TLS:**  `x` ``. Diffing a real 50KB page before and after caught that regression; the narrowed guard re-exports the same page with zero changes.

Note that the corruption is persistent once written: a page exported, edited and updated before this release has the joined words in its stored HTML, with no space left to recover. That is verifiable on a page whose storage now reads `<strong>Only the<code>clinical_data</code>`.

### Known issues
- An odd number of `~~` sequences in a single table row still pairs across cells, emitting `<td>unpaired <s></td><td>a </s> b</td>`. Unchanged by this release. Forbidding `~~` from spanning an unescaped `|` would fix it but would break `~~a | b~~` in ordinary prose, so it is left for a separate decision.
- Nested same-tag emphasis (`<strong>` inside `<strong>`) exports as `**to**x** end**`, which is ambiguous markdown. Independent of the space handling above.

## v2.14.0 (2026-09-16)

### Added
- `wiki-attach PAGE FILE [FILE...]` attaches local files to a page — any file type, without touching the page body. Until now the only way to attach anything was to reference an image from markdown and run `wiki-update`.
- `wiki-attachment-delete PAGE NAME --yes` (or `--id`) removes an attachment. `--yes` is required and checked before the client is built, matching `wiki-delete` and `wiki-comment-delete`. It prints the attachment — name, size, version — after the delete succeeds, so the output cannot claim to have removed something the server rejected.

`attach_file` upserts on filename: uploading `report.pdf` to a page that already has one replaces it with a new version, silently. `wiki-attach` therefore lists the page's attachments first and refuses a colliding name unless `--replace` is passed, naming every collision at once rather than failing on the first. With `--replace` it reports what it superseded (`Replaced report.pdf (v2 -> v3)`), taking the version from that same listing rather than a second lookup.

Two FILEs that would land on the same attachment name are refused as well — the collision map is built once, before the first upload, so a name repeated within a single run would version-bump past `--replace` and leave only the last file on the page.

Local paths are stat'd, and `--name` is rejected with more than one FILE, before the client is built. The uploads themselves are sequential and cannot be made transactional against this API, so a path validated per-file would leave the page holding a partial set; the `Uploaded`/`Replaced` line printed per file is what records which ones landed if a later upload fails.

Attachments are typed with `mimetypes` from the name they are stored under. `atlassian-python-api` maps only 8 extensions — all images or Office formats — so live testing against a sandbox page showed `.csv` and `.sql` uploads stored as `application/binary`, which Confluence serves as an opaque download with no preview. `mimetypes` agrees with the library on all 8, and an unguessable extension defers to it, so nothing that worked before changes.

`--name` attaches a single file under a different name, and the collision check runs against that name — checking the local filename would let `--name` overwrite an existing attachment without the guard firing. `--comment` sets the version comment Confluence records with the upload.

## v2.13.0 (2026-09-16)

### Added
- `jira-comment-update ISSUE COMMENT_ID` replaces a comment body (`--body` / `--body-file -`, same input handling as `jira-comment`). It prints the body it replaced: Jira shows only the new text once an edit lands, so that output is the only remaining copy of the old one. `--no-notify` sets the edit endpoint's `notifyUsers=false` — the library defaults it to true, so fixing a typo would otherwise email every watcher.
- `jira-comment-delete ISSUE COMMENT_ID --yes` deletes a comment, printing it first. `--yes` is required and checked before the client is built, matching `jira-delete` and `wiki-comment-delete`. The request is a raw `DELETE` on `{resource_url}/issue/{key}/comment/{id}` because `atlassian-python-api` has no delete-comment method.

Both commands read the comment through `issue_get_comment` before writing and echo it after the write succeeds. Live testing showed `issue_get_comment` *raises* on an id that is not on the issue rather than returning empty, so the lookup is wrapped: a wrong id now prints `cannot read comment <id> on <key>: <server message>` instead of a traceback. Echoing after the write means a rejected edit or delete cannot print a body it claims to have replaced or removed.

## v2.12.2 (2026-09-07)

### Fixed
- `.env.example` documents every key `load_config()` reads. `WIKI_AUTH` had been undocumented since v2.10.0, and `JIRA_EPIC_NAME_FIELD` / `JIRA_EPIC_LINK_FIELD` since they were introduced — all three settable, none discoverable from the file users copy when setting up a context.

### Added
- A consistency check tying `load_config()`'s env keys to `.env.example`, so a new setting cannot ship undocumented. It found the two epic-field keys immediately; only `WIKI_AUTH` was known when it was written. It reports key names rather than file contents, and is paired with a check that its own key-extraction regex actually matches something — a parse that silently found nothing would make the real assertion pass vacuously.

## v2.12.1 (2026-09-07)

### Fixed
- `{status:…}`, `{jira:…}` and `{date:…}` were rewritten into macros even inside code, so a page documenting this tool's own syntax could not show its markers literally. All three now run through the same code-region guard v2.12.0 added for `~~`. The guard itself was weaker than the mention regex beside it — it matched only single-backtick spans, missing ``` ``a `b` c`` ``` — so both now share one definition of what counts as code and cannot drift apart.
- `make wiki-raw` ignored `CONTEXT=<name>`. Its recipe called `uv run atlassian-local-cli` directly instead of `$(CLI)`, so it always used the active context while every other target honoured the override — meaning `make wiki-raw PAGE=… CONTEXT=cloud` silently queried the wrong instance.
- `wiki-delete` and `jira-delete` built their API client *before* checking `--yes`, so on a context with no token they reported `WIKI_TOKEN is not set` instead of the real problem. Both now refuse first and authenticate second, matching `wiki-comment-delete`.
- `context show` printed neither `WIKI_AUTH` nor `JIRA_AUTH`, omitting the two keys most worth seeing from the one command whose job is showing resolved config. Both now appear when set.
- `.PHONY` was missing `wiki-raw`, `wiki-delete` and `context-add`.

### Added
- `tests/test_project_consistency.py` — asserts every subcommand has a make target and appears in both README and CLAUDE.md, every make target is `.PHONY`, every recipe honours `CONTEXT=`, `.DS_Store` is ignored, and the CHANGELOG documents the version in `pyproject.toml`. Each of these caught a real inconsistency when written; they exist so the next subcommand can't be added without its target and docs.
- `.DS_Store` added to `.gitignore`; it had been surfacing in every `git status`.
- `jira-create` and `jira-link-epic` added to the CLAUDE.md command list, which had never listed them.

### Notes
- `.env.example` still needs a `WIKI_AUTH` line alongside `JIRA_AUTH`; that path is covered by a local permission rule and could not be edited here.

## v2.12.0 (2026-09-07)

### Fixed
- Text formatting no longer degrades on round trip. Verified against both a Server and a Cloud instance by posting every variant as storage, exporting, re-uploading the export and diffing: previously four of the nine formats were lost or corrupted, now all nine survive.
  - **Underline was silently turned into italic.** html2text folds `<u>` into its emphasis handling, so `<u>text</u>` exported as `_text_` and re-uploaded as `<em>`. Not a visible loss in review — the page just quietly changed meaning. `<u>`, `<ins>`, `<sup>` and `<sub>` are now shielded behind sentinels during html2text and restored as inline HTML, which markdown renderers display natively so the exported file still previews correctly.
  - **Superscript and subscript were dropped**, keeping their text: `x<sup>2</sup>` became `x2` and `H<sub>2</sub>O` became `H2O`.
  - **Strikethrough was asymmetric, which actively corrupted pages.** Export emitted `~~x~~` for `<s>`/`<del>`/`<strike>`, but Python-Markdown has no strikethrough syntax and nothing handled it on upload, so exporting a page and pushing it straight back replaced the formatting with literal tildes. `~~x~~` now converts to `<s>`, skipping fenced blocks and inline code spans so `` `~~x~~` `` stays literal.
  - **The Confluence editor's styled-span forms were dropped entirely.** `<span style="text-decoration: line-through">` and its underline counterpart carry no tag html2text understands, so both the formatting and the tag vanished, leaving bare text. They are now normalised to `<s>`/`<u>` before conversion.
  - Bold, italic, bold+italic, inline code and links were already correct; they have regression tests now, and they passed before the change, which is what makes them guards.

### Notes
- Only the strikethrough substitution is guarded against code spans. The pre-existing `{status:…}`, `{jira:…}` and `{date:…}` substitutions also run before the markdown parser and are still rewritten inside backticks; that is unchanged behaviour, not something this release introduces.

## v2.11.0 (2026-09-06)

### Added
- `wiki-export --attachments` (requires `-o`) rewrites the exported markdown's image links from server URLs to bare filenames and downloads exactly those files next to the markdown, so `wiki-export` → edit → `wiki-update` round-trips images instead of losing them. Without the flag, export output is byte-identical to before.
  - Rewriting and downloading are deliberately coupled. `rewrite_local_images()` leaves a src alone when the file is missing, so rewriting without fetching would upload a relative `<img>` that Confluence cannot resolve — replacing a working absolute URL with a broken image. `--attachments` therefore errors when `-o` is absent, since stdout has no directory to download into.
  - Images are matched by the `/download/attachments/` or `/download/thumbnails/` marker in the URL path, not by pairing `<img>` order against storage `<ri:attachment>` elements. `export_view` renders emoticons as `<img>` too, and one interleaved emoticon would shift every later pairing. The marker also covers Cloud's `/wiki/download/...` prefix.
  - A file the page references but does not own — a cross-page `ri:page` reference — is named on stderr rather than skipped silently.

### Fixed
- `wiki-raw --format export` crashed with `KeyError: 'export'`. The argparse choice was `export` while the body key is `export_view`, so the documented flag never worked; only `--format both` did, because it reads the dict's own keys.
- `wiki-update` and `wiki-create` now warn when a relative `<img src>` has no file on disk. Previously they uploaded the unresolvable tag in silence, and the broken image only showed up on the page afterwards.

### Changed
- GitHub Actions bumped off the deprecated Node 20 runtime: `checkout` v4→v7, `setup-python` v5→v7, `upload-artifact` v4→v7, `download-artifact` v4→v8, `setup-uv` v6→v10.0.1 (pinned exactly: that action publishes no moving major tag past v7, so `@v10` does not resolve), `action-gh-release` v2→v3. The `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24` workaround is removed with them, since it existed only to paper over that deprecation.

## v2.10.0 (2026-09-04)

### Added
- Confluence page comments: `wiki-comments <page_id>` lists them, `wiki-comment <page_id> --body/--body-file` adds one, `wiki-comment-delete <comment_id> --yes` removes one. Only Jira had comment support before; reading or answering a comment on a wiki page meant opening the browser. Mirrors `jira-comment`/`jira-comments`, including the `--body`/`--body-file` pair with `-` for stdin and `--json` on the listing. Three `make` targets added.
- Comment bodies are markdown in both directions. On add, the body goes through `md_to_confluence_html()` — the same converter `wiki-update` uses — because `add_comment()` posts its argument as `body.storage`, so raw markdown would land on the page as literal `**` and `- `. On list, the body is converted back through html2text.
- `--location footer|inline|resolved` narrows the listing (default: all locations); replies are indented under their parent by `ancestors` depth.

### Fixed
- `create_confluence()` now picks its auth mode the way `create_jira()` has since v2.8.0. It chose basic vs Bearer purely on whether `WIKI_USERNAME` was set, with no notion of Cloud: a Cloud context that omitted the key sent `Authorization: Bearer`, which the site rejects with a 403, surfacing as a bare `HTTPError` that named nothing. A `*.atlassian.net` host now selects basic auth on its own and, when `WIKI_USERNAME` is missing, fails with a message naming the key and the file to put it in. Verified against a live Cloud site: Bearer returns 403 there, basic returns 200.
  - A Server/DC username still selects basic auth, unlike the Jira rule which ignores `JIRA_USERNAME` entirely. Confluence has always chosen its auth that way, so existing Server configs keep working; the URL check only adds the Cloud case. The three tests covering those Server paths passed before the change, which is what makes them regression guards.
  - New `WIKI_AUTH=basic|bearer` overrides the detection, mirroring `JIRA_AUTH` — for Cloud on a custom domain, or to opt an `atlassian.net` host out.
- Page URLs are built from the client's base URL instead of `WIKI_URL`. Atlassian **Cloud** serves Confluence under `/wiki`, which the library's `Confluence` constructor appends but `WIKI_URL` never carries — so every URL the tool printed on Cloud was missing that segment and 404'd: the `url:` line in exported frontmatter and the link `wiki-create` prints. Verified against Cloud and Server; both now resolve (302), and the Server form is byte-identical to before.
- Listing reads the *rendered* comment body (`body.export_view`, falling back to `body.view` then `body.storage`) rather than storage format. In storage format a code block is an `ac:structured-macro`, and html2text reduces it to the bare language name while dropping the CDATA payload — a SQL block listed as just `sql`, with the query gone. Caught by testing against a real comment rather than a mock; `--json` still returns the full payload including `body.storage`.

### Changed
- `_resolve_body()` moved out of `jira_extras.py` into a new `text_input.py` as `resolve_body()`, so `wiki-comment` can share the `--body`/`--body-file`/stdin handling without a wiki module importing from a Jira one. Behavior unchanged.

### Notes
- `wiki-comment-delete` requires `--yes` and first fetches the id to confirm it is a comment. `remove_content` will delete a page just as happily, and comment and page ids are indistinguishable by eye.
- No `--reply-to`: `add_comment()` hardcodes `container` and sends no `ancestors`, so replying needs a hand-rolled POST. That payload was confirmed working against Server while verifying reply indentation, so the option is available if it's wanted later.

## v2.9.0 (2026-09-04)

### Added
- `wiki-attachments <page_id>` — list a Confluence page's attachments (name, size, media type, version, date), or download them with `-o <dir>`. Attachments could only ever move *up* before this: `wiki-update`/`wiki-create` upload local images referenced from the markdown, but nothing could read a page's existing files back, so pulling an incident page's 16 query dumps meant clicking through the browser one at a time. `--match <glob>` filters by filename for both listing and download, `--json` emits the listing for scripting.
  - Pages through `get_attachments_from_content` 50 at a time rather than calling the library's `download_attachments_from_page`, which never pages past the first response and so silently drops attachment 51 onward. Going direct also gets listing, glob filtering and filename handling out of the same code path.
  - Attachment titles are server-supplied and land in an `open()` path, so each one is basenamed and stripped of `<>:"/\|?*` and control characters before use; titles colliding after sanitization get a ` (1)` suffix instead of overwriting each other, and any destination whose resolved path leaves the target directory (a pre-existing symlink, say) is skipped with a warning rather than followed.
  - Existing files are overwritten with no `--force` gate: an attachment can be updated in place on the page, and a skip-by-default would make the common case — re-pull the current version — silently do nothing.

## v2.8.0 (2026-09-01)

### Added
- `context add <name>` — create a context without hand-writing `contexts/<name>.env`. Previously `context list|current|use|unset|show` could all read contexts but nothing could create one, so adding a second account meant knowing the file layout and the exact env-var names. Prompts for any value not passed as a flag, reading tokens through `getpass` so they never reach shell history or `ps`; prompting is TTY-gated, so scripted use (`--jira-url ... --jira-token ...`) works and omitted values fall back to defaults instead of blocking. Writes `0600` files into a `0700` `contexts/` dir, refuses to clobber an existing context without `--force`, and validates the name against `^[A-Za-z0-9][A-Za-z0-9._-]*$` so it can't escape `CONTEXTS_DIR` via `../`. Does not switch the active context — it prints the `context use` next step instead. `make context-add NAME=<name>` target added.
- Atlassian **Cloud** support for Jira. `create_jira()` previously always sent `Authorization: Bearer <token>`, which Cloud rejects with a 401 — Cloud wants the account email plus an API token over basic auth. Auth mode is now chosen by URL: hosts under `*.atlassian.net` use basic auth with the new `JIRA_USERNAME` key, everything else keeps the Bearer/PAT path for Server/Data Center. `JIRA_AUTH=basic|bearer` overrides the detection, for Cloud on a custom domain. A Cloud context that omits `JIRA_USERNAME` now fails with a message naming the missing key instead of a bare `HTTPError` traceback.
  - Detection is keyed on the URL rather than on `JIRA_USERNAME` being present: `JIRA_USERNAME` was read by nothing before this release, so existing Server/DC context files carry stray username lines. Switching on the username flipped those working PAT configs to basic auth and 401'd them — caught in testing against a real Server instance.
- `jira-me` prints `displayName <emailAddress>` when the instance provides them. Cloud's `myself()` returns no `name` field, so the old `name → accountId → key` fallback printed an opaque account UUID.

### Fixed
- `context add` warns when a key it just wrote is also exported in the shell. Shell env wins over file values in `load_config()`, so a `JIRA_TOKEN` in your profile silently defeats every context you create — it surfaced only as a confusing auth failure much later.

## v2.7.0 (2026-08-14)

### Added
- `wiki-delete <page_id> --yes [--cascade]` — delete a Confluence page (moves it to trash; `--cascade` also deletes child pages). Previously there was no way to remove a page short of dropping to the underlying `atlassian-python-api` library directly — only `jira-delete` existed for Jira issues. Mirrors `jira-delete`'s `--yes`-required confirmation pattern. `make wiki-delete PAGE=<id> YES=1` target added alongside it.

## v2.6.0 (2026-08-14)

### Fixed
- `wiki-update` no longer corrupts (or outright fails to upload) a page containing a tag-like placeholder in prose, e.g. literal text `<table>` used as an example ("add `<table>` to BigQuery") outside a code span. Python-Markdown's raw-HTML passthrough treated it as a genuine unclosed tag, so everything parsed after it was nested inside that element — Confluence then rejected the upload with `Error parsing xhtml: Unexpected close tag ...; expected </table>`, and even a byte-for-byte unmodified re-upload of an affected page failed the same way. Added `_escape_unmatched_tags()`: a lightweight per-tag-name stack match over the HTML already produced by `md_lib.markdown()` (including the nested calls that render panel/expand/page-property bodies), escaping only tokens with no matching open/close partner anywhere in the document. Runs after markdown parsing rather than on the raw source, so real code (fenced/inline/indented) — already HTML-escaped by the parser itself — and genuine autolinks need no special-casing, and well-formed raw HTML this module relies on elsewhere (`<iframe>`, `<br>`, `ac:*`/`ri:*` macro XML) is left untouched regardless of tag name, since a matched pair is never flagged. 5 regression tests.
- `@@TOKEN@@`-style double-`@` template placeholders (e.g. dbt's `@@DEST_DATASET@@`, meant to be swapped per-environment and left otherwise untouched) were silently rewritten into a Confluence user-link for a nonexistent user. The `@mention` regex's negative lookbehind excluded a preceding quote or word character but not `@` itself, so the second `@` of the pair read as a bare mention (`@DEST_DATASET`). This one doesn't fail loudly — it was only caught by inspecting a real page after fixing the bug above, since every prior upload of that page had crashed before reaching this code path. Added `@` to the lookbehind exclusion. 1 regression test.

## v2.5.0 (2026-08-12)

### Added
- `--version` / `-v` — prints the installed version (e.g. `atlassian-local-cli 2.4.1`); previously there was no way to check which build was installed. Reads the version from installed package metadata (`importlib.metadata`) rather than a hardcoded string, so it can't drift from `pyproject.toml`.

### Fixed
- Removed two stale, gitignored `.egg-info` directories left over at the repo root from a pre-rename build (`wiki_to_md.egg-info`, and an `atlassian_local_cli.egg-info` pinned at `0.3.0`). Because `importlib.metadata` scans `sys.path` — which includes the current directory — running `uv run atlassian-local-cli` from the repo root resolved the wrong, ancient version instead of the one actually installed in the venv. This is also why `--version` is only being added now: there was no reliable metadata to read until this was cleaned up.
- PyInstaller builds (`make build` and the release CI in `.github/workflows/build.yml`) now pass `--copy-metadata atlassian-local-cli`. Without it, the frozen binary has no package metadata at all, so `importlib.metadata.version(...)` would raise `PackageNotFoundError` — crashing not just `--version` but every command, since the version is resolved once at parser construction. CI's binary smoke-test now also runs `--version` to catch this class of regression.

## v2.4.1 (2026-08-12)

### Fixed
- `wiki-export` no longer word-wraps long table-cell text across multiple physical lines. The page-body `html2text.HTML2Text()` instance in `wiki.py` never set `body_width`, so it kept the library default (78 cols); html2text's own "don't wrap table rows" heuristic looks for a space *before* the pipe, but its generated rows are `cell1| cell2` (no leading space), so it never actually exempted its own table syntax from wrapping. A long cell would spread across several lines, with only the true row end carrying html2text's row-terminating two-space marker — indistinguishable from a `<br>`-induced mid-cell break in one direction, and from a table-final row (which loses that marker at end-of-document) in the other. Set `h.body_width = 0`, matching the precedent already used for Page Properties cells in `converters.py`. Adds a regression test asserting a long cell's full text stays on the row's single line.

## v2.4.0 (2026-07-28)

### Fixed
- `wiki-export` no longer **hangs forever** on pages containing a self-closing macro (`<ac:structured-macro ... />` — e.g. the `children` / page-tree macro used on index pages). `_find_top_level_macros` scanned for a closing tag that such an element never has; on failing to find one it broke out of the inner scan **without advancing the outer cursor**, so the next iteration re-found the same offset and looped indefinitely. It hung both when the self-closing macro was top-level and when it was nested inside a paired macro (an unbalanced depth counter left the outer element unterminated). Rewritten as a single forward pass over open/close/self-closing tokens, which cannot loop by construction and no longer mis-pairs a self-closing macro with a later element's closing tag. Adds 6 regression tests, each guarded by an alarm so a regression fails loudly instead of wedging the suite.

### Added
- `wiki-raw <page_id>` — dump a page's unconverted HTML, for diagnosing exports that fail, hang or lose content. `--format storage|export|both` (default `storage`), `--macros` to list the page's top-level macros and flag which are self-closing, `-o` to write to a file. Because it skips the converter entirely, it still works on pages the exporter cannot process.

## v2.3.2 (2026-07-15)

### Fixed
- `wiki-export` → `wiki-update` no longer corrupts (or destroys) a table that has an **empty leading or trailing cell** — e.g. a comparison table with an empty top-left corner and headers across the top. `html2text` renders an empty edge cell as a bare edge pipe, which GFM treats as an optional delimiter: the cell collapses and the row ends up with fewer columns than the `---|---` separator. Python-Markdown then refuses to parse the block as a table at all and re-emits it as a `<p>` full of `<br/>`s, so the table is lost on round-trip. Empty cells are now filled with a sentinel before `html2text` (`_fill_empty_table_cells`, at the end of `preprocess_export_html`) and stripped afterwards, re-emitting each affected row with explicit edge pipes so empty cells survive GFM re-parsing (`_restore_empty_table_cells` in `postprocess_export_md`). Only pages that actually contain an empty cell are touched — all other output is byte-identical. Adds 4 regression tests.

## v2.3.1 (2026-07-06)

### Fixed
- `wiki-export` → `wiki-update` no longer corrupts tables whose cells contain block-level content (headings, lists, multiple paragraphs, non-inline macros). Such cells render across multiple lines through `html2text`, producing GFM-invalid markdown that Python-Markdown then re-parses lossily — leaking cell content out of the table as sibling `<h4>`/`<p>` elements and destroying the table on round-trip. Unsafe tables are now preserved **verbatim** in storage format via the passthrough footer: on export each is matched to its storage-format `<table>` by document order (report/page-property tables are removed first, so the remainder correspond 1:1) and swapped for a passthrough placeholder; if the export-view and storage table counts don't line up, it refuses to substitute and leaves every table unconverted. Simple, inline-only tables continue to convert to editable Markdown unchanged (a lone inline status lozenge stays safe/editable). Adds `extract_unsafe_tables`, `_cell_is_unsafe`, and `_find_top_level_tables` in `converters.py`, wired into `wiki_export`; 8 regression tests.

## v2.2.0 (2026-06-01)

### Fixed
- `jira-transition` no longer crashes on every transition against this Jira instance. The command resolved the transition itself, then called the library's `issue_transition()` (an alias for `set_issue_status()`), which re-interprets its argument as a *status name* and re-resolves it via `get_transition_id_to_status_name()` — that calls `.lower()` on the value and raised `AttributeError: 'int' object has no attribute 'lower'`, because `get_issue_transitions()` returns transition ids as ints. It now posts the already-resolved id directly via `set_issue_status_by_transition_id`.
- Transition-by-id (e.g. `jira-transition KEY 41`) now matches against the real instance. Matching compared `t["id"] == args.status` (int vs str, always false since the library returns int ids); it now compares as strings.

### Added
- `jira-transition --resolution "Won't Do"` sets a resolution as part of the transition (e.g. to close an issue as Won't Do). The name is validated case-insensitively against `get_all_resolutions()` — a typo gives a clear error listing the valid resolutions — and is posted as a `fields.resolution` payload. Only works on transitions whose workflow screen includes the resolution field; otherwise Jira rejects it with a 400. New `RESOLUTION=` passthrough on the `jira-transition` Make target.

## v2.1.1 (2026-06-01)

### Fixed
- `@mention` conversion on upload (`md_to_confluence_html`) no longer fires inside code. Inline code spans and fenced code blocks are now left verbatim, so references like `` `@modelcontextprotocol/sdk` `` (an npm scope) or `` `@kind path-problem` `` (CodeQL metadata) no longer get rewritten into `<ac:link><ri:user .../></ac:link>`, which Confluence rendered as literal escaped markup on the page. Scoped-package refs (`@scope/pkg`) outside code are also no longer treated as mentions. Genuine prose mentions (`@jdoe`) are unaffected. Adds 3 regression tests.

## v2.1.0 (2026-05-21)

### Added
- Multi-account context support (kubectl-style). Config resolves from `--context <name>` → `current-context` file → `default` (`.env`), with named contexts stored under `contexts/<name>.env`. New `context` subcommands: `list`, `current`, `use <name>`, `unset`, `show [name]`. Every Make target accepts `CONTEXT=<name>`. Shell env vars still override file values.

## v2.0.0 (2026-05-13)

### Added
- `jira-update` — patch individual attributes on an existing issue: `--summary`, `--description`/`--description-file`, `--priority`, `--assignee` (use `none` to unassign), `--type`, `--epic` (`none` to unlink), `--label` (replace), `--add-label`/`--remove-label` (mutate), and `--field key=value` for arbitrary custom fields (value parsed as JSON when possible).
- New commands inspired by [ankitpokhrel/jira-cli](https://github.com/ankitpokhrel/jira-cli):
  - `jira-me` — print the current Jira user.
  - `jira-open` — open the issue in a browser (or `--print-url` only).
  - `jira-search` — rich JQL search with raw `--jql` and/or builder flags (`--assignee me|none`, `--reporter`, `--priority`, `--label`, `--status`/`--status-name`, `--type`, `--project`), plus `--order-by`/`--reverse`/`--limit` and `--json`/`--csv` output.
  - `jira-comment` / `jira-comments` — add a comment (inline, file, or stdin) and list comments on an issue.
  - `jira-link` / `jira-unlink` / `jira-link-types` — generic issue links (`Blocks`, `Relates`, `Duplicates`, ...).
  - `jira-worklog` — log work with Jira-style time syntax (`"1w 2d 3h 30m"`; `1w=5d, 1d=8h`; bare integer = minutes).
  - `jira-sprints` / `jira-sprint-add` / `jira-sprint-issues` — list board sprints, add issues to a sprint, list issues in a sprint.
  - `jira-clone` — clone an issue with optional `--summary` override and repeatable `--replace find:replace` on summary/description.
  - `jira-delete` — delete an issue; requires `--yes`, optional `--cascade` for sub-tasks.
  - `jira-epics` / `jira-epic-issues` — list epics (filterable by project/status) and list a given epic's children (Agile API with JQL fallback on the Epic Link field).
- Make targets for every new command.
- 194 tests with 100% coverage.

### Fixed
- `jira-link-epic` no longer double-wraps the request body in `{"fields": ...}` — `atlassian-python-api`'s `issue_update` already wraps for you, so the prior call was sending a malformed payload.

### Changed
- Dependency bumps: `requests` 2.34.1, `urllib3` 2.7.0, `pytest` 9.0.3, `pytest-cov` 7.1.0, `coverage` 7.14.0, `idna` 3.15, `packaging` 26.2, `certifi` 2026.4.22, `pyinstaller` 6.20.0, `pygments` 2.20.0.

## v1.4.0 (2026-04-09)

### Added
- Local image upload: `![alt](./pic.png)` in markdown uploads the file as a page attachment and rewrites to `<ac:image><ri:attachment ri:filename="pic.png"/></ac:image>`. External URLs (`http://`, `https://`, `data:`) are left untouched. Paths resolve relative to the input markdown file.
- `[TOC]` marker converts to/from the Confluence `toc` macro on upload and export.
- `<iframe>...</iframe>` tags in markdown are wrapped in the Confluence `html` macro on upload.
- Markdown footnotes (`[^1]`) now render via the `footnotes` extension on upload.
- 137 tests with 100% coverage

### Fixed
- Code blocks containing `]]>` no longer produce invalid storage XML — the sequence is now escaped by splitting and reopening the CDATA section.

## v1.3.1 (2026-04-01)

### Fixed
- Expand sections no longer get captured inside adjacent panels — expand preprocessing now runs before panel preprocessing

## v1.3.0 (2026-04-01)

### Added
- Expand/collapse section support: `<details><summary>Title</summary>` syntax converts to/from Confluence `expand` macro
- 123 tests with 100% coverage

## v1.2.0 (2026-03-31)

### Added
- Epic support: `jira-create --type Epic` auto-sets the Epic Name field
- `--epic PROJ-100` flag on `jira-create` to link new issues to an Epic
- `jira-link-epic` command to assign existing issues to an Epic (supports multiple issues)
- Auto-detection of Epic custom field IDs from Jira API, with env var overrides (`JIRA_EPIC_NAME_FIELD`, `JIRA_EPIC_LINK_FIELD`)
- 119 tests with 100% coverage

## v1.1.0 (2026-03-31)

### Added
- `jira-create` command to create Jira issues from the CLI
- Multiline description support via `--description-file` (reads from file or stdin with `-`)
- `--description` and `--description-file` are mutually exclusive
- Optional `--priority` and `--assignee` flags
- `make jira-create` target
- 110 tests with 100% coverage

## v1.0.1 (2026-03-23)

### Fixed
- Panel blocks no longer produce invalid XHTML — conversion now happens after markdown parsing to avoid `<p>` wrapping `<ac:structured-macro>` elements
- Multi-paragraph panels now work correctly (blank `>` lines are preserved)

## v1.0.0 (2026-03-23)

### Added
- Passthrough preservation for unknown Confluence macros (details, expand, anchor, toc, etc.)
- Unknown macros are extracted from storage XML and stored as HTML comments in the markdown footer
- On import, passthrough blocks are restored as raw XML into Confluence storage format
- Stack-based XML parser handles nested macros correctly
- `beautifulsoup4` added as explicit dependency
- 103 tests with 100% coverage

## v0.9.0 (2026-03-23)

### Added
- Jira issue embed support: `{jira:PROJ-123}` syntax converts to/from Confluence Jira issue macro
- Generic panel support: `> {panel:panel|Title}` for Confluence styled panels

### Fixed
- Task lists inside table cells no longer break XHTML upload; rendered as compact inline format `[x] Done; [ ] Open`

## v0.8.0 (2026-03-23)

### Added
- Jira issue embed support: `{jira:PROJ-123}` syntax converts to/from Confluence Jira issue macro
- Generic panel support: `> {panel:panel|Title}` for Confluence styled panels (in addition to info/note/warning/tip)
- 90 tests with 100% coverage

## v0.7.0 (2026-03-23)

### Added
- Info/note/warning/tip panel support: `> {panel:info|Title}` blockquote syntax converts to/from Confluence `ac:structured-macro` panels
- All 4 panel types: `info`, `note`, `warning`, `tip`
- 85 tests with 100% coverage

## v0.6.0 (2026-03-23)

### Added
- Task list support: `- [x]` / `- [ ]` markdown checkboxes convert to/from Confluence `ac:task-list`
- Date support: `{date:YYYY-MM-DD}` syntax converts to/from Confluence `<time>` elements
- 76 tests with 100% coverage

## v0.5.1 (2026-03-20)

### Fixed
- Colspan row regex now handles empty cells before the marker when tables lack a leading pipe delimiter

## v0.5.0 (2026-03-20)

### Added
- Colspan support for table section headers: `|| SECTION HEADER ||` syntax spans all columns automatically
- Column count auto-detected from the table's header row

### Fixed
- Section headers like "BEFORE THE MIGRATION" no longer produce empty cells when uploaded to Confluence

## v0.4.0 (2026-03-20)

### Added
- Status badges support: `{status:DONE|green}` syntax in markdown, converts to/from Confluence `ac:structured-macro` status lozenges (green, red, blue, yellow, grey)
- User mentions support: `@username` syntax in markdown, converts to/from Confluence `ac:link` user references
- Full test suite with pytest (61 tests, 100% coverage)
- `make test` and `make test-cov` targets

### Changed
- Refactored from single-file `main.py` into `src/atlassian_local_cli/` package with modules: `config`, `clients`, `converters`, `wiki`, `jira_commands`, `cli`
- `Config` is now a frozen dataclass with lazy loading/caching (testable without side effects)
- Switched build system from setuptools to hatchling (src layout)
- `main.py` is now a backward-compat shim for PyInstaller

## v0.3.0 (2026-03-20)

### Added
- YAML frontmatter on wiki export with page metadata (page_id, space, version, author, created/updated dates, url)
- `jira-my-tasks` filters: `--status` (open/closed/all), `--status-name`, `--type`, `--project`
- `jira-my-tasks` command with `--json` output for integrations and table format for terminal
- `jira-transition` command to move issues between statuses
- `make build` and `make clean` targets for standalone binary builds via PyInstaller
- GitHub Actions CI for automated binary builds (macOS arm64, macOS x86_64, Linux x86_64)

### Changed
- Switched from raw `requests` to `atlassian-python-api` for Confluence and Jira API calls
- `--status open` now filters by `statusCategory != "Done"` instead of `resolution = Unresolved`
- Jira auth always uses Bearer token (PATs don't work with basic auth)

### Fixed
- Code blocks now render correctly in Confluence using `ac:structured-macro` instead of plain `<pre><code>`
- Frontmatter and title heading are properly stripped before uploading to avoid duplicates

## v0.2.0 (2026-03-20)

### Added
- `wiki-export` command to export Confluence pages to Markdown
- `wiki-update` command to update a Confluence page from a Markdown file
- `wiki-create` command to create new Confluence pages
- `jira-get` command to display Jira issue details
- Configuration via `~/.config/atlassian-local-cli/.env`

## v0.1.0 (2026-03-20)

- Initial prototype with basic Confluence page export
