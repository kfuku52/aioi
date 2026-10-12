# aioi 最適化後の比較

68 independent histories, 140 inputs, 618 serial commands.

計算・探索の主なボトルネックを修正し、未使用データで比較を完了した。新版の主比較140/140入力は成功し、50種4入力も17.9〜24.1秒で完走。旧版は32種1入力・50種4入力が60秒で打ち切りとなった。

GTRとGTR+G4の平均RF精度は両比較相手と同等で、旧版との対応付き時間比は0.2390/0.2813（約4.2/3.6倍高速）、GeneRaxとの比は0.5418/0.8055だった。ただし32種・50種はGeneRaxより約30%・51%遅い。50サイト・scale .3ではRF 0.1633対0.1233でGeneRaxが優れ、欠測や一部event-rate条件にも精度差が残る。全条件の優位や、統計的な識別限界の解消は達成していない。

各条件を独立に評価する。精度は反復数を増やしても独立標本を増やさず、family単位で対応付きbootstrapを行う。区間は探索的95%区間で多重比較補正はしない。時間比は両者が完走した入力の幾何平均。打切りや部分結果を成功として混ぜない。

| 条件 | 完走 aioi / 旧版 / GeneRax | RF aioi / 旧版 / GeneRax | 時間比 aioi / 旧版 | 時間比 aioi / GeneRax |
|---|---|---|---|---|
| event-rates:high-duplication:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0437 / 0.0437 / 0.0437 | 0.8151 | 0.4901 |
| event-rates:high-loss:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.2500 / 0.2500 / 0.1667 | 0.7336 | 0.6686 |
| event-rates:high-transfer:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0518 / 0.0518 / 0.0518 | 0.7229 | 0.6138 |
| event-rates:high-turnover:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0387 / 0.0387 / 0.0208 | 0.7127 | 0.6290 |
| event-rates:low-loss:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0263 / 0.0263 / 0.0000 | 0.7914 | 0.4957 |
| event-rates:low-transfer:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0208 / 0.0208 / 0.0625 | 0.9302 | 0.5290 |
| information:0.05:2000:NJ | 8/8 / 8/8 / 8/8 | 0.0317 / 0.0317 / 0.0317 | 0.7850 | 0.3779 |
| information:0.05:250:NJ | 8/8 / 8/8 / 8/8 | 0.1092 / 0.1092 / 0.0954 | 0.8043 | 0.5753 |
| information:0.05:50:NJ | 8/8 / 8/8 / 8/8 | 0.2888 / 0.2888 / 0.2774 | 0.9301 | 1.3744 |
| information:0.3:2000:NJ | 8/8 / 8/8 / 8/8 | 0.0179 / 0.0179 / 0.0179 | 0.7426 | 0.3751 |
| information:0.3:250:NJ | 8/8 / 8/8 / 8/8 | 0.0840 / 0.0840 / 0.0762 | 0.6440 | 0.5235 |
| information:0.3:250:random | 8/8 / 8/8 / 8/8 | 0.0840 / 0.0840 / 0.0840 | 0.5755 | 0.7150 |
| information:0.3:50:NJ | 8/8 / 8/8 / 8/8 | 0.1633 / 0.1633 / 0.1233 | 0.7054 | 0.7600 |
| information:1.2:2000:NJ | 8/8 / 8/8 / 8/8 | 0.0485 / 0.0485 / 0.0663 | 0.7317 | 0.5230 |
| information:1.2:250:NJ | 8/8 / 8/8 / 8/8 | 0.1162 / 0.1251 / 0.1240 | 0.7680 | 0.7721 |
| information:1.2:50:NJ | 8/8 / 8/8 / 8/8 | 0.1316 / 0.1550 / 0.1657 | 0.8480 | 1.3512 |
| sampling:missing-detection:0.3:250:NJ | 6/6 / 6/6 / 6/6 | 0.0486 / 0.0486 / 0.0278 | 0.7449 | 0.5111 |
| size:16 | 4/4 / 4/4 / 4/4 | 0.0000 / 0.0000 / 0.0000 | 0.5178 | 0.5626 |
| size:32 | 4/4 / 3/4 / 4/4 | 0.0118 / 0.0093 / 0.0048 | 0.1963 | 1.2961 |
| size:50 | 4/4 / 0/4 / 4/4 | 0.0216 / — / 0.0216 | — | 1.5093 |
| substitution:GTR | 6/6 / 6/6 / 6/6 | 0.0208 / 0.0208 / 0.0208 | 0.2390 | 0.5418 |
| substitution:GTR+G4 | 6/6 / 6/6 / 6/6 | 0.0000 / 0.0000 / 0.0000 | 0.2813 | 0.8055 |
| substitution:JC+G4 | 6/6 / 6/6 / 6/6 | 0.0556 / 0.0556 / 0.0556 | 0.4616 | 0.6823 |

