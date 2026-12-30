# A06 isolated imported reading appearance source review
Frozen public source 9b0155b028c0cb077713c205f9131a7ca2020277, CI 0cca1d1ad92c6604e900a7cd3cae31db7974b0e0, workflow .github/workflows/duo-isolated-parallel-format-appearance-motion.yml blob a3066307376bd90487c6dafe01fee78aa3cb72f3; ONLY a06-appearance section reviewed. Exact job 163054348049 in 52686973325 failed. Public metadata failure alone does not provide failing stage, exit code or actual causal attribution. No logs, runner activation, workflow change or actual Swift/bash execution.

## Deterministic source issue
The terminal fixture equality check has an unquoted five-word RHS; Bash passes the quoted command substitution as one argument, then "=" and five individual RHS arguments (seven operands total). This is not the three-operand string comparison. It fails even on the exact expected fixture output, if execution reaches that line. Minimal source-only correction recommendation (not an applied workflow patch or rerun):
```sh
test "$(cat /tmp/output.log)" = 'owned text appearance checks passed'
```
Keep exact equality, all existing failure/exit/code/timeout/isolation checks. Do not weaken to a substring or silently accept a nonzero fixture exit. This is a definite script bug; actual failed stage is unverified. No product source correction is justified from this alone.

## Exact permitted source pins
- ci/a06-typed-appearance-current-draft/recipe.json: b2f3c89191f7ead07fa7d113d8ebf2bed13188b8.
- ci/a06-owned-appearance-draft/owned-appearance.patch: 3abd5b84c3b622d89ada9334ed896a7e0179b76c.
- ci/a06-owned-appearance-draft/AppearanceCheck.swift: 126fe6b205f3420fd5ccaacc1ca43c0051146f50.
Independent V8 Git blob SHA-1 checked all three and reconstructed the exact 24 added lines of OwnedReadingAppearance.swift from its unique patch marker and hunk; helper blob 54bb85dc74dabfefb60a7ecdb58dc1fc25b24a05. Fixture's literal marker is exactly `owned text appearance checks passed`; note no extra marker expected. Independent static arithmetic model matched the 12 individual numeric assertions (clamped font points 16–24, dim 0–0.36, NaN defaults, proportional Dynamic Type, expected brightness) and source scope full/ownedText booleans are straightforward. This model is not actual Swift execution. No additional deterministic fixture arithmetic or extraction issue found; other compile/image/runtime failure remains possible and unknown. No product, workflow, or external action.

## Later independent public metadata
Corrected run 52687296885 job163055406587 completed success at 13:31:44 CST; CI4aaf3eea workflow5b3b4fae2dfea6cc4b387ac7dac9ae172d3887b8. Comparing the two complete a06-appearance job source sections, only trigger identity and RHS quoting differ; product frozen commit and helper/fixture pins unchanged. Exact appearance marker required. We did not inspect historical raw logs or claim a specific historical exit code.
