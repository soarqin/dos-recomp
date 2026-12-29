# Working on DOS Ports

- A request to statically compile a game without a working port starts [Adding a game](docs/adding-a-game.md), including when the request only mentions an installation or CD image. A rebuild of an existing port follows [Build](docs/build.md).
- Keep two explicit tasks open for each new port. First reach **Complete** for save-based verification on the current host and preserve the final baseline. Then [review the whole port for pcrecomp reuse](docs/adding-a-game.md#5-review-the-generator-for-reusable-logic) and record the decision. A playable folder, an ending and 100% in All tests can all precede both tasks. Continue without waiting for a second request.
- Use [the pinned local pcrecomp checkout and CMake](docs/build.md). Require `--game`, read the original installation in place and replay only on isolated copies. Install only when requested. Limit emulation to extraction and reference tests.
- Keep game-specific code, tests and docs under `games/<id>/`. Keep downloads, generated sources, builds, temporary files and evidence under the ignored `.work/`. Never commit game bytes or generated output.
- Write English docs. Keep READMEs to Description, Build, CREDIT and LICENSE. Link the game changelog and root README. Put detailed guides in `docs/` or `games/<id>/docs/`.

## Coverage workflow for every game

- Check the [game table](README.md) before a coverage pass. Skip **Complete** games unless explicitly requested or a change affects their coverage. When resuming a new port, check its evidence and reuse review even if the row already says **Complete**.
- On the current host, run the [full suite with coverage](docs/adding-a-game.md#establish-a-playable-build). Follow the [gameplay loop](docs/adding-a-game.md#extend-gameplay-coverage) and update the table and game notes after every verified batch. Continue even at 100% in **All tests**. Apply the [completion checks](docs/adding-a-game.md#check-the-results) before marking **Complete**. If blocked, leave **In progress** and report the blocker and next case.
- **Other platforms only when requested.** Test a small sample of saves already verified on the host. Choose distinct scenarios, including a changed or high-risk path. Load each save normally, replay a few inputs and compare the outcome with the host. Skip long runs and special entries. If no usable save exists, report the sample as untested.

## When to change pcrecomp

- Use existing pcrecomp APIs during porting. Keep new logic local through step 4. If a confirmed toolchain bug blocks correct translation or verification, fix only that bug with a synthetic regression test and resume verification. Defer extraction to [step 5](docs/adding-a-game.md#5-review-the-generator-for-reusable-logic).
- Check generator overrides, emitted C rewrites, local CPU helpers, dispatcher workarounds, and lists of skipped addresses against the pinned toolchain and other ports. A rule can be general on its first occurrence. Record the rule, evidence and owner in the game notes even when there is nothing to move.
- Extend an existing pcrecomp component for rules that apply to other DOS programs, such as relocation, decoding, control-flow discovery, lifting and CPU semantics. Follow [Maintaining the fork](docs/build.md#maintaining-the-fork) for tests, publication and pin updates.
- Keep game hashes, addresses, unpackers, interrupt roots, table layouts and patches in `games/<id>/`. Pass these through toolchain hooks. Keep the DOS Ports host, dispatch layout, packaging and replay infrastructure here, even when several games share them.

## Before reporting a new port as finished

Read back the [handoff checks](docs/adding-a-game.md#final-report) against the final files. Include gameplay hits/eligible and percentage, All tests, the explicit save status, a link to the coverage notes, and the reuse decision with any pending work. State the blocker and next concrete case if either task remains open.

<!-- CODEGRAPH_START -->
## CodeGraph

If the repository root has `.codegraph/`, use `codegraph_explore` or `codegraph explore "<question>"` before searching or reading code. Otherwise skip CodeGraph and do not create an index.
<!-- CODEGRAPH_END -->