RFの3列は、旧版との完走対応組とGeneRaxとの完走対応組が異なる場合がある。組別の母数・平均・区間はsummary.jsonを参照する。

![Comparison](../benchmarks/results/generax-optimized-final-heldout/comparison.png)

図のRFは新版/GeneRaxの共通完走組。時間は各比較相手との対応組と95%区間で、旧版50種は完走0件なので表示しない。[描画スクリプト](../benchmarks/results/generax-optimized-final-heldout/render-comparison.py)からsummary.jsonを使って再描画できる。

旧版は同じ入力と同じ時間・評価回数・SPR半径で再実行した。GeneRaxは独立した公式Debugビルド（-O3、assert有効）、CPU1worker。モデルの率の意味、転送先、探索アルゴリズム・停止基準は一致しないため、双方の生joint scoreを精度順位として使わない。

Statuses: {'success': 613, 'timeout': 5}. Higher GeneRax candidates under aioi's fixed final parameters: 0.

Raw results, run arguments, timings, parameter estimates, independent verification and provenance are retained in benchmarks/results/generax-optimized-final-heldout/.

## 解消した実装上の問題

| 以前の問題 | 修正した処理 | 検証 |
|---|---|---|
| 種数増加でreconciliationの完全再計算が支配 | ゼロ転送は種樹のpostorderで厳密解、DTLは誤差証明付きNeumann反復。条件を満たさない場合は同じ方程式をdense LUで解く。転送先和を線形集約し、F部分木を再利用 | 50種を含むdense参照との一致、極小crown確率、保守的境界でのdense経路 |
| SPR/枝長試行の配列pruning再計算 | 依存関係付きBEAGLE/native partial cache、正しい全scaler再集約、解析的枝勾配/Hessian、Gamma混合のスケール事前計算 | 10,000 move/rollback、独立pruning、極小Gamma/+I確率 |
| GTR/Gammaの座標単独更新と初期Qが探索経路に影響 | DNAパラメータの同時BFGS＋Brent、初期DNA適合後に樹形探索 | 相関最適化の解析解、80件の予算中断・状態復元、最終Qを固定した再評価 |
| shortlistsとパラメータ更新後の探索取りこぼし | 現在木のパラメータ収束後にjoint/sequence/reconciliation候補のunionを全面枝最適化。更新後の候補・根を再採点 | 新コホートでGeneRax最終木の固定φ再評価。以下の件数は一つの診断であり大域最適性の証明ではない |
| 重複する追加開始のコスト、完了した主探索後の予算不足 | 適合Qでsequence seed、短い固定φ probe。重複する樹形または主探索実測コストより少ない残予算かつprobe改善なしの追加本探索は開始前に見送り | skipをJSONに明示、共有上限遵守、開始済み本探索の上限到達は終了6のまま |

