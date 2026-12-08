# Run a feature (gs go)

`gs go <feature>` is goldstack's main journey. For each ticket in dependency order it does these steps:

1. Creates a worktree and runs a worker.
2. Has a reviewer from another model family review the diff.
3. Runs the spec `verify`.
4. Merges the ticket into `gs/<feature>/integration`.

Then it verifies the integration branch, writes `report.md`, and opens and merges a PR. It verifies `main` again (and reverts if that fails), and pushes the final report to the base branch. `--only <ids>` runs one wave and stops at the integration branch, with no PR and no merge. In the sandbox, the worker, reviewer, judge and `gh` are the fakes from `tests/support.py`. The "remote" is a local bare repo.

## Sub-features

- `go-only` runs a wave: the listed tickets merge into integration, nothing is pushed to `main`, and no PR is opened.
- `go-full` runs every ticket, then fake-`gh` PR create and merge, then the final report on the bare remote's `main`.
- `go-status` makes `gs status demo` show every ticket as `병합` afterward.

## How to get to it (user POV)

- Run `gs go <feature>` after `gs check <feature>` is clean. The `/go` plugin skill also runs it.
- Run `gs go <feature> --only 01,04` for a wave.

## Driving it with vgs

Preconditions:

- `R` is launched and `$V doctor $R` passes. `GS_WORKER_CMD`, `GS_REVIEWER_CMD`, `GS_JUDGE`, `GS_GH` and `GS_RUNNER=subprocess` point at the sandbox fakes.
- `GS_TEST_ONLY_MERGES` is unset, so `--only` has its real no-merge behavior.
- `RUN=/private/tmp/claude-501/s/779031073401/scratchpad/verify-gs/runs/$R`.
- Use a separate fixture for each sub-feature: `DO=$($V fixture $R go-only --demo)` and `DF=$($V fixture $R go-full --demo)`. Each has feature `demo` with tickets 01, 03 (blocked by 01) and 04 (blocked by 01), and `verify: test ! -f BROKEN`. Both are pushed to their bare remotes.

- **Wave.** Run `$V gs $R go/only --cwd "$DO" -- go demo --only 01,04`. The exit code is `0`. Stdout has `[01] 검증 통과 → integration 병합` and `[04] 검증 통과 → integration 병합`, then `■ 요약: integration 병합 2`, `■ 마무리: 병합하지 않음(--only)` and `■ PR: 만들지 않음`. There is no `[03]` line.
- **Wave state.** Run `$V tree $R go/after-only "$DO"`. The branches include `gs/demo/integration`, two merges ahead of `main` (`Merge 01: t01` and `Merge 04: t04` in the log). The bare remote refs list only `refs/heads/main`, at the `demo feature` commit.
- **Full run.** Run `$V gs $R go/full --cwd "$DF" -- go demo`. The exit code is `0`. Stdout has `■ 요약: 병합 3`, `■ 마무리: integration·main 검증 통과, PR 병합 완료`, `■ 보고서: .goldstack/work/demo/report.md · 남은 리뷰 지적 0` and `■ PR: https://example.test/pr/1`.
- **Remote state.** Run `$V tree $R go/after-full "$DF"`. Also run `git -C "$(dirname "$DF")/remote.git" log --oneline -3 main` and `git -C "$(dirname "$DF")/remote.git" ls-tree --name-only main`. The top commits are `gs: demo 최종 보고서(병합 후)` and then `Merge feature`. The tree has `file_01`, `file_03` and `file_04`. Save the output with `$V keep`, or redirect it into `$VGS_EVIDENCE/go/remote.txt`.
- **Status after.** Run `$V gs $R go/status --cwd "$DF" -- status demo`. The exit code is `0`. The table rows for `01`, `03` and `04` show status `병합` and attempts `1`.
- **Fake call trail.** Run `$V keep $R go/fakes "$RUN/bin/gh.log" "$RUN/bin/calls.log" "$RUN/bin/review.calls" "$RUN/bin/cli.log" "$DF/.goldstack/work/demo/run/state.json"`. `gh.log` has `pr create --base main --head gs/demo/integration ... --repo vgs-fixture/go-full` and then `pr merge https://example.test/pr/1 --merge --match-head-commit ...`. `calls.log` lists worker calls 01, 04, 01, 03, 04, covering both fixtures.

## Gotchas

- Use one full `gs go` (no `--only`) per RUN_ID. The fake `gh` keeps PR state (`gh.open`, `gh.merged`) and a `merge/` clone in `runs/$R/bin/`. A second full run in another fixture reuses that clone of the first fixture's remote. For another full run, launch a new RUN_ID.
- The fake `gh`'s `pr merge` hard-codes the branch `gs/demo/integration`. The feature must be named `demo` for `go-full`.
- The worker is `FAKE_WORKER`. Its behavior depends on the ticket id: `02` fails (`boom`), `05` breaks verify, `06` makes no commit, and `07`, `08`, `14`, `15`, `16` do adversarial things. The `--demo` fixture uses only 01, 03 and 04 for the happy path. To drive a failure path, add a ticket with one of those ids and read the matching `case` in `tests/support.py` first.
- Stderr always has `claude 리뷰·판단: 플러그인 격리 못 함: \`claude plugin list --json\` 종료 1:`. It comes from the claude stub and is expected.
- gs skips redundant verifies (`integration: ... 같은 트리, 건너뜀`, `main 검증: integration과 같은 코드 ..., 건너뜀`). Those skips are real gs behavior. The fakes do not cause them.
- This proves orchestration only. It does not cover real claude, codex or agy workers, real review quality, Landlock or the codex sandbox (`GS_SANDBOX_PROBE=pass`), herdr panes (`GS_RUNNER=subprocess`), GitHub branch protection, or required checks. A real-model or real-GitHub run needs credentials and a disposable GitHub repo. This sandbox cannot provide either.
- `gs go` blocks until the run ends. The happy path takes a few seconds. Put a `timeout 600` in front of `$V` if you add tickets that might hang.
