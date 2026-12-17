.PHONY: setup build clean test test-cov wiki-export wiki-attachments wiki-attach wiki-attachment-delete wiki-search wiki-comments wiki-comment wiki-comment-delete wiki-raw wiki-update wiki-create wiki-move wiki-delete jira-create jira-link-epic jira-get jira-my-tasks jira-transition jira-update jira-me jira-open jira-search jira-comment jira-comments jira-comment-update jira-comment-delete jira-link jira-unlink jira-link-types jira-worklog jira-sprints jira-sprint-add jira-sprint-issues jira-clone jira-delete jira-epics jira-epic-issues context-add context-list context-current context-use context-unset context-show

# All atlassian-local-cli invocations. Pass CONTEXT=<name> on any target
# to override the active context just for that command.
CLI = uv run atlassian-local-cli $(if $(CONTEXT),--context $(CONTEXT))

setup: ## Install dependencies and create venv
	uv sync

build: ## Build standalone binary into dist/
	uv run pyinstaller --onefile --name atlassian-local-cli --copy-metadata atlassian-local-cli main.py

clean: ## Remove build artifacts
	rm -rf build dist *.spec htmlcov .coverage

test: ## Run tests
	uv run pytest

test-cov: ## Run tests with coverage report
	uv run pytest --cov=atlassian_local_cli --cov-report=term-missing --cov-report=html

wiki-export: ## Export a wiki page. Usage: make wiki-export PAGE=<page_id> [OUTPUT=<file.md>] [ATTACHMENTS=1]
	@if [ -z "$(PAGE)" ]; then echo "Error: PAGE is required."; exit 1; fi
	$(CLI) wiki-export $(PAGE) $(if $(OUTPUT),-o $(OUTPUT)) $(if $(ATTACHMENTS),--attachments)

wiki-raw: ## Dump a wiki page's raw HTML. Usage: make wiki-raw PAGE=<page_id> [FORMAT=storage|export|both] [MACROS=1] [OUTPUT=<file>]
	@$(CLI) wiki-raw $(PAGE) $(if $(FORMAT),--format $(FORMAT),) $(if $(MACROS),--macros,) $(if $(OUTPUT),-o $(OUTPUT),)

wiki-attachments: ## List or download a wiki page's attachments. Usage: make wiki-attachments PAGE=<page_id> [OUTPUT=<dir>] [MATCH=<glob>] [JSON=1]
	@if [ -z "$(PAGE)" ]; then echo "Error: PAGE is required."; exit 1; fi
	$(CLI) wiki-attachments $(PAGE) $(if $(OUTPUT),-o $(OUTPUT)) $(if $(MATCH),--match '$(MATCH)') $(if $(JSON),--json)

wiki-attach: ## Attach local files to a wiki page. Usage: make wiki-attach PAGE=<page_id> FILES="<file> [file...]" [REPLACE=1] [NAME=<filename>] [COMMENT="<text>"]
	@if [ -z "$(PAGE)" ]; then echo "Error: PAGE is required."; exit 1; fi
	@if [ -z "$(FILES)" ]; then echo "Error: FILES is required."; exit 1; fi
	$(CLI) wiki-attach $(PAGE) $(FILES) $(if $(REPLACE),--replace) $(if $(NAME),--name '$(NAME)') $(if $(COMMENT),--comment '$(COMMENT)')

wiki-attachment-delete: ## Delete an attachment from a wiki page. Usage: make wiki-attachment-delete PAGE=<page_id> NAME=<filename> | ID=<attachment_id> YES=1
	@if [ -z "$(PAGE)" ]; then echo "Error: PAGE is required."; exit 1; fi
	@if [ -z "$(NAME)" ] && [ -z "$(ID)" ]; then echo "Error: NAME or ID is required."; exit 1; fi
	$(CLI) wiki-attachment-delete $(PAGE) $(if $(NAME),'$(NAME)') $(if $(ID),--id $(ID)) $(if $(YES),--yes)

