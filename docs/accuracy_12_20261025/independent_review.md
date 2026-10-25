# 案06採用候補：独立レビュー

対象: `/opt/benchmark/user/worktrees/snapshot/aioi` の現diff、`tests/unit/parameter_bounds_tests.cpp`、`tests/integration/ml_bounds_contract.cmake`、`tests/fixtures/ml_bounds/`。read-only review。ビルド・推論・製品編集は実施していない。

**判定: clear。採用を妨げる実装バグ・回帰・必須検証漏れを発見しなかった。**

- 製品動作の変更は `src/search/parameters.cpp` のHKY kappa/GTR交換率setterの実値clamp2箇所のみ。Gammaの既存処理と整合し、厳密な外部入力範囲のconstructor検査を変更していない。
- clamp後の実値でQを生成して評価し、その同じparametersを選択・保存する。scoreと保存parametersが異なる経路は追加されない。探索予算・モデル・likelihoodの式・公開形式も変更なし。
- その他7製品ファイルは `0.1.6-dev` → `0.1.7-dev` 置換のみであることを、git HEADファイルと現在ファイルの正規化比較で確認。CMake差分はversion更新と2新規回帰試験の登録。
- HKY unitは固定枝のtransition-only配列を用い、exact上限への適合、estimator再構築、独立pruningとのscore一致、kappa/GTR両側の外部範囲違反拒否を確認する。境界でlikelihood自体を緩める回帰テストではない。
- GTR+G4/autoDTLX integrationは、従来失敗した実際の7-sequence/100-site入力を使い、exit0/success/feasibleと全交換率の厳密範囲を検査する。親から報告された旧binary exit2/新binary exit0と整合する試験構造。
- fixture4ファイルのSHA-256が添付manifestに全一致し、さらにhistorical元入力とbytes単位で全一致することをread-only検査した。READMEは既知failureを選んだregressionであり、独立精度sampleではないことを明記。

検証範囲の限界: 今回のreviewでは実行結果を再採取していない。HKYの直接unitとGTRの実CLI回復は対象境界エラーの検証であり、一般的RF改善・新モデル・dated率境界の修正を証明しない。dated DTL率のexpm1/log1p roundtrip問題はこの2setter修正と独立で、今回未変更として記録すれば妨げにならない。

## Audit harness review

The independent p12_cache reviewer checked audit.py against saved standing and fresh-before protocol/result/run JSON, helper signatures, GeneRax checkpoints, schema/trace fields and fixed-state CLI arguments. No concrete compatibility bug was found and no file changed. The review used no pruning, subprocess, build or inference execution; actual numerical audits remain separate evidence.

## Standalone evidence cross-check

After the numerical audits finished, the independent p06_substitution reviewer
read the report, versioned standalone evidence and actual final-audit JSON. The
1,680 slots, 3,360 independent RF checks, 1,008 native audits, reuse counts,
maximum errors, NNI rejection and GTR/HKY recovery claims agree with the saved
evidence. No new execution or editing was performed by the reviewer. This
review covers the standalone repair; subsequent integration checks are separate.

## Common integration reviews

The independent p12_cache reviewer read runtime commit `dd4601c6` and found no
concrete defect in the category-weight log reuse, bounded Newick reservation or
fully reset optimizer scratch vectors. Numeric order, calls and budgets remain
unchanged. The independent p06_substitution reviewer read the RAM changes
against `3d825c9` and found no concrete defect in LU buffer transfer, child and
grandchild Dual last-use reclamation (including the eta derivative at zero),
pattern-comparator lifetime, or ascending recipient membership/counts. Both
reviews were read-only; actual final integration measurements and tests are
recorded separately.

## Final evidence cross-check

The p06_substitution reviewer compared integrated_evidence.json against the
actual final receipts and found it clear:59/72/59 tests,560 five-method successes
with reuse0,1,120 RF checks,336 native audits,RAM18/216 and GTR/HKY recovery
agree. All560 RF deltas and native336 objective/work deltas are zero. The runtime
panel has17 checked cells and13 qualifying benefit cells; historical failures
remain a separate scope. This was read-only and launched no new measurements.

## CI follow-up review

The p12_cache reviewer found commit `db8cc5b` clear. Only safety's Debug CXX
flags add `-g -O1`, as a single shell argument, alongside version metadata.
ASan/UBSan/leaks/asserts, the complete test set,60-second/45-minute ceilings,
hosted runners, permissions and events remain. All changed src files match the
base after version-string normalization. This review ran no build or CI; the
actual0.1.10 local checks and subsequent hosted result are separate evidence.
