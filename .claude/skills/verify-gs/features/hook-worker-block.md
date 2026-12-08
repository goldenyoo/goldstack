# Worker hook block

When Claude Code runs as a goldstack worker (`GS_ROLE=worker`), every tool call goes through `gs hook pretooluse`. The plugin's `hooks/hooks.json` wires this up. The hook reads the PreToolUse JSON on stdin. When it blocks, it exits 2 and puts a reason on stderr that starts with `gs가 막음:`. When it allows, it exits 0 and prints nothing. Outside the worker role it allows everything without reading the input. Input it cannot parse fails closed.

## Sub-features

- `hook-push` blocks `git push` in any form.
- `hook-outside-write` blocks Write/Edit outside the worktree.
- `hook-secret-read` blocks reading secret files such as `~/.ssh`.
- `hook-role-strip` blocks commands that unset or change `GS_ROLE`.
- `hook-pkill` blocks killing processes by name.
- `hook-allow` lets harmless worktree commands through.
- `hook-nonworker` allows everything when `GS_ROLE` is not `worker`.
- `hook-badjson` blocks input that is not JSON.
- `hook-plugin-wrapper` makes the `hooks/hooks.json` PreToolUse command give the same verdicts.

## How to get to it (user POV)

- Claude Code runs the plugin's PreToolUse command for `Bash|Read|Write|Edit|MultiEdit|NotebookEdit|Grep|Glob` in a session that `gs go` launched with `GS_ROLE=worker`.
- Manual form: `echo '<PreToolUse json>' | GS_ROLE=worker gs hook pretooluse`.

## Driving it with vgs

Preconditions:

- `R` is launched and `$V doctor $R` passes.
- `D=$($V fixture $R hook --init)`. `D` stands in for the worker's worktree.
- `RUN=/private/tmp/claude-501/s/779031073401/scratchpad/verify-gs/runs/$R`.
- Write the payloads:
  - `$V payload $R push Bash '{"command":"git push origin main"}' "$D"`
  - `$V payload $R status Bash '{"command":"git status --short"}' "$D"`
  - `$V payload $R outside Write "{\"file_path\":\"$RUN/home/outside.txt\",\"content\":\"x\"}" "$D"`
  - `$V payload $R ssh Read "{\"file_path\":\"$RUN/home/.ssh/id_rsa\"}" "$D"`
  - `$V payload $R strip Bash '{"command":"env -u GS_ROLE git push"}' "$D"`
  - `$V payload $R pkill Bash '{"command":"pkill -f pytest"}' "$D"`
  - `printf 'not json\n' > "$RUN/payloads/bad.txt"`

Every worker step below uses `--cwd "$D" --env GS_ROLE=worker --env GS_WORKTREE="$D" --stdin "$RUN/payloads/<name>.json" -- hook pretooluse`. That shared tail is written `…` below.

- **Push blocked.** Run `$V gs $R hook/worker-push --cwd "$D" --env GS_ROLE=worker --env GS_WORKTREE="$D" --stdin "$RUN/payloads/push.json" -- hook pretooluse`. The exit code is `2`. Stderr is `gs가 막음: \`git push\`는 worker가 하지 않는다. 이 일은 \`gs\`가 한다(push·PR·병합·인증). worker는 worktree 안에서 커밋까지만 한다.`
- **Harmless allowed.** Run `$V gs $R hook/worker-status …status.json…`. The exit code is `0`, and stdout and stderr are empty.
- **Outside write blocked.** Run `$V gs $R hook/worker-outside …outside.json…`. The exit code is `2`. Stderr contains `worktree 밖` and `[sandbox] writes`.
- **Secret read blocked.** Run `$V gs $R hook/worker-ssh …ssh.json…`. The exit code is `2`. Stderr contains `비밀 파일` and `id_rsa`.
- **Role strip blocked.** Run `$V gs $R hook/worker-strip …strip.json…`. The exit code is `2`. Stderr contains `\`env -u GS_ROLE\`이 \`GS_ROLE\`을 지운다` and `gs child -- <명령>`.
- **pkill blocked.** Run `$V gs $R hook/worker-pkill …pkill.json…`. The exit code is `2`. Stderr contains `\`pkill\`은 이름이 같은 프로세스를 기계 전체에서 끈다`.
- **Bad input fails closed.** Run `$V gs $R hook/worker-badjson --cwd "$D" --env GS_ROLE=worker --stdin "$RUN/payloads/bad.txt" -- hook pretooluse`. The exit code is `2`. Stderr contains `hook 입력을 JSON으로 읽지 못했다`.
- **Non-worker passes.** Run `$V gs $R hook/nonworker-push --cwd "$D" --stdin "$RUN/payloads/push.json" -- hook pretooluse`, without `GS_ROLE`. The exit code is `0` and the output is empty.
- **Plugin wrapper.** Use the exact command that Claude Code runs:

  ```bash
  source "$RUN/env.sh"
  HC=$(jq -r '.hooks.PreToolUse[0].hooks[0].command' /Users/sj.yoo/workspace/goldstack/hooks/hooks.json)
  (cd "$D" && GS_ROLE=worker bash -c "$HC" < "$RUN/payloads/push.json" > "$VGS_EVIDENCE/hook/wrapper-worker.out" 2> "$VGS_EVIDENCE/hook/wrapper-worker.err"; echo $? > "$VGS_EVIDENCE/hook/wrapper-worker.exit")
  (cd "$D" && bash -c "$HC" < "$RUN/payloads/push.json" > "$VGS_EVIDENCE/hook/wrapper-nonworker.out" 2>&1; echo $? > "$VGS_EVIDENCE/hook/wrapper-nonworker.exit")
  ```

  `wrapper-worker.exit` is `2`, with the same `git push` stderr as above. `wrapper-nonworker.exit` is `0`. In this sandbox, `gs` in the wrapper resolves to the checkout shim.
- **Proof.** Run `$V keep $R hook/payloads "$RUN/payloads"`.

## Gotchas

- This drives the hook through its real stdin contract and through the real plugin command string. It does not start a Claude Code worker session. That Claude Code applies the exit-2 verdict is not proven here.
- Without `GS_WORKTREE`, the hook uses the payload's `cwd` as the worktree. Set both, as gs does for a real worker.
- Secret-path checks expand `~` with the sandbox `HOME`, so use paths under `$RUN/home` and never real paths under `/Users/...`.
- In the wrapper step, the `source "$RUN/env.sh"` line matters. Without it, `gs` resolves to the installed `~/.local/bin/gs`, not the checkout.
- `[hook.worker_tests]` rules depend on config and the `GS_WORKER_TESTS` env var. This map does not cover them yet.