wiki-search: ## Search Confluence. Usage: make wiki-search [CQL='...'] [TEXT="..."] [TITLE="..."] [SPACE=KEY] [TYPE=page] [CONTRIBUTOR=me] [MODIFIED_SINCE=YYYY-MM-DD] [PARENT=<page_id>] [ORDER_BY=lastmodified] [REVERSE=1] [LIMIT=25] [JSON=1]
	$(CLI) wiki-search \
		$(if $(CQL),--cql '$(CQL)') \
		$(if $(TEXT),--text "$(TEXT)") \
		$(if $(TITLE),--title "$(TITLE)") \
		$(if $(SPACE),--space '$(SPACE)') \
		$(if $(TYPE),--type $(TYPE)) \
		$(if $(CONTRIBUTOR),--contributor '$(CONTRIBUTOR)') \
		$(if $(MODIFIED_SINCE),--modified-since $(MODIFIED_SINCE)) \
		$(if $(PARENT),--parent $(PARENT)) \
		$(if $(ORDER_BY),--order-by $(ORDER_BY)) \
		$(if $(REVERSE),--reverse) \
		$(if $(LIMIT),--limit $(LIMIT)) \
		$(if $(JSON),--json)

wiki-comments: ## List a wiki page's comments. Usage: make wiki-comments PAGE=<page_id> [LOCATION=footer|inline|resolved] [JSON=1]
	@if [ -z "$(PAGE)" ]; then echo "Error: PAGE is required."; exit 1; fi
	$(CLI) wiki-comments $(PAGE) $(if $(LOCATION),--location $(LOCATION)) $(if $(JSON),--json)

wiki-comment: ## Add a comment to a wiki page. Usage: make wiki-comment PAGE=<page_id> BODY="<markdown>" | BODY_FILE=<file>
	@if [ -z "$(PAGE)" ]; then echo "Error: PAGE is required."; exit 1; fi
	$(CLI) wiki-comment $(PAGE) $(if $(BODY),--body "$(BODY)") $(if $(BODY_FILE),--body-file $(BODY_FILE))

wiki-comment-delete: ## Delete a wiki page comment. Usage: make wiki-comment-delete COMMENT=<comment_id> YES=1
	@if [ -z "$(COMMENT)" ]; then echo "Error: COMMENT is required."; exit 1; fi
	@if [ -z "$(YES)" ]; then echo "Error: YES=1 required to confirm deletion."; exit 1; fi
	$(CLI) wiki-comment-delete $(COMMENT) --yes

wiki-update: ## Update a wiki page. Usage: make wiki-update PAGE=<page_id> INPUT=<file.md>
	@if [ -z "$(PAGE)" ]; then echo "Error: PAGE is required."; exit 1; fi
	@if [ -z "$(INPUT)" ]; then echo "Error: INPUT is required."; exit 1; fi
	$(CLI) wiki-update $(PAGE) $(INPUT)

wiki-create: ## Create a wiki page. Usage: make wiki-create SPACE=<key> TITLE="<title>" INPUT=<file.md> [PARENT=<page_id>]
	@if [ -z "$(SPACE)" ]; then echo "Error: SPACE is required."; exit 1; fi
	@if [ -z "$(TITLE)" ]; then echo "Error: TITLE is required."; exit 1; fi
	@if [ -z "$(INPUT)" ]; then echo "Error: INPUT is required."; exit 1; fi
	$(CLI) wiki-create $(SPACE) "$(TITLE)" $(INPUT) $(if $(PARENT),--parent $(PARENT))

wiki-move: ## Move a wiki page. Usage: make wiki-move PAGE=<page_id> PARENT=<page_id> | BEFORE=<page_id> | AFTER=<page_id> [ALLOW_EXPOSURE=1]
	@if [ -z "$(PAGE)" ]; then echo "Error: PAGE is required."; exit 1; fi
	@if [ -z "$(PARENT)$(BEFORE)$(AFTER)" ]; then echo "Error: one of PARENT, BEFORE or AFTER is required."; exit 1; fi
	$(CLI) wiki-move $(PAGE) $(if $(PARENT),--parent $(PARENT)) $(if $(BEFORE),--before $(BEFORE)) $(if $(AFTER),--after $(AFTER)) $(if $(ALLOW_EXPOSURE),--allow-exposure)

