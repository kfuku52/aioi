# Intel向けBEAGLE compact tip・AVX改良

2026-10-25、単独測定版0.1.8-dev。**Intel Xeon 6966P-C・CPU1で固定仕事の計算時間を13.0%短縮し、完全推論では既存AAの2条件で3.0〜3.9%短縮、peak RSSを11.3〜13.1%削減した。** DNAの完全推論はほぼ横ばいだった。GeneRaxとのIntel上の同条件比較は今回行っておらず、同等速度に達したことを示す結果ではない。

[機械可読の根拠](validation/intel-beagle-compact-20261025.json)、[登録条件・再現用driver](../benchmarks/intel_beagle_compact_20261025/README.md)、[実測source hash](validation/intel-beagle-compact-20261025/measured-source.json)。元の作業ツリーの未コミット変更を混ぜず、main `0ac8c26f4b2db20b79852f0f8eee50ebf7823f6f` から独立worktreeで実装した。この初回測定はcommit/push前に行った。main統合後の配布検証は別のsource checkpointとして記録する。

## 採用した変更

* 全compressed patternが確定状態のtipを`beagleSetTipStates`で渡し、partial配列を省く。曖昧状態・欠損を含むtipは既存partial表現を保持する。単一葉rootはroot積分用partialを一度だけ用意する。
* 既存の独自20状態AVXにstate/partial演算を追加。genericと同じeven/odd加算順、FMAなし。重なる入出力は既存generic演算を使う。runtime AVX検出と既存scalar経路を維持し、AVX-512やApple Silicon固有の最適化は追加しない。
* 固定BEAGLEの`setTipStates`を生成overlayで修正。再設定時の旧領域を解放し、確保失敗時は旧状態を保持してC APIのOOMを返す。元archiveは変更しない。
* RHEL8で見つかったCPU pluginの`pthread_create`未解決を、plugin自身の`Threads::Threads`リンクで修正。同じ前提修正を比較元にも適用し、高速化に数えない。

通常は`AIOI_ENABLE_COMPACT_TIPS=ON`。`OFF`で従来の全tip partial表現を選べる。公開API・モデル・候補順・評価予算・停止規則は維持する。

## Intelの比較条件

SHIROKANEの割当compute host `node-2f398`（Intel Xeon 6966P-C、GenuineIntel、SMT1）、RHEL8.10、GCC13.2.0、Release。1 CPUにaffinity固定、1 warmup pairと交互順5 measured pairs、各process120秒上限。AVX/AVX2/AVX-512対応CPUだが追加kernelは256-bit AVXだけを使う。両engineは同一compiler/flagsとGCC runtime RPATHを使い、globalな`-march=native`やFMAは使わない。ビルド・テストは別host `node-d614e`。他利用者の共有nodeとfilesystem負荷は制御していない。

baselineの数値コードは上記commitを固定し、threadリンクだけを両者共通の前提として足した。本番CPUの型番・割当コア数は未指定で、この1機種・CPU1から他条件の倍率を予測しない。元の大規模native共有経路（alignment taxa>=1000）の主要計算は今回の対象外である。

## 固定仕事

8/32/100 taxa、100/512 sites、DNA GTR+G4+IとAA LG+G4+I、平衡/ladder、全枝変更/NNI候補の24条件。288/288 process success、240 measured process＝120 pairs、48 warmups、scientific/work checksum差0、partial/failed/timeout/missing/not-run各0。変異後の同じ仕事量を比較し、行列設定や初期化を除いたinner時間とwhole-process時間を区別した。

| 条件群 | 条件数 | inner時間比（改良/比較元、条件中央値の幾何平均） |
|---|---:|---:|
| DNA、全枝変更 | 6 | 0.8879 |
| DNA、NNI候補 | 6 | 0.9298 |
| AA、全枝変更 | 6 | 0.8309 |
| AA、NNI候補 | 6 | 0.8344 |
| 全条件 | 24 | **0.8698** |

whole-process時間比の同じ集計は0.9113（8.9%短縮）。全24条件の中央値がinner・processとも改善し、最も小さいinner改善は2.7%。全条件のmedian peak RSS比は1以下。登録した「集計5%以上改善・条件別5%超の悪化なし・RSS10%超増加なし」を通過した。[全条件・反復値](validation/intel-beagle-compact-20261025/fixed-v4-summary.json)、[全288枠](validation/intel-beagle-compact-20261025/fixed-v4-attempts.json)。

compactだけの先行V3は288/288成功・数値一致だったが、inner集計1.1143、最悪条件1.9818で不採用。AA state/partialがscalarへ移ることを修正したV4が今回の採用品である。V4では長いAA32/100のNNI反復数を両engine同じに短縮し、24条件は維持した。V3との絶対時間比較や倍率の掛け算はしない。[不採用V3も保存](validation/intel-beagle-compact-20261025/fixed-v3-summary.json)。

## 完全推論

