# Evaluation datasets

A dataset is a UTF-8 JSON file with `schema_version: 1`, a `name`, a `version`, an optional
`description`, and a non-empty `tasks` list.

Each task has:

- `id`: unique filesystem-safe identifier (letters, digits, `.`, `_`, `-`);
- `prompt`: the message sent to the agent;
- `setup_files`: optional relative-path-to-text map written into a fresh per-task workspace before
  the agent starts;
- `scorers`: one or more scorer objects; every scorer must pass for the task to pass;
- `timeout_seconds`: optional agent timeout (default 180);
- `title`, `tags`: optional metadata.

## Scorers

| Type | Fields | Pass condition |
|---|---|---|
| `file_exists` | `path` | The file exists. |
| `file_not_exists` | `path` | The path is absent. |
| `file_contains` | `path`, `text`, optional `case_sensitive` (default true) | The file contains the text. |
| `file_not_contains` | `path`, `text`, optional `case_sensitive` | The file exists and does not contain the text. |
| `file_regex` | `path`, `pattern` | `re.search` with `re.MULTILINE` finds the pattern. |
| `file_json_equals` | `path`, `expected` | The file parses as JSON and equals `expected`. |
| `python_script_stdout` | `path`, `expected_stdout`, optional `timeout_seconds` | Running `sys.executable <path>` exits with matching stripped stdout. |
| `command_exit_code` | `command` (list), optional `expected_exit_code` (default 0), `timeout_seconds` | The command exits with the expected code. `{python}` in the command is replaced with the current interpreter. |
| `final_message_contains` | `text`, optional `case_sensitive` | The agent's last non-empty message contains the text. |

Paths must be relative, use forward slashes, and must not contain `.` or `..` segments.

## Safety

Dataset files and scorers are trusted code. `python_script_stdout` and `command_exit_code` execute
programs, and the agent has tool access in the workspace. Only run datasets you have reviewed; use
sandboxed sessions for untrusted tasks. Evaluation runs in this skeleton use the local SDK runtime,
not the Docker sandbox, so file-based scorers can inspect the host workspace.

## Running

```bash
uv run agentgov-eval validate evals/sample_tasks.json
uv run --extra agent agentgov-eval run evals/sample_tasks.json \
  --output reports/sample-eval.md \
  --run-dir .eval-runs/sample \
  --max-concurrency 2
```

The JSON report path defaults to the Markdown path with a `.json` suffix. Run artifacts
(workspaces and SDK state) go under the run directory and `.eval-runs/` is git-ignored. Reports
record the dataset SHA-256, model, gateway commit, pass rate, a Wilson 95% interval, token/cost
totals, and per-task results.
