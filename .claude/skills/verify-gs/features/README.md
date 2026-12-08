# gs verification map

This directory is the maintained source for verifying what a `gs` CLI user sees. Read this index before you drive, then use the matching feature file as the recipe. The harness is `scripts/vgs`, and `../SKILL.md` explains it.

## Baseline preconditions

- `V=/Users/sj.yoo/workspace/goldstack/.claude/skills/verify-gs/scripts/vgs`
- `R=$($V launch)` succeeded and `$V doctor $R` printed only `ok` lines.
- Every `gs` call is `$V gs $R <feature>/<step> --cwd "$D" -- <args>`. `$D` is a fixture that `$V fixture $R ...` made. It is never the goldstack checkout.
- Model CLIs, `gh` and `herdr` on PATH are sandbox fakes, and `GS_SANDBOX_PROBE=pass` is set.

## Driving conventions

- Use a new fixture for each feature. Fixtures are cheap, and a shared fixture makes one feature's state another's precondition.
- Treat every command as literal. The gs messages are Korean. Assert on the quoted Korean strings exactly as they appear in the feature files.
- Use exit codes as the first signal. `gs check` exits 1 when it finds errors. `gs hook pretooluse` exits 2 when it blocks.
- After a step that changes something, take a read-only second view: `vgs tree`, `gs status`, `gs config`, or `git -C <bare> log`.
- Run `vgs keep` on anything under `runs/` that you cite before you run `vgs cleanup`.

## Proof and skip reporting

- CLI proof is the `.cmd`, `.out`, `.err` and `.exit` files that `vgs gs` writes for each step.
- Change proof also needs a `.tree` file or a second command's output.
- Name the feature file and the step labels in the report.
- When a step cannot run, report the command you tried and the precondition that was not met. Do not report a step as verified because another step passed.
- A pass with fakes is a pass for gs's own logic only. Report the parts that need real claude, codex, agy or GitHub as unverified.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph that says what the user sees. Then come exactly four H2 sections, in this order:

1. `Sub-features`
2. `How to get to it (user POV)`
3. `Driving it with vgs`. This section starts with `Preconditions:` and pairs each action with an exact command and the result you should observe.
4. `Gotchas`

## Features

- [Initialize a repo](./init.md). `gs init` writes `.goldstack/config.toml`, `local.env.example` and `.gitignore` lines, then prints a doctor report. A rerun leaves existing files alone.
- [Check a feature](./check.md). `gs check <feature>` validates the spec and the ticket graph and prints order, frontier and models. It covers the `--only` scope and the error exits.
- [Read-only views](./status-backlog.md). `gs status` shows run state, `gs backlog` shows ideas and out-of-scope recheck conditions, and `gs config` prints one value.
- [Worker hook block](./hook-worker-block.md). `gs hook pretooluse` blocks irreversible tool calls when `GS_ROLE=worker`. It is checked directly and through the plugin's `hooks/hooks.json` wrapper.
- [Run a feature](./go.md). `gs go` runs tickets with a fake worker, a fake reviewer and a fake judge, merges them into the integration branch, and with fake `gh` opens a PR, merges it and pushes the final report to the local bare remote.
