# Read-only views: status, backlog, config

`gs status` shows feature run state from `run/state.json`. With no argument it shows the running features, or says there are none and points at past runs. With a feature argument it shows a table of tickets with status, attempts and elapsed time, plus a progress bar. `gs backlog` lists open ideas from `.goldstack/ideas/`, sorted by severity, and the recheck conditions in `.goldstack/out-of-scope/`. `--all` also lists taken and dropped ideas with a status column. A malformed idea is a warning, not a failure. None of these commands change the repo.

## Sub-features

- `status-empty` reports `실행 중인 feature가 없다.` when nothing has run.
- `status-feature` shows the ticket table for a run that has finished. This depends on the go feature.
- `status-history` points at past runs after a run finished.
- `backlog-empty` shows the empty headings on a new repo.
- `backlog-open` lists only open ideas, plus out-of-scope recheck conditions.
- `backlog-all` adds taken ideas and the status column.
- `backlog-invalid` warns on stderr about a bad idea and still exits 0.

## How to get to it (user POV)

- Run `gs status` or `gs status <feature>` while `gs go` runs or after it.
- Run `gs backlog` or `gs backlog --all` before `/grill` to pick work.

## Driving it with vgs

Preconditions:

- `R` is launched and `$V doctor $R` passes.
- `D=$($V fixture $R views --init)`.

- **Empty status.** Run `$V gs $R views/status-empty --cwd "$D" -- status`. The exit code is `0`. Stdout is `실행 중인 feature가 없다.`
- **Empty backlog.** Run `$V gs $R views/backlog-empty --cwd "$D" -- backlog`. The exit code is `0`. Stdout is `아이디어 (열림 0)` followed by `범위 밖 (다시 볼 조건)`.
- **Seed backlog.** Write four files:
  - `$D/.goldstack/ideas/vgs-open-idea.md`, containing `---\ndate: "2026-12-01"\nseverity: "high"\nsource: "vgs seed"\nstatus: "open"\n---\nvgs-open-idea 요약\n`
  - `$D/.goldstack/ideas/vgs-taken-idea.md`, the same with `severity: "low"`, `status: "taken"` and `feature: demo`
  - `$D/.goldstack/ideas/vgs-bad-idea.md`, with `status: "bogus"`
  - `$D/.goldstack/out-of-scope/vgs-oos.md`, containing `# vgs 범위 밖\n\n**무엇**: x\n\n**다시 볼 조건**: vgs-recheck-condition 이 오면.\n`

  Use `printf --`.
- **Open ideas.** Run `$V gs $R views/backlog-open --cwd "$D" -- backlog`. The exit code is `0`. Stdout has `아이디어 (열림 1)`, a row `high    2026-12-01  vgs-open-idea  vgs-open-idea 요약   (vgs seed)` and a row `vgs-oos  vgs-recheck-condition 이 오면.`. Stdout has no `vgs-taken-idea`. Stderr has `경고: .goldstack/ideas/vgs-bad-idea.md: status: open | taken | dropped 중 하나여야 한다`.
- **All ideas.** Run `$V gs $R views/backlog-all --cwd "$D" -- backlog --all`. The exit code is `0`. Stdout has `아이디어 (전체 2, 열림 1)`, plus rows with `open     vgs-open-idea` and `taken    vgs-taken-idea`.
- **Read-only.** Run `$V tree $R views/after "$D"`. The `git status` section lists only `?? .goldstack/ideas/` and `?? .goldstack/out-of-scope/`. `--init` committed the init files. Backlog wrote nothing.
- **Feature status.** Follow `go.md` through the "Status after" step. That step drives `gs status demo` on a finished run. The table has a header `티켓  상태  시도  경과  마지막 출력       이유` and one row per ticket with status `병합`. Then run `$V gs $R views/status-history --cwd "$D_go" -- status`. Stdout has `지난 실행 기록: demo (gs status <feature>로 본다)`.

## Gotchas

- `gs status <feature>` needs a `run/state.json`, and only `gs go` writes one. Without a go run, this sub-feature cannot be driven. Do not handcraft `state.json`.
- Idea slugs must match `[a-z0-9-]+`, and `date` must be `YYYY-MM-DD`. A bad file is reported but skipped.
- `gs backlog` also reads GitHub issues, but only when the repo is the feedback receiving repo (`feedback.repo`, default `goldenyoo/goldstack`). Fixtures are `vgs-fixture/<name>`, so that path is not exercised. Proving it needs the real receiving repo and real `gh`.
- Status times are wall-clock. Do not assert on elapsed seconds.
