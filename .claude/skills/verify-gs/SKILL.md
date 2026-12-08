---
name: verify-gs
description: Drive the goldstack `gs` CLI from this checkout (init, check, status, backlog, the worker hook, and `gs go` with fake models and a fake GitHub) inside a disposable sandbox and capture transcripts as proof. Use when you need to show that a change to src/gs works the way a user runs it, not just that unit tests pass.
---

# verify-gs

Use this skill to prove `gs` behavior end to end. The surface is the `gs` command-line tool (`[project.scripts] gs = "gs.cli:main"`, `src/gs/`). Every run uses this checkout's working tree, never the installed `~/.local/bin/gs`. Every run happens in a throwaway git repo that has a local bare remote.

Other surfaces are not mapped here. The Claude plugin skills in `skills/` (adopt, diagnosing-bugs, feedback, go, grill, handoff, idea, overnight, retro, wait-what, writing-for-agents) run inside a Claude session. The plugin hooks in `hooks/hooks.json` are covered only as far as they call `gs hook`. See `features/hook-worker-block.md`.

All commands go through one helper. Set `V` to it once:

```bash
V=/Users/sj.yoo/workspace/goldstack/.claude/skills/verify-gs/scripts/vgs
```

## Layout

- Sandbox root: `/private/tmp/claude-501/s/779031073401/scratchpad/verify-gs`. Override it with `VERIFY_GS_ROOT`.
- `runs/<RUN_ID>/` is disposable and cleanup deletes it. It holds:
  - `home/`, the HOME that gs sees
  - `gitconfig`, the global git config
  - `bin/`, the fake CLIs and their logs
  - `work/<name>/{repo,remote.git}`, the fixture repos
  - `payloads/`, the hook inputs
  - `env.sh`, the environment
- `evidence/<RUN_ID>/` is durable and cleanup never touches it. Each `vgs gs` call writes `<label>.cmd`, `<label>.out`, `<label>.err` and `<label>.exit`. `vgs tree` writes `<label>.tree`. `vgs keep` writes `<label>.files/`. `checkout-head.txt` records which commit and dirty files were tested.

## Launch

```bash
R=$($V launch)            # or: $V launch my-run-id
```

What launch does:

- Runs `uv sync --frozen` on the checkout. The venv has an editable install, so `gs` is `src/gs`.
- Creates `runs/$R` and `evidence/$R`.
- Writes `env.sh`.
- Writes the fakes. `gh`, `judge`, `reviewer.sh` and `worker.sh` come from `tests/support.py` (FAKE_GH, FAKE_JUDGE, FAKE_REVIEWER, FAKE_WORKER), so they change when the tests change.
- Writes `claude`, `codex`, `agy` and `herdr` stubs that log to `bin/cli.log` and exit 1.
- Writes a `gs` shim that runs `uv run --project <checkout> --frozen --no-sync gs`.

`gs` is a short-lived CLI with no server. The run is ready when launch prints `vgs: ready RUN_ID=...` on stderr and the RUN_ID on stdout.

Each feature then makes its own fixture repo:

```bash
D=$($V fixture $R <name>)          # bare git repo: README commit, origin = https://github.com/vgs-fixture/<name>.git
D=$($V fixture $R <name> --init)   # + real `gs init` committed
D=$($V fixture $R <name> --demo)   # + feature `demo`: spec (verify: test ! -f BROKEN, max_workers 1), tickets 01, 03←01, 04←01
```

The origin URL looks like GitHub because gs needs an `owner/name`. A repo-local `url.<bare>.insteadOf` rewrites it to `work/<name>/remote.git`, so fetch and push never leave the sandbox.

## Doctor

Run doctor first. Run it again whenever output looks wrong. It is read-only, and its exit code is 0 only if every line is `ok`.

```bash
$V doctor $R
```

It checks the following:

- `gs` imports from `<checkout>/src/gs/__init__.py`.
- `gs --version` runs.
- `gs`, `gh`, `claude`, `codex`, `agy` and `herdr` on PATH are the sandbox copies.
- HOME and the global git config are the sandbox ones.
- No `GH_TOKEN` or `GITHUB_TOKEN` is set.
- The evidence dir exists.
- Each fixture's origin push URL is its local bare repo.

Do not drive anything if a line says `FAIL`.

## Drive

```bash
$V gs $R <label> --cwd "$D" [--env K=V]... [--stdin FILE] -- <gs args>
```