事前登録した既存DNA100-site最大gene条件`inside:dtlx-03-eta0-n100`（20 genes）をDL/DTL/DTLX、既存AA8/16をDLで実行した。ML、SPR半径5/K24、最大100 rounds、総評価上限500000（探索499971と最終予約）、seed0。入力・手法は速度や精度を見て選んでいない。60/60 success、50 measured process＝25 pairs、10 warmups。科学JSON・最終樹・trace・評価回数はwarmupも含め全30組一致した。partial/failed/timeout/missing/not-run各0。

| 条件 | baseline wall中央値 s | 改良 wall中央値 s | 対応wall比の中央値 | peak RSSの対応比 |
|---|---:|---:|---:|---:|
| DNA DL | 1.0778 | 1.0749 | 0.9938 | 1.0000 |
| DNA DTL | 0.5502 | 0.5501 | 1.0022 | 1.0000 |
| DNA DTLX | 2.8108 | 2.8508 | 1.0129 | 1.0000 |
| AA8 DL | 13.3020 | 12.8388 | **0.9699** | **0.8872** |
| AA16 DL | 26.1989 | 25.1059 | **0.9610** | **0.8688** |

wall比は各対応組の比から求め、別々の中央値の比と混同しない。AA8のmedian peak RSSは28.684→25.445MiB、AA16は71.063→61.734MiB。DNAの約±1%差は小さく、高速化の証拠として扱わない。5反復・AA2入力の記述値であり、一般のAA/DTL/巨大familyを代表する推定ではない。[反復比](validation/intel-beagle-compact-20261025/whole-v4-summary.json)、[全60枠とCPU/RSS](validation/intel-beagle-compact-20261025/whole-v4-attempts.json)。

追加の`--profile-timing`診断は各条件1回で、主計時の反復へ加算していない。exclusive時間でAA8/16の`sequence_evaluate`は3.147→2.642s / 10.331→9.233s、`edge_outside`は4.215→4.204s / 6.354→6.335s。改良後のoutsideは全体の31.9% / 24.5%を占める。次の改善対象はnativeの枝準備・outsideとedge評価であり、このBEAGLE変更だけでその仕事は減らない。親子で重なるinclusive時間は合算していない。

## 検証と限界

Intel Release 58/58、compact-OFF/SIMD-OFFのIntel control 53/53、macOS Release＋開発用reference 72/72。曖昧/欠損、singleton/subtree root、zero/tiny branch、Gamma/I、モデル変更、NNI/root/rollback、workspace解放、独立pruning、枝微分を確認した。新しいraw state/partial検査はmissing sentinel・alias・partitionも含めbit一致を要求する。OOM注入後の旧owner保持・再試行・128回置換も確認した。補助Ubuntu x86_64（AMD EPYC7713、GCC13.3.0）でDebug-O1 ASan/UBSan/LSanの関連13/13が通過し、halt-on-error・detect-leaksを有効にした。これはLinuxの正しさの検証でありIntelの速度値には使わない。[検証記録](validation/intel-beagle-compact-20261025.json)。

最初のIntel baselineは54/55で、CPU pluginのthreadリンク不備が判明し修正後55/55。初期compact試作のsingleton root失敗も修正してから全確認をやり直した。IntelでのASan実行は仮想shadowがSGE制限に達して中断（accounting exit152、maxvmem40.001T、maxrss1.246G）。`.exit`ファイルの0は完了証拠にせず、未完了ログを保持する。異なるphysical/virtual要求のretryはsubmissionで拒否され、scheduler制限の回避はしていない。

通常native buildにPythonは不要。macOSの再配置installは空PATHで実際の配列尤度評価を通過し、元installの科学結果と一致した。IntelのLinux再配置配布、物理的なpre-AVX CPU、AVX-512、複数worker、本番機種そのものの計測は未検証である。

既存の五手法比較も実installed candidateで新規更新した。macOS科学回帰としてstanding112入力/20family＝560成功、AA2入力＝9成功/1 timeout、過去timing再利用0。独立監査570 execution key/inventory、1138 RF、341 fresh固定状態が通過。原仕様bundle21 hashes、frozen baseline2037ファイルも維持した。AA16 aioi-DTLXの60秒timeoutを除外せず記載し、5手法共通success組はstanding112/112、AA1/2。共通wall上限は同じ消費CPU時間・評価回数を意味しない。[全五手法readout](five_method_comparison.md#intel-compact-20261025)。

## 0.1.11-devの統合・配布検証

最新main `13b0270`の変更を保持して統合し、0.1.11-devに更新した。通常62/62、reference込み75/75、Debug-O1 ASan/UBSan62/62、installed version契約と既存五手法560/560が通過した。初回の入力参照エラーは保存し、入力をハッシュ照合して配置したretryで同じ配布entrypointを通した。元のIntel速度値は単独0.1.8-devの結果として保持し、統合後の倍率には転用しない。[配布検証](validation/intel-beagle-push-20261025.json)。
