# recipient集計とNNI候補の逐次生成

2026-10-14。旧版は凍結した `build-directional-root/aioi`（bc85f37）、
新版は `build-recipient-nni/aioi`。原本bundle／SHA manifestと旧測定を保持する。

## 実装

optimized recipient集計の通常行は従来のlong-double全体和−部分木−祖先和を維持する。
32種以上（species nodes≥63）、初期化完了後で、差し引きの残りが全体和の1e-10未満となる
行だけを、正の兄弟部分木和の伝播で置き換える。兄弟部分木は互いに素であり、
recipient membership/countsと同じ集合を足す。新しいO(S) scratchはbackendごとに所有し、
毎呼び出し上書きする。率変更時に共有しない。初期E／certificate／hidden行列、
16種以下の計算順、solver収束・残差判定を維持する。
`OptimizedRecipients::legacy` を独立比較用に保持する。

これは探索用Contextのforksを使うoperatorである。独立最終検証の
`PositiveRecipients` は別traversal／別scratchを構築し、fresh uncached LU8とともに維持する。
探索cache／optimized scheduleを最終検証へ流用しない。X1項、分母、ラベル階乗、
ascertainment、origin、候補採否の閾値、評価課金を変更しない。

`NniCandidates` はsource snapshotと一つの候補を持ち、従来のpostorder／交換順で
必要になった候補だけを生成する。NodeId、左右の子、parent、枝長を保持する。
unique gene labelsではrooted NNI候補は異なるため巨大なcanonical key集合を作らない。
duplicate native labelsでは旧canonical dedupを維持する。
旧 `nni_neighbors()` の完全生成をoracleとして残す。

探索では未精緻化NNIをmove descriptor＋scoreで保持し、選択・再採点時に同じsourceから
再構築する。root／branch精緻化した候補は変更後の木を所有する。
元のshortlist、local MSC評価、stall再採点、rescueとtie順を維持する。
SPRは従来の完全生成を維持し、今回のNNI改善と区別する。

## 正しさと試験設計

Release／数学参照34/34、ASan／UBSan native21/21、追加348,584 checks。
NNIのordered layout、dedup、snapshot所有、1000葉prefixで未訪問候補を生成しないこと、
32条件の探索score／tree／trace／全計数を旧完全生成と照合した。
recipientは8／32／64種、48葉modulo7、η0/.3/1、zero/nonzero transfer、
origin、検出率、率generationとscalar denseの全根再計算で照合した。
初期化のextinction／biological extinction／finite-process boundは旧版とbit一致する。
独立log-score許容差は1e-9。
追加12組のDL／DTL／DTLX、JC／GTR+G4、rooted／unrooted、conditional root出力も一致した。
native test/reference/benchmark-off通常ビルドはPythonを探索せず、
空環境・PATH=/nonexistentの80試行auto-DTLXが検証済みpartial6を返した。

source／binary／librariesを凍結後、seed2026122101で新しいfamilyを生成した。
同work／同2秒はpure-X1 4、DTLX 8、MSC 4の16family／104入力、100／500sites、
known η0/.15/.3/.6、同じNJ開始、CPU1 worker。計60000上限に診断最大28と
独立最終照合1を含め、実際の計数・推定値・木・traceを比較する。
同2秒は共通ascending-cap restart portfolioを使い、起動・fit・探索・照合・診断・
出力・中断／再起動をすべて課金し、期限内の検証済み完全出力から自身の最高objectiveを選ぶ。
native wall deadline／resumeではなく、消費時間／実評価数の一致とも異なる。

未使用familyの5手法比較は上記16familyに新規DL4familyを加え、20family／112入力。
DL／DTLXの採用はコピー数6～24・観測種数4以上のmetadataのみで、精度で選ばない。
MSCのη真値は未定義。全入力でGeneRax DL／DTLとaioi DL／DTL／DTLXを実行する。
明示suite `benchmarks/generax/fair_recipient_nni_fresh_suite.json`、各60秒上限、
aioi計500000上限、100 rounds/K24、seed0、JC、1 worker、3反復。
η、site prefix、反復はfamily内で平均し、独立family数を増やさない。
同じ新familyは事前に指定した複数panelで共有するが、実装・調整には使用していない。

1000種／1000葉はbalanced gene/species topology、対応g_i→S_(7i mod1000)、
検出率.75+.03*(i mod8)、JC100sites、D=.02/T=.01/L=.3、η=.3、branch/support off。
3配列反復は共通樹形／対応であり3独立進化familyではない。
32試行prefix、全1997根、fixed evaluate、ML計1024上限を別母数で扱う。
全根は初期1＋根1997＋独立最終照合1の計1999。
終了6はpartialで、η・枝・樹形のML収束を意味しない。

raw evidence: `benchmarks/results/recipient-nni-heldout/`。