正規化された確率モデル・目的関数・ML境界は変えていない。GeneRaxコードの製品へのコピー・リンクや、真の木に基づく結果選択は行っていない。
開発用26件は26/26成功した（[回帰検証](../benchmarks/results/generax-optimized-development-mixture/validation.json)）。この時間はsanitizer等と重なる場合があり、公平な性能比較には使わない。

## 対応付き推定の不確実性

RF差は aioi−GeneRax、時間比は aioi/GeneRax。負のRF差と1未満の時間比がaioiに有利。区間はfamily単位の探索的95%bootstrapで、4〜8 familyの小さい層もある。

| 条件 | 完走対応組 | RF差 [95%区間] | 時間比 [95%区間] |
|---|---|---|---|
| information:0.3:250:NJ | 8/8 | 0.0078 [0.0000, 0.0234] | 0.5235 [0.4809, 0.5719] |
| substitution:GTR | 6/6 | 0.0000 [0.0000, 0.0000] | 0.5418 [0.4314, 0.6962] |
| substitution:GTR+G4 | 6/6 | 0.0000 [0.0000, 0.0000] | 0.8055 [0.6313, 0.9744] |
| substitution:JC+G4 | 6/6 | 0.0000 [0.0000, 0.0000] | 0.6823 [0.5302, 0.9014] |
| size:16 | 4/4 | 0.0000 [0.0000, 0.0000] | 0.5626 [0.4411, 0.7289] |
| size:32 | 4/4 | 0.0069 [0.0000, 0.0208] | 1.2961 [1.0491, 1.6012] |
| size:50 | 4/4 | 0.0000 [0.0000, 0.0000] | 1.5093 [1.2920, 1.7411] |
| sampling:missing-detection:0.3:250:NJ | 6/6 | 0.0208 [0.0000, 0.0625] | 0.5111 [0.4347, 0.6021] |

## 公平性・再現条件

最終実装・実行ファイル・依存ライブラリを固定してからseed 20261047のデータを生成した。旧expandedおよび中間optimizationコホートは今回の開発用とし、未使用データとして再利用していない。最終コホート結果を見て実装を調整していない。

比較は同じMac/CPU・1worker、同じアラインメント/種樹/対応表/初期木・枝長、同じDNA/ASRVクラス、同じ初期D/L/T、SPR半径5、60秒wall limit。aioi新版・旧版は50万試行・各本探索100 rounds・K24。主比較はserialで、baseline NJは5回反復して実行順を各位置へ循環させ、中央値を使った。ビルドや参照検証を主測定と同時に実行していない。time(1)による子プロセス時間もsummary.jsonに残している。

転送先集合、率の単位/正規化、root/origin、ascertainment、ML境界、探索/停止規則は両ツールで異なる。したがって同一の尤度実装の競争ではなく、同一データ・資源条件での真の木の回復と時間の比較である。生のツール間joint scoreは順位づけに使わない。

生成はAsymmeTreeのdated D/L/T履歴で、少なくとも可視Dを1件、DTLでは可視Tも1件含む条件とコピー数条件で選別した。除外315件と全履歴を保存している。この選別集団の結果であり、全実データを代表する無作為標本ではない。連続Gamma(alpha=.4)を生成し両者G4で近似、GTRは頻度(.4,.1,.2,.3)・交換率(1,4,1,1,3,1)。欠測はrho=.6でコピーごとに適用した。
同一family内の配列長prefix・枝スケール・初期木・繰り返しを独立標本として数えない。欠測率既知のaioi_rho、X追加、sequence seed無効は別の補助比較。タイムアウト/部分結果を成功やRF=0として扱わない。四分木は40コピー以下でexact、それ以上は一様20,000標本とMCSEを保存する。

## 正しさと残る限界