wiki-delete: ## Delete a wiki page. Usage: make wiki-delete PAGE=<page_id> YES=1 [CASCADE=1]
	@if [ -z "$(PAGE)" ]; then echo "Error: PAGE is required."; exit 1; fi
	@if [ -z "$(YES)" ]; then echo "Error: YES=1 required to confirm deletion."; exit 1; fi
	$(CLI) wiki-delete $(PAGE) --yes $(if $(CASCADE),--cascade)

jira-create: ## Create a Jira issue. Usage: make jira-create PROJECT=<key> SUMMARY="<text>" [TYPE=Task] [PRIORITY=High] [ASSIGNEE=user] [DESCRIPTION="<text>"] [DESC_FILE=<file>]
	@if [ -z "$(PROJECT)" ]; then echo "Error: PROJECT is required."; exit 1; fi
	@if [ -z "$(SUMMARY)" ]; then echo "Error: SUMMARY is required."; exit 1; fi
	$(CLI) jira-create --project $(PROJECT) --summary "$(SUMMARY)" $(if $(TYPE),--type $(TYPE)) $(if $(PRIORITY),--priority $(PRIORITY)) $(if $(ASSIGNEE),--assignee $(ASSIGNEE)) $(if $(DESCRIPTION),--description "$(DESCRIPTION)") $(if $(DESC_FILE),--description-file $(DESC_FILE))

jira-link-epic: ## Link issues to an Epic. Usage: make jira-link-epic ISSUES="PROJ-1 PROJ-2" EPIC=PROJ-100
	@if [ -z "$(ISSUES)" ]; then echo "Error: ISSUES is required."; exit 1; fi
	@if [ -z "$(EPIC)" ]; then echo "Error: EPIC is required."; exit 1; fi
	$(CLI) jira-link-epic $(ISSUES) --epic $(EPIC)

jira-get: ## Get a Jira issue. Usage: make jira-get ISSUE=<key>
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	$(CLI) jira-get $(ISSUE)

jira-my-tasks: ## List your Jira tasks. Usage: make jira-my-tasks [JSON=1] [LIMIT=50]
	$(CLI) jira-my-tasks $(if $(JSON),--json) $(if $(LIMIT),--limit $(LIMIT))

jira-transition: ## Transition a Jira issue. Usage: make jira-transition ISSUE=<key> [STATUS="<status>"] [RESOLUTION="Won't Do"]
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	$(CLI) jira-transition $(ISSUE) $(STATUS) $(if $(RESOLUTION),--resolution "$(RESOLUTION)")

jira-me: ## Print the current Jira user
	$(CLI) jira-me $(if $(JSON),--json)

jira-open: ## Open issue in browser. Usage: make jira-open ISSUE=<key>
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	$(CLI) jira-open $(ISSUE) $(if $(PRINT_URL),--print-url)

jira-search: ## Search Jira. Usage: make jira-search [JQL="..."] [ASSIGNEE=me] [PROJECT=PROJ] [STATUS=open] [TYPE=Bug] [LIMIT=50] [JSON=1] [CSV=1]
	$(CLI) jira-search \
		$(if $(JQL),--jql "$(JQL)") \
		$(if $(ASSIGNEE),--assignee $(ASSIGNEE)) \
		$(if $(REPORTER),--reporter $(REPORTER)) \
		$(if $(STATUS),--status $(STATUS)) \
		$(if $(STATUS_NAME),--status-name "$(STATUS_NAME)") \
		$(if $(TYPE),--type "$(TYPE)") \
		$(if $(PRIORITY),--priority $(PRIORITY)) \
		$(if $(PROJECT),--project $(PROJECT)) \
		$(foreach l,$(LABELS),--label $(l)) \
		$(if $(ORDER_BY),--order-by $(ORDER_BY)) \
		$(if $(REVERSE),--reverse) \
		$(if $(LIMIT),--limit $(LIMIT)) \
		$(if $(JSON),--json) \
		$(if $(CSV),--csv)