This runs `gs <args>` in `$D` with the sandbox environment. It prints stdout and stderr and records them under `evidence/$R/<label>.*`. Its exit code is gs's exit code. Use labels shaped `<feature>/<step>`, such as `go/only`.

Other helper commands:

- `$V tree $R <label> "$D"` records the file tree, `git status`, branches, worktrees, the log graph and the bare-remote refs.
- `$V keep $R <label> <path>...` copies files into evidence before cleanup, such as `run/state.json`, `report.md` or `bin/gh.log`.
- `$V payload $R <name> <Tool> '<tool_input json>' "$D"` writes a PreToolUse hook input and prints its path.

The environment that `env.sh` sets is in the table below. Each seam is named in `src/gs`, and the reason it exists is in its own row.

| Variable | Effect |
| --- | --- |
| `HOME`, `CODEX_HOME`, `GIT_CONFIG_GLOBAL` (with `maintenance.auto=false`), `GIT_CONFIG_NOSYSTEM` | gs does not read your `~/.codex`, `~/.gemini`, `~/.claude` or `~/.gitconfig`. |
| `GS_SANDBOX_PROBE=pass` | Test seam in `sandbox.py`. It skips the real codex/Landlock probe. As a result, `샌드박스 os: codex 샌드박스 동작함` in output is **not** evidence about this machine. |
| `GS_RUNNER=subprocess`, `GS_WORKER_CMD`, `GS_REVIEWER_CMD`, `GS_JUDGE`, `GS_GH` | Test seams that replace the model CLIs and GitHub. These are the external boundaries. Everything between them is real gs code. |
| `GS_FAKE_BASE=main`, `GS_FAKE_REMOTE=origin` | Read only by the fake `gh`. |
| unset `GH_TOKEN`, `GITHUB_TOKEN`, `GS_ROLE`, `GS_TEST_ONLY_MERGES` | No real auth. The hook does not judge unless a step sets `GS_ROLE`. `--only` keeps its real "do not merge" behavior. |

Each feature recipe is in `features/`. Read `features/README.md` first.

## Evidence

The proof standard has these parts:

- Run the real user command (`gs <subcommand>`), not a Python import or an internal function.
- Record the action and the resulting state. Each step's `.cmd`, `.out`, `.err` and `.exit` is the action. A `vgs tree` and a read-only second view are the state. For example, run `gs status` or `git -C remote.git log` after `gs go`.
- Check side effects, not only messages:
  - files written (`.goldstack/config.toml`, `.gitignore`)
  - git refs (the integration branch, the bare remote's `main`)
  - fake-CLI call logs (`bin/gh.log`, `bin/calls.log`, `bin/review.calls`, `bin/cli.log`). Save them with `vgs keep` before cleanup.
- Fakes stand only where production already crosses a boundary: the model CLIs, GitHub (`gh`), and the codex sandbox probe. Do not add mocks inside gs. Do not set `GS_TEST_ONLY_MERGES`.
- A fake-driven `gs go` proves gs's orchestration: worktrees, ordering, review plumbing, verify, integration merge, PR calls and the final report. It does **not** prove that real claude, codex or agy workers or real GitHub behave. Say so when you report.

Evidence lives at `/private/tmp/claude-501/s/779031073401/scratchpad/verify-gs/evidence/<RUN_ID>/`. That directory is session scratch space. Copy it somewhere durable if it must outlive the session.

## Cleanup

```bash
$V keep $R <label> "$VGS_RUN/bin/gh.log" ...   # first, anything under runs/ you want as proof
$V cleanup $R
ls /private/tmp/claude-501/s/779031073401/scratchpad/verify-gs/evidence/$R   # proof must still be there
```

Cleanup kills only processes whose command line contains `runs/$R/`, and it skips its own ancestors. It never kills by process name. Then it deletes `runs/$R`. It never deletes `evidence/$R`. Run cleanup after every failed attempt too.

## Rules

- Never point `gs` at the goldstack repo itself. Commands such as `go`, `clean`, `init`, `overnight` and `retro-log` write `.goldstack/` state. `--cwd` must be a fixture under `runs/$R/work/`.
- Never add a real remote to a fixture, and never push outside `runs/$R`. Never touch `~/.claude` or the installed plugin.
- Use one RUN_ID per agent. Parallel runs are isolated only by RUN_ID: each run has its own HOME, bin and fixtures. Do not drive a RUN_ID that you did not launch.

## Helpers

- `scripts/vgs` is executable. Its subcommands are `launch`, `doctor`, `fixture`, `gs`, `tree`, `keep`, `payload` and `cleanup`. Running `$V` with no arguments prints usage.
