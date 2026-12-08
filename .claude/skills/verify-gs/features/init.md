# Initialize a repo

`gs init` adopts a git repo into goldstack. It writes `.goldstack/config.toml` (git base and remote, models, tiers, timeouts), writes `.goldstack/local.env.example`, and appends goldstack's ignore lines to `.gitignore`. Then it runs `gs doctor` and prints what it could read about the GitHub repo, verify, the sandbox and the models. A second run does not overwrite anything.

## Sub-features

- `init-fresh` creates the three files in a repo without `.goldstack/`.
- `init-base` detects `git.base` and falls back to `main` when `origin/HEAD` is missing.
- `init-doctor` prints the doctor table after it writes the files.
- `init-rerun` keeps existing files and reports `그대로 둠`.
- `init-config-read` makes the written values readable with `gs config`.

## How to get to it (user POV)

- Run `gs init` at the root of a git repo.
- Run `gs config <section.key>` afterward to read one value.

## Driving it with vgs

Preconditions:

- `R` is launched and `$V doctor $R` passes.
- `D=$($V fixture $R init)`. This is a repo with one commit and no `.goldstack/`. Its origin is `https://github.com/vgs-fixture/init.git`, rewritten to the local bare repo.

- **Fresh init.** Run `$V gs $R init/first --cwd "$D" -- init`. The exit code is `0`. Stdout contains `만듦: .goldstack/config.toml`, `만듦: .goldstack/local.env.example` and `추가: .gitignore (.goldstack/local.env, .goldstack/work/*/run/, .goldstack/feedback/, .goldstack/overnight/)`.
- **Base fallback.** In the same output, stdout begins with `origin/HEAD를 찾지 못해 git.base를 main으로 쓴다`. The fixture's bare remote has no `origin/HEAD`.
- **Doctor table.** In the same output, the doctor section starts with `gs doctor: vgs-fixture/init (원격 origin)` and has rows `병합 방식`, `base 보호`, `필수 승인`, `필수 검사`, `검증`, `샌드박스` and `모델`.
- **Files on disk.** Run `$V tree $R init/after-first "$D"`. The tree lists `./.goldstack/config.toml`, `./.goldstack/local.env.example` and `./.gitignore`. `git status` shows them untracked (`?? .gitignore`, `?? .goldstack/`), because init does not commit.
- **Read back.** Run `$V gs $R init/config-base --cwd "$D" -- config git.base`. Stdout is `main` and the exit code is `0`. Run `$V gs $R init/config-remote --cwd "$D" -- config git.remote`. Stdout is `origin`.
- **Rerun.** Run `$V gs $R init/second --cwd "$D" -- init`. The exit code is `0`. Stdout contains `그대로 둠: .goldstack/config.toml`, `그대로 둠: .goldstack/local.env.example` and `그대로 둠: .gitignore`.
- **Proof.** Run `$V keep $R init/files "$D/.goldstack/config.toml" "$D/.gitignore"` so the written content survives cleanup.

## Gotchas

- The doctor's GitHub rows always read `모름(missing --repo)` or `모름(branch protection: missing --repo; ...)` in the sandbox. Doctor calls `gh api` without `--repo`, and the fake `gh` from `tests/support.py` rejects that. Those four rows cannot be proven without a real GitHub repo and a real `gh` login, and that is out of scope for this sandbox. Do not change the fake to make them pass.
- `샌드박스  os: codex 샌드박스 동작함` comes from `GS_SANDBOX_PROBE=pass`. It says nothing about this machine.
- `모델  codex: 확인 못 함(.../home/.codex/models_cache.json ...)` and `모델  agy: 확인 못 함(agy models 종료 1:)` are expected. The sandbox HOME has no codex cache, and the agy stub exits 1.
- `경고: 설치 commit 모름(로컬 설치)` is expected when you run from a checkout.
- The doctor warning `tiers.agy.small ... 목록에 없다` appears only when the real agy is reachable. If it appears, PATH isolation broke, so rerun doctor.