jira-comment: ## Add a comment. Usage: make jira-comment ISSUE=<key> BODY="<text>" | BODY_FILE=<file>
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	$(CLI) jira-comment $(ISSUE) $(if $(BODY),--body "$(BODY)") $(if $(BODY_FILE),--body-file $(BODY_FILE))

jira-comments: ## List comments. Usage: make jira-comments ISSUE=<key>
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	$(CLI) jira-comments $(ISSUE) $(if $(JSON),--json)

jira-comment-update: ## Replace a comment body. Usage: make jira-comment-update ISSUE=<key> COMMENT=<id> BODY="<text>" | BODY_FILE=<file> [NO_NOTIFY=1]
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	@if [ -z "$(COMMENT)" ]; then echo "Error: COMMENT is required."; exit 1; fi
	$(CLI) jira-comment-update $(ISSUE) $(COMMENT) $(if $(BODY),--body "$(BODY)") $(if $(BODY_FILE),--body-file $(BODY_FILE)) $(if $(NO_NOTIFY),--no-notify)

jira-comment-delete: ## Delete a comment. Usage: make jira-comment-delete ISSUE=<key> COMMENT=<id> YES=1
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	@if [ -z "$(COMMENT)" ]; then echo "Error: COMMENT is required."; exit 1; fi
	@if [ -z "$(YES)" ]; then echo "Error: YES=1 required to confirm deletion."; exit 1; fi
	$(CLI) jira-comment-delete $(ISSUE) $(COMMENT) --yes

jira-link: ## Link two issues. Usage: make jira-link FROM=<key> TO=<key> TYPE=Blocks [COMMENT="..."]
	@if [ -z "$(FROM)" ] || [ -z "$(TO)" ] || [ -z "$(TYPE)" ]; then echo "Error: FROM, TO, and TYPE are required."; exit 1; fi
	$(CLI) jira-link $(FROM) $(TO) --type "$(TYPE)" $(if $(COMMENT),--comment "$(COMMENT)")

jira-unlink: ## Remove a link. Usage: make jira-unlink LINK_ID=<id>
	@if [ -z "$(LINK_ID)" ]; then echo "Error: LINK_ID is required."; exit 1; fi
	$(CLI) jira-unlink $(LINK_ID)

jira-link-types: ## List link types
	$(CLI) jira-link-types $(if $(JSON),--json)

jira-worklog: ## Log work. Usage: make jira-worklog ISSUE=<key> TIME="2h 30m" [COMMENT="..."]
	@if [ -z "$(ISSUE)" ] || [ -z "$(TIME)" ]; then echo "Error: ISSUE and TIME are required."; exit 1; fi
	$(CLI) jira-worklog $(ISSUE) --time "$(TIME)" $(if $(COMMENT),--comment "$(COMMENT)") $(if $(STARTED),--started "$(STARTED)")

jira-sprints: ## List sprints. Usage: make jira-sprints BOARD=<id> [STATE=active]
	@if [ -z "$(BOARD)" ]; then echo "Error: BOARD is required."; exit 1; fi
	$(CLI) jira-sprints --board $(BOARD) $(if $(STATE),--state $(STATE)) $(if $(JSON),--json)

jira-sprint-add: ## Add issues to sprint. Usage: make jira-sprint-add SPRINT=<id> ISSUES="A-1 A-2"
	@if [ -z "$(SPRINT)" ] || [ -z "$(ISSUES)" ]; then echo "Error: SPRINT and ISSUES are required."; exit 1; fi
	$(CLI) jira-sprint-add $(SPRINT) $(ISSUES)