NNI候補の保持量を減らす変更であり、候補ごとのsourceコピーは残る。
仕様§12.1の完全なtransactional apply/rollbackへの移行は未完。
SPR候補の完全生成、recipient membershipとdense行列のO(S²)保持、
dense factorization、O(GS) inside保持も今回の変更では解消していない。
512を超えるparser深度、native wall deadline／checkpoint-resume／memory-limit、
1000種・10000配列と1000種・1000葉でのML収束は引き続き未達・未検証である。

## 同じ評価回数（実測）

208実行: partial 38, success 170。timeout／failed／missingは0。
104/104組で実際の評価数、推定値、科学状態、木bytes、trace bytesが一致した。
独立最終scoreの最大差は0.000000（事前許容差1e-7）。
resource項目DTL_rate_cache_peak_accounted_bytesだけを科学状態比較から除外し、全入力の値を別保存する。
新版／旧版wall比: 中央値1.012176、family幾何平均1.010666、
family bootstrap探索的95%区間[1.002548,1.018637]。
この小規模cohortでの全体高速化は確認されず、時間は増加した。

## 同じ2秒予算

416/416 portfoliosが返却。記録overrun0。
選択した出力: partial 236, success 180。
全child実行: partial 1723, success 380, timeout 33。
中断したchildも時間とpeak RSSに含め、期限後／不完全出力は採用しない。

| family平均 | 旧版 | 新版 | 新−旧の探索的95%区間 |
|---|---:|---:|---:|
| η MAE（12 known-η families） | 0.275239 | 0.275239 | [0.000000,0.000000] |
| 正規化unrooted RF（16 families） | 0.064151 | 0.064151 | [0.000000,0.000000] |
| 全portfolio peak RSS MiB | 7.865845 | 7.775635 | [-0.120728,-0.059082] |
| wall秒 | 0.753292 | 0.766466 | [0.003288,0.024831] |

η・樹形精度の改善は確認されなかった。小規模のRSS減少はこのcohort内の観測であり、
大規模推論全体のメモリ削減や、他cohortとの精度差を意味しない。
早期収束する入力では2秒を使い切らず、同じ時間上限と同実消費時間／評価数は異なる。

## 1000種・1000葉modulo7の60秒返却

| panel | 旧返却 | 新返却 | 旧status | 新status | 旧秒（全実行の範囲） | 新秒（全実行の範囲） | 旧peak MiB範囲 | 新peak MiB範囲 |
|---|---:|---:|---|---|---:|---:|---:|---:|
| root-prefix | 3/3 | 3/3 | partial 3 | partial 3 | 55.126–56.446 | 17.002–17.585 | 261.141–284.688 | 292.688–309.062 |
| root-full | 0/3 | 3/3 | timeout 3 | partial 3 | 60.005–60.007 | 31.266–31.830 | 196.766–196.922 | 340.438–354.484 |
| evaluate | 3/3 | 3/3 | success 3 | success 3 | 17.205–17.603 | 14.134–14.589 | 265.109–272.469 | 289.750–307.969 |
| ML | 1/1 | 1/1 | partial 1 | partial 1 | 55.078–55.078 | 45.714–45.714 | 414.859–414.859 | 442.875–442.875 |

全根panelは初期1＋全1997根＋独立最終照合1＝1999計数。終了6のpartialで、
η・枝長・樹形を自動推定したML収束は示していない。prefixは初期1＋31採点根＋最終照合1、
予算判定で32番目の根は未採点。全根後の未採点NNIも巨大な候補集合を生成しない。
ML新出力は1020計数、branch updates 83、
root candidates 0、topology candidates 0。停止段階を全根完了と混同しない。
timeout版は別段階で停止しており、その低いRSSとの直接差を同workのメモリ効果としない。

別180秒上限の旧版全根診断は主表に混ぜない。
status timeout、180.003696秒、peak 196.688 MiB。
旧版は180秒でもtimeoutしたため、全1997根・1999計数の旧新版一致は未検証。
同計数一致の証拠は104推定組、1000葉32試行prefix、recipient単体18組の範囲に限る。

## 規模別CLIの全status

22実行: failed 2, partial 20。返却した10/10組で同計数・推定状態・木・scoreが一致。
32探索試行＋独立最終照合1、固定率／η、branch-off、60秒上限。
1000葉ladderのparser failureは推論完了に数えない。

| species / genes / shape | 旧status | 新status | 旧秒 | 新秒 | 旧peak MiB | 新peak MiB |
|---|---|---|---:|---:|---:|---:|
| 50 / 100 / balanced | partial | partial | 0.029538 | 0.028529 | 8.453 | 8.578 |
| 50 / 100 / ladder | partial | partial | 0.034878 | 0.037489 | 8.297 | 8.359 |
| 50 / 500 / balanced | partial | partial | 0.104978 | 0.069159 | 21.047 | 21.375 |
| 50 / 500 / ladder | partial | partial | 0.107235 | 0.109927 | 22.641 | 22.828 |
| 50 / 1000 / balanced | partial | partial | 0.147859 | 0.114507 | 34.938 | 35.016 |
| 50 / 1000 / ladder | failed | failed | 0.008330 | 0.010545 | 2.656 | 2.719 |
| 8 / 1000 / balanced | partial | partial | 0.061485 | 0.063880 | 30.859 | 30.734 |
| 100 / 100 / balanced | partial | partial | 0.056521 | 0.060265 | 13.266 | 12.656 |
| 500 / 100 / balanced | partial | partial | 0.948629 | 0.941871 | 60.750 | 60.922 |
| 1000 / 100 / balanced | partial | partial | 5.360989 | 5.191974 | 192.203 | 192.266 |
| 1000 / 1000 / balanced | partial | partial | 56.189042 | 17.638212 | 277.328 | 305.781 |