保存結果について、独立RF照合1226件、最終パラメータ固定再評価441件、SciPy配列尤度313件を検証した。最大配列尤度差は8.73e-11。schema、traceの非減少、反復の木のbyte一致、入力・実行ファイル・nativeソース・原本SHAも照合済み。
GeneRax最終木および真の木280候補をaioi最終φ固定で評価し、うち確率ゼロ14件を明示した。GeneRax候補の尤度がaioi自身を1e-6超上回る例は0件。別の枝長・φ・未探索木で改善しないことを証明する結果ではない。
GeneRaxよりunrooted RFが悪い入力は11件あり、ケース一覧はsummary.json/accuracy_lossesにある。短い配列・飽和・観測コピー不足・undated近似・率と枝長の相関による限界は、計算キャッシュの修正だけでは解消できない。今回の既知rho補助比較は、真の検出確率を与えても一様に精度が上がらないことを示した。局所ML・樹形候補・追加開始はheuristicで、大域最適性や全条件でのGeneRax優位超えを保証しない。
1000種/10000配列、AA/codon、FreeRate、dated inference、traceback、checkpoint/resume、並列化、クリーンOS/他プラットフォームの受入は未達。今回の改善を仕様全体の完成や最大規模対応と呼ばない。

Native CTest 7/7、数値67,535項目、ASan/UBSan 7/7、Python数学参照を含む8/8が成功。Python/Rust/nwkitを通常build/runtimeから呼ばず、移設inferもPATH=/nonexistentで成功した。原本21 manifest・22 ZIP byte照合を保持する。詳細は[実装状況](implementation_status.md)と[数値方針](model.md#exact-numerical-accelerations-2026-10-11)。

最終aioi SHA-256: `62a9812e180cdbce5370123a987f7a848c0b2ee33888829198aa3296c9e3674c`。raw結果、プロトコル、ハッシュ、source snapshotは[保存ディレクトリ](../benchmarks/results/generax-optimized-final-heldout/)。再実行手順は[benchmark README](../benchmarks/generax/README.md#native-optimization-revision)。


## 追加開始・X・欠測・パラメータの診断

最終主比較140入力で、固定φ probeが主探索と同じunrooted topologyへ戻った例は41件、追加本探索を開始した例は48件、予算見積りで未開始の追加本探索を見送った例は3件だった（[配分記録](../benchmarks/results/generax-optimized-final-heldout/search-allocation.json)）。すべて共有試行上限を守る。primaryが完了したからといって、開始済みalternateの上限到達を成功に変更する処理はない。

補助比較のbaseline NJ/random計16入力では、sequence seedを無効にしてもRFは同じだった。off/on時間比はNJ 0.6119、random 0.6871なので、適応配分後も追加開始の相対コストは残る。他のデータで改善を見つける可能性があるため、今回の結果だけから既定の追加開始を全廃する判断はしない。`--sequence-seed off`は明示的な選択として残す。

X追加はNJの8入力でRF同じ、randomの8入力では1入力で悪化し、時間比X/defaultは1.31/1.43。これはX生成データではなく、今回もDTLXの優位は示さない。モデルを暗黙にDL/DTLへ変更して勝率を上げる処理は入れていない。

欠測6入力で真のrho=.6を与えてもunrooted RF平均は0.0486で既定rhoと同じ、root正解率も1/6で同じだった。rooted RFは0.15998対0.18379へ減ったが、quartet errorは0.03102対0.02496へ増えた。追加情報が一様な精度改善を保証する結果ではなく、既知rho版をGeneRaxとの主比較へ混ぜない。

Gamma推定は0.3276〜0.4905、生成alpha=.4に対するRMSE 0.0517（12入力）。GTR頻度RMSE中央値は0.0161（12入力）。DNAパラメータ境界到達は0件だが、DTL主入力の転送率ゼロは20/73件ある。同じfamilyのprefixを含む数であり独立例数ではない。条件付きrateスライスは他のパラメータを固定した診断で、profile尤度や信頼区間ではない。1 familyから相関した率・枝長・根を推定する識別問題は未解消である。