jira-sprint-issues: ## List sprint issues. Usage: make jira-sprint-issues SPRINT=<id>
	@if [ -z "$(SPRINT)" ]; then echo "Error: SPRINT is required."; exit 1; fi
	$(CLI) jira-sprint-issues $(SPRINT) $(if $(LIMIT),--limit $(LIMIT)) $(if $(JSON),--json)

jira-clone: ## Clone an issue. Usage: make jira-clone ISSUE=<key> [SUMMARY="..."] [REPLACE="old:new ..."]
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	$(CLI) jira-clone $(ISSUE) $(if $(SUMMARY),--summary "$(SUMMARY)") $(foreach r,$(REPLACE),--replace "$(r)")

jira-delete: ## Delete an issue. Usage: make jira-delete ISSUE=<key> YES=1 [CASCADE=1]
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	@if [ -z "$(YES)" ]; then echo "Error: YES=1 required to confirm deletion."; exit 1; fi
	$(CLI) jira-delete $(ISSUE) --yes $(if $(CASCADE),--cascade)

jira-epics: ## List epics. Usage: make jira-epics [PROJECT=PROJ] [STATUS=open]
	$(CLI) jira-epics $(if $(PROJECT),--project $(PROJECT)) $(if $(STATUS),--status $(STATUS)) $(if $(LIMIT),--limit $(LIMIT)) $(if $(JSON),--json)

jira-epic-issues: ## List epic children. Usage: make jira-epic-issues EPIC=<key>
	@if [ -z "$(EPIC)" ]; then echo "Error: EPIC is required."; exit 1; fi
	$(CLI) jira-epic-issues $(EPIC) $(if $(LIMIT),--limit $(LIMIT)) $(if $(JSON),--json)

context-list: ## List configured contexts. Active is marked with *.
	$(CLI) context list

context-current: ## Print the currently active context name.
	$(CLI) context current

context-add: ## Create a new context (prompts for anything not passed). Usage: make context-add NAME=<name>
	@if [ -z "$(NAME)" ]; then echo "Error: NAME is required."; exit 1; fi
	$(CLI) context add $(NAME)

context-use: ## Set persistent default context. Usage: make context-use NAME=<name>
	@if [ -z "$(NAME)" ]; then echo "Error: NAME is required."; exit 1; fi
	$(CLI) context use $(NAME)

context-unset: ## Clear persistent default context (revert to 'default').
	$(CLI) context unset

context-show: ## Show resolved config for a context. Usage: make context-show [NAME=<name>]
	$(CLI) context show $(NAME)

jira-update: ## Update a Jira issue. Usage: make jira-update ISSUE=<key> [SUMMARY="<text>"] [DESCRIPTION="<text>"] [DESC_FILE=<file>] [PRIORITY=High] [ASSIGNEE=user] [TYPE=Task] [EPIC=PROJ-100] [LABELS="a b"] [ADD_LABELS="a b"] [REMOVE_LABELS="a b"] [FIELDS="key1=val1 key2=val2"]
	@if [ -z "$(ISSUE)" ]; then echo "Error: ISSUE is required."; exit 1; fi
	$(CLI) jira-update $(ISSUE) \
		$(if $(SUMMARY),--summary "$(SUMMARY)") \
		$(if $(DESCRIPTION),--description "$(DESCRIPTION)") \
		$(if $(DESC_FILE),--description-file $(DESC_FILE)) \
		$(if $(PRIORITY),--priority $(PRIORITY)) \
		$(if $(ASSIGNEE),--assignee $(ASSIGNEE)) \
		$(if $(TYPE),--type "$(TYPE)") \
		$(if $(EPIC),--epic $(EPIC)) \
		$(foreach l,$(LABELS),--label $(l)) \
		$(foreach l,$(ADD_LABELS),--add-label $(l)) \
		$(foreach l,$(REMOVE_LABELS),--remove-label $(l)) \
		$(foreach f,$(FIELDS),--field $(f))