## recipient単体とNNI単体

共通の新coreでrecipient legacy／positive-exceptionsを比較する。初回warmupを除く2反復、
32根likelihood、配列・最終検証なし。18/18組で評価数とscoreが事前許容差内で一致。

| species / genes | 旧内部中央値秒 | 新内部中央値秒 | 旧peak MiB中央値 | 新peak MiB中央値 |
|---|---:|---:|---:|---:|
| 50 / 100 | 0.047310 | 0.011673 | 4.023 | 3.945 |
| 100 / 100 | 0.211624 | 0.031504 | 6.625 | 6.578 |
| 500 / 100 | 0.423426 | 0.314501 | 38.109 | 38.070 |
| 1000 / 100 | 1.717651 | 1.783347 | 119.453 | 119.492 |
| 50 / 1000 | 0.081323 | 0.037090 | 6.789 | 6.789 |
| 1000 / 1000 | 40.052353 | 4.274844 | 183.836 | 184.703 |

NNI単体は1000葉balanced、1 warmup＋2反復。生成と同一checksum計算を含み、推論ではない。
prefixは同じ最初の1候補、allは同じ1996候補。旧版はprefixでも全候補を先に生成する。

| mode | 旧内部中央値秒 | 新内部中央値秒 | 旧peak MiB | 新peak MiB | 訪問候補数 |
|---|---:|---:|---:|---:|---:|
| prefix | 0.308033 | 0.000221 | 401.062 | 2.562 | 1 |
| all | 0.352173 | 0.059752 | 463.156 | 2.938 | 1996 |

別profileの新全根CLIは32.715616秒、独立最終検証10.881768秒。
対応する旧全根profileは60秒timeout。途中profileを完全実行の時間配分へ補完しない。

## 補助コードの訂正と保存

主試験凍結時のNNI単体benchmarkにはRootCandidatesを使う誤りがあった。
製品探索とnative同値試験はNniCandidatesを使っており、この誤った単体測定は実行・採用していない。
主試験後にNNI単体iteratorとfair_compareのsuite表示／provenanceラベルだけを訂正した。
主protocol、source snapshot、旧単体binary、製品／core／library hash、入力、主測定は保存し、
別recipient-nni-followupのamendment、source snapshot、binary hashを凍結して補助測定を行った。

## 未使用familyの5手法比較

全1680実行: success 1680、過去測定再利用0。
共通組336、全success共通組336。112入力×3反復、独立20family。
明示suite、実build-recipient-nni/aioi、各60秒上限。全5手法を新規に逐次測定した。
3反復は循環順の一部であり、5反復の全position均衡ではない。
ホストの負荷・熱状態の同一性や外部の計算機占有までは保証しない。
[5手法表](five_method_comparison.md)とraw session／summary／全statusを参照。

## 実行と限界

M3/M4/M6の増分、RQ-12/17/18/20と独立build契約を維持する。
Release/reference34/34、ASan/UBSan native21/21、348584 native checks、追加12 scientific pairs、
Pythonなし通常buildと空環境80試行partial6は前スレッドの保存ログを再利用した。
本スレッドは同じ製品binaryをSHA照合し、主測定・独立RF/schema/RSS照合と文書化を完了した。
補助NNI targetを再buildし、fair runner16/16 testsを再実行した。

開発Python実体は `/opt/benchmark/python/bin/python3`。通常build/runtime依存ではない。
Release/referenceの保存済み実test commandは `.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/ctest --test-dir build-recipient-nni --output-on-failure -j 6`。
補助targetの実build commandは `.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake --build build-recipient-nni --target aioi_nni_stream_benchmark -j 4`。

```sh
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/recipient_nni_study.py run benchmarks/results/recipient-nni-heldout
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/recipient_nni_study.py analyze benchmarks/results/recipient-nni-heldout
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/recipient_nni_verify.py benchmarks/results/recipient-nni-heldout
"$BENCH_PYTHON" docs/validation/recipient_nni_followup_setup.py
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/recipient_nni_profile.py benchmarks/results/recipient-nni-followup
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/fair_compare.py --aioi build-recipient-nni/aioi --suite benchmarks/results/recipient-nni-heldout/five-suite.json --directory benchmarks/results/fair-recipient-nni-fresh --no-import
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" docs/validation/recipient_nni_full_root_diagnostic.py
```

製品の追加依存・モデルfallback・dummy likelihoodは導入していない。
元bundle／manifest、過去の測定を保持する。公開・remote作成・pushは行っていない。
