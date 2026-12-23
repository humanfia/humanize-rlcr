# RLCR

RLCR (`humanize-rlcr`): PolyArch/humanize's `gen-idea`, `gen-plan`, and `rlcr` loops as hmz flows: plan first, then build under review.

[PolyArch/humanize](https://github.com/PolyArch/humanize), the Claude Code plugin
[humanize](https://github.com/humanfia/humanize) grew out of, as three flows you run one after
another: `gen-idea` opens a loose idea into a draft, `gen-plan` turns the draft into a plan two
agents agreed on, and `rlcr` builds that plan under review until nothing is left to say.

## Table of Contents

- [Install](#install)
- [Usage](#usage)
  - [gen-idea](#gen-idea)
  - [gen-plan](#gen-plan)
  - [rlcr](#rlcr)
  - [What ends it](#what-ends-it)
  - [Picking it up](#picking-it-up)
  - [Coming from the plugin](#coming-from-the-plugin)
- [Maintainers](#maintainers)
- [Contributing](#contributing)
- [License](#license)

## Install

You need [hmz](https://github.com/humanfia/humanize). Install from the official Flowverse:

```sh
hmz flow install humanize-rlcr
```

To run a release without installing it, name it by its git ref:

```sh
hmz run -f git+https://github.com/humanfia/humanize-rlcr@v1.0.0:gen-idea ...
```

## Usage

```text
❯ $humanize-rlcr:gen-idea add undo and redo to the editor
❯ $humanize-rlcr:gen-plan add undo and redo to the editor
❯ $humanize-rlcr:rlcr build the plan
```

```sh
hmz run -f humanize-rlcr:gen-idea -a drafter=claude/claude-opus-5:max \
    -p budget.cost=10 "add undo and redo to the editor"
hmz run -f humanize-rlcr:gen-plan \
    -a planner=claude/claude-opus-5:max -a analyst=codex/gpt-5.6-sol:max \
    -p budget.cost=30 "add undo and redo to the editor"
hmz run -f humanize-rlcr:rlcr \
    -a builder=claude/claude-opus-5:max -a reviewer=codex/gpt-5.6-sol:max \
    -p budget.duration=2d,budget.cost=300 -p max=20 "build the plan"
```

Name the phase: a bare `humanize-rlcr` is refused. Each phase is a run of its own, and what passes
from one to the next is a file, the draft and then the plan. Read and edit each before you
start the next, and put each phase on whichever models suit it.

### gen-idea

One `drafter` picks `n` different directions for the idea, explores each against this
repository, and writes a draft with one main direction and the rest as alternatives. It writes
no code. The run ends when the draft is written.

| Param | Default | |
| --- | --- | --- |
| `n` | `6` | Directions to explore, 2 to 10. |
| `output` | blank | Where the draft goes. Blank writes a new file under `.hmz/ideas/`; a file that already exists is refused. |

### gen-plan

The `analyst` first checks the draft is about this repository and lists its risks. The
`planner` writes the plan in one session; the analyst reviews it, fresh each time, for up to
three rounds, stopping early once they agree or after two revisions that change nothing
material. The run ends when the plan is written.

A decision the two left `PENDING` fails the run once the plan is written: answer it in the
file, or run `gen-plan` again with somebody at the prompt to be asked.

| Param | Default | |
| --- | --- | --- |
| `input` | blank | The draft to plan from. Blank takes the newest in `.hmz/ideas/`. |
| `output` | blank | Where the plan goes. Blank is `docs/plan.md`, which must not exist yet. |
| `mode` | `discussion` | `discussion` reviews and revises; `direct` writes the plan once. |
| `auto_start_rlcr_if_converged` | `false` | Once the two have agreed, do not put open decisions to you. |
| `alternative_plan_language` | blank | Also write the plan translated: `zh`, `ko`, `ja`, `es`, `fr`, `de`, `pt`, `ru` or `ar`. |
| `turn_timeout` | `3600` | Seconds one planning turn may take; `0` for no limit. |
| `total_timeout` | `14400` | Seconds all of the planning may take; `0` for no limit. |
| `turn_retries` | `1` | Retries of a failed or empty turn, 0 to 3. |

### rlcr

The `builder` works in one session until it believes the whole plan is done. The round's checks
run, then a fresh `reviewer` reviews what landed, and its findings are what the builder hears
next. When the reviewer finds nothing left, a code review of the whole change runs, and the
loop ends once that is clean too. `rlcr` builds the plan in `docs/plan.md`; the task on the
line is not read.

- **You are quizzed on the plan first,** if you are at the prompt: two questions the reviewer
  writes, to check you have read what is about to be built. Under `hmz run` or `/afk` it is
  skipped.
- **The builder must be `claude`, `codex` or `kimi`.** The loop's guards, which keep the
  builder from editing the plan or its own state, work by answering its permission requests,
  and only those backends ask.
- **It needs a git repository.** Every review reads the work since the commit the plan was
  fixed in.

| Param | Default | |
| --- | --- | --- |
| `max` | `42` | Rounds before the loop stops. |
| `plan_file` | blank | The plan to build. Blank is `docs/plan.md`. |
| `base_branch` | blank | What the code review compares against. Blank tries the remote's default branch, then `main`, then `master`. |
| `full_review_round` | `5` | Rounds between full checks of the work against the plan; at least 2. |
| `codex_timeout` | `5400` | Seconds one review may take. A review that runs over counts as failed. |
| `skip_code_review` | `false` | Finish when the build is done, without the final code review. |
| `skip_impl` | `false` | Skip the build and go straight to the code review. |
| `skip_quiz` | `false` | Do not quiz you on the plan. |
| `claude_answer_codex` | `false` | The builder settles the reviewer's open questions itself, instead of asking you. |
| `yolo` | `false` | `skip_quiz` and `claude_answer_codex` together. |
| `track_plan_file` | `false` | The plan is tracked in git, and must stay unchanged. |
| `push_every_round` | `false` | Push after every round. Needs a remote. |
| `agent_teams` | `false` | The builder leads a team of agents. Needs `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` set where you start the run. |
| `privacy` | `false` | No methodology analysis when the loop ends. |
| `require_bitlesson_entry_for_none` | `false` | Every round must record a lesson. |

### What ends it

`gen-idea` and `gen-plan` end when their file is written. `rlcr` ends on the first of:

- **`complete`**: the reviewer finds nothing left, and the code review is clean;
- **`maxiter`**: `max` rounds have run;
- **`stop`**: the reviewer calls a halt, or the loop sees it going round in circles;
- **the [budget](https://humanfia.ai/humanize/user/budgets)**, as for every phase.

### Picking it up

Only `rlcr` can be picked up. `--resume` carries on the same loop, from the round it reached,
with a new builder session sent that round's prompt. If the new run's params differ from the
loop's, it says which one, and starts a loop of its own instead. The agents may change: `-a` is
yours to choose on every run.

`gen-idea` and `gen-plan` keep nothing: running one again writes another file.

### Coming from the plugin

Every flag the plugin takes is a param of the phase it belongs to, under the plugin's own name.
A run writes what the plugin writes, where the plugin writes it: `.hmz/rlcr/<timestamp>/`
in your repository, with `state.md`, `goal-tracker.md`, and a prompt, summary and review per
round. `humanize monitor rlcr` reads a run of this.

Four things work differently:

| In the plugin | Here |
| --- | --- |
| `codex review --base <ref>` | The reviewer is whichever agent you chose, so the code review is asked for in a prompt that asks for the same `[P0-9]` findings. |
| `--codex-timeout` | A review that runs past it is treated as a failed review, which is where the plugin's own timeout leaves the round. |
| `/humanize:ask-codex` | The builder cannot reach the reviewer mid-round, so it puts the question in its round summary, where the reviewer answers it. |
| The plan quiz | Put to you only when you are at the prompt. With nobody there, it is skipped, and no reviewer turn is spent on it. |

Another flow can call a phase by ref, `load("humanize-rlcr:gen-plan")` or `load("humanize-rlcr:rlcr")`;
see [Calling flows](https://humanfia.ai/humanize/builder/calling-flows).

## Maintainers

[@futrime](https://github.com/futrime), as listed in [`.github/CODEOWNERS`](.github/CODEOWNERS).

## Contributing

Issues and pull requests are welcome. With [uv](https://docs.astral.sh/uv/):

```sh
uv sync
uv run ruff check
uv run ruff format --check
uv run pytest
```

CI runs the same on every pull request. A release is a `vX.Y.Z` tag on `main`: hmz users see it
once they fetch the official flowverse, whose flow-ref in
[humanfia/flowverse](https://github.com/humanfia/flowverse) takes this repository's tags for
versions.

## License

[Apache-2.0](LICENSE) © Humanfia
