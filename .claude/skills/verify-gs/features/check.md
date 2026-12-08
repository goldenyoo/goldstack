# Check a feature

`gs check <feature>` reads `.goldstack/work/<feature>/spec.md` and its tickets. It validates the frontmatter and the dependency graph and prints a summary line: `<feature>: 티켓 N장, 오류 E, 경고 W`. With no errors it also prints the run order, the tickets that can start now, and the model assigned to each role of each ticket. Any error makes it exit 1. `--only` limits the order and the frontier to a subset of tickets.

## Sub-features

- `check-ok` prints order, frontier and models for a valid feature, and exits 0.
- `check-only` scopes the order and the frontier to `--only` ids.
- `check-cycle` reports a `blocked_by` cycle as an error, and exits 1.
- `check-missing` reports a missing feature directory, and exits 1.

## How to get to it (user POV)

- Run `gs check <feature>` from the repo root after `/grill` writes a spec and tickets.
- Run `gs check <feature> --only 01,04` before a wave run.

## Driving it with vgs

Preconditions:

- `R` is launched and `$V doctor $R` passes.
- `D=$($V fixture $R check --demo)`. The feature is `demo`, with tickets `01`, `03` (blocked by 01) and `04` (blocked by 01). Each ticket has `touches: ["file_<id>"]`.

- **Valid feature.** Run `$V gs $R check/ok --cwd "$D" -- check demo`. The exit code is `0`. Stdout starts with `demo: 티켓 3장, 오류 0, 경고 0`, then `순서: 01 03 04` and `지금 시작 가능: 01`, then one model line per ticket that begins `01 medium 구현 claude`.
- **Scoped.** Run `$V gs $R check/only --cwd "$D" -- check demo --only 01,04`. The exit code is `0`. Stdout contains `범위: 01 04`, `순서: 01 04` and `지금 시작 가능: 01`, and has no `03 medium` line.
- **Cycle.** Make 01 depend on 04 with `sed -i '' 's/blocked_by: \[\]/blocked_by: ["04"]/' "$D/.goldstack/work/demo/tickets/01-t.md"`. Then run `$V gs $R check/cycle --cwd "$D" -- check demo`. The exit code is `1`. Stdout is `demo: 티켓 3장, 오류 1, 경고 0`. Stderr contains `순환: 01 → 04 → 01`.
- **Missing feature.** Run `$V gs $R check/missing --cwd "$D" -- check nosuch`. The exit code is `1`. Stdout is `nosuch: 티켓 0장, 오류 1, 경고 0`. Stderr is `오류: .goldstack/work/nosuch: feature 디렉터리가 없다`.

## Gotchas

- A ticket without `touches` is an error: `touches가 없다`. The `tests/support.py` ticket template has no `touches`, so do not copy it for `check`. `vgs fixture --demo` adds them.
- The summary line goes to stdout. Each `오류:` and `경고:` line goes to stderr. Check both files.
- `gs check` reads the working tree, so uncommitted edits count. The cycle step leaves its edit uncommitted on purpose. Do not run `go` on this fixture afterward.
- The model lines come from the config that `gs init` wrote. If the default config changes, the model names change. Assert on the shape `NN <tier> 구현 <family>`, not on exact model slugs.
- The `sed -i ''` form is BSD/macOS sed. On Linux use `sed -i`.
