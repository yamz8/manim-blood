# manim-blood

This repository is a port of 3b1b's manimgl (Python) to the Blood language. The Python source
is the reference and is not edited. The port is built by a supervising agent that delegates work
packages to other agents.

## Read first, in this order

1. `blood/docs/STATUS.md`: what is done, running or blocked, and which decisions are confirmed.
2. `blood/docs/PLAN.md`: scope, design decisions, work packages, delegation rules.
3. `blood/docs/SOURCE_MAP.md`: map of the Python source with file and line references.
4. `blood/docs/BLOOD_NOTES.md`: Blood limits, package findings, FFI and machine setup.

Load the `blood` skill before touching any `.blood` file.

## If you are asked to "follow the plan"

You are the supervisor (PLAN.md section 6). Read STATUS.md, pick up at the first unfinished
item whose prerequisites are met, and keep STATUS.md current as you go. Phase 0 spikes come
before any library code. Brief worker agents as section 6.2 describes, and give them the paths
of these four documents rather than retyping their contents.

## Repository rules

- All Blood code and its documentation live under `blood/`. Do not edit `manimlib/`, `tests/`,
  `example_scenes.py` or anything else that came from upstream, except the note at the top of
  `README.md`.
- Do not add files under the top-level `docs/`. Upstream's docs workflow runs on any push there.
- `blood` is the default branch and holds the port. `master` mirrors `3b1b/manim` and receives
  only upstream merges. Work packages use branches named `wp-NN-name` off `blood`.
- Remotes: `origin` is `yamz8/manim-blood`; `upstream` is `3b1b/manim`. Never push to
  `upstream` and never open a pull request against it.
- The repository is public. Do not commit machine paths, tokens, or personal details. Commits
  use the owner's GitHub noreply address.
- Commit or push only when the owner or the supervisor's brief says to.
- Ask the owner before installing system software.

## Gates

A Blood package is done when `blood test`, `blood check` and `blood lint` pass in it, and its
fixtures pass. A worker's report is not evidence; the supervisor reruns the gates.
