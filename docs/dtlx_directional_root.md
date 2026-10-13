# 根候補間の方向別inside再利用

2026-10-14。旧版は凍結した `build-lu-batch/aioi`（90f5e7d）、
新版は `build-directional-root/aioi`。独立最終検証のLU8バッチ処理を維持し、
探索側の根候補間の再計算を減らす。

## 実装と境界

`RootInsideReuse` は一つの根走査と一つのDTL率generationを借用する。
二分根を抑制した無向gene treeに対し、(node, 除外する隣接node)で表す有向辺の
component inside Fを保存する。根に直接つながるnodeの除外先は、根の反対側の子である。
内部Fはηのdouble bit列をキーに含め、leaf Fはηに依存しない。
shape tokenも確認し、各候補の無向edge layoutとmapped-tip配置を照合する。
別樹形・別mapped-tip配置では保持値をすべて破棄し、通常の再計算に戻る。
枝長変更ではundated reconciliationのFは変わらない。

訪問・評価された方向だけを遅延保存する。全候補の木や未評価のinsideを事前生成しない。
候補・左右のoperand・X1項と分母・solver tolerance・評価課金・tie/改善判定は従来通り。
従来のcanonical F cacheがあれば、その数値的provenanceを優先する。
新しい保持値は、従来の64 MiB / 4096 entries cacheの一括消去を越えて再利用できる。
root Fとraw Bは追加の方向別保持対象にしない。

方向別保持はFIFO **128 MiB / 8192 entries** の独立上限を持つ。
`working_memory_bytes()`は保持値・key・metadata等を含む保守的見積りで、
従来cacheとの共有値を重複計上する場合がある。外部peak RSSとは区別する。
通常終了・評価上限・例外のscope終了で方向別値を解放する。
`with_parameters()`は独立したsolverと空のcacheを持ち、別率へ流用しない。
新規sequence pruningとfresh uncached batched dense LUによる最終照合を保持する。
最終検証のreference backendは方向別保持を利用しない。
CLIの `solver.root_directional_cache` にhit/store/eviction/peakと上限を記録する。

## 正しさ

Release／数学参照 **33/33**、ASan／UBSan native **20/20** が通過した。
追加 **31,644 checks**、方向別hit **1,366,972** は197根×η0/.2/.3/.5/1の反復、
同一種コピー、zero/nonzero transfer、origin、検出率、dense scalar独立照合、
枝長変更、率generation・NNI・mapped-tip変更、中断時の解放を検証する。
許容log-score差は1e-9。既存inside-cacheのlegacy同値テストも維持する。
追加12組／24 CLI実行でDL／DTL／DTLX、JC／GTR+G4、rooted／unrootedと
conditional root JSONが従来と一致した。
test/reference/benchmark-off通常ビルドはPythonを探索せず、空環境・PATH=/nonexistentで
80試行auto-DTLXが検証済みpartial（終了6）を返した。

## 試験設計

source／binary／libraryとoriginal bundleを凍結後、seed2026122001で
16独立family／104入力を生成した。pure-X1 4、DTLX 8、MSC 4、100／500 sites、
既知η0/.15/.3/.6、同じNJ開始、CPU1 worker。
DTLX採用はコピー数6～24と観測種数4以上のmetadataだけを使い、精度で選ばない。
MSCのη真値は未定義。

同workは探索59971＋診断最大28＋独立最終検証1、計60000の上限を用い、
実際の評価数、推定状態、木とtraceも照合する。
同時間は104入力×2反復×2版の2秒portfolioで、計数上限
[256,1024,4096,16384,65536,262144]を同順で再起動する。
起動・初期化・fit・探索・最終照合・診断・出力・中断も時間／RSSに含める。
時間内に完全出力した検証済み結果から最高の自身のobjectiveを選び、truthを使わない。
共有時間上限は実消費時間や評価回数の一致とは異なる。
η、sites prefix、反復を独立familyとして数えず、family平均と5000回の対応付き
family bootstrapを用いる。

1000種／1000葉の返却試験は同じbalanced topology／mappingの3配列反復であり、
3独立の進化familyではない。60秒内の完全・有限・独立検証済み出力だけを返却に数える。
32試行prefix、全1997根、固定木evaluate、計1024上限MLを別の母数で示す。
prefixは初期評価1＋31根評価、32番目の根は予算判定で未評価となる。
全根panelは初期評価1＋1997根＋最終照合1の1999計数。
終了6はpartialで、全根を評価してもη・枝・樹形のML収束を意味しない。

## 同じ評価回数

208実行は **184 success / 24 partial / 0 timeout / 0 failed**。
104/104組で実際の評価数、推定値、科学状態、木bytesとtrace bytesが一致した。
最終scoreの最大差は **0**（事前許容差1e-7）。
resource項目 `parameter_diagnostics.DTL_rate_cache_peak_accounted_bytes` は比較から除外し、
旧新の値を全入力で別保存する。他のfit/search診断は比較に残す。
solverのhit/join/solve計数は性能情報として別に検証する。

新版／旧版wall比は中央値 **1.024115**、family幾何平均 **1.028102**、
対応付きfamily bootstrapの探索的95%区間 **[1.020317,1.036173]**。
この小規模入力群では約2.8%の時間増加があり、高速化は確認されていない。

## 同じ2秒予算

416/416 portfoliosが返却し、記録overrunは0。

| family平均 | 旧版 | 新版 | 新−旧の探索的95%区間 |
|---|---:|---:|---:|
| η MAE（12 known-η families） | 0.276015 | 0.276015 | [0,0] |
| 正規化unrooted RF（16 families） | 0.075070 | 0.075070 | [0,0] |
| 全portfolio peak RSS MiB | 7.826355 | 7.894653 | [-0.007935,0.157166] |
| wall秒 | 0.621059 | 0.634151 | [0.009162,0.017420] |

η・樹形精度は保持され、改善は確認されていない。メモリ削減も確認されていない。
早期収束する入力は2秒を使い切らない。過去の別cohortの誤差とは比較しない。

## 1000種・1000葉の60秒返却

固定率D=.02/T=.01/L=.3、η=.3、JC100sites、branch-off、root-support off。
全根走査は **新版3/3返却、29.21～30.07秒**。旧版は **0/3返却、全て60秒timeout**。
全1997根と独立最終照合を完了する。終了6の理由は次のNNI試行時の計数上限であり、
automatic-η／枝／樹形ML収束を確認した結果ではない。

32試行prefixも新版3/3、16.72～17.17秒、旧版0/3。
固定木evaluateは両版3/3、ML計1024上限は両版1/1のpartial。
MLは初期枝最適化で停止し、根・ηprofile・樹形の試行に進んでいない。

全根panelの新版peak RSSは約760～773 MiB。
方向別保持は3994 entries、計上 **81,126,128 bytes（約77.4 MiB）**、eviction0であり、
128 MiB上限内に収まる。大きなプロセスpeakは、全根走査後に計数上限を確認する前の
`nni_neighbors(current)`による全NNI木の生成も含む。別段階でtimeoutした旧版RSSとの
差を方向別cache単独の費用とは解釈しない。根単体profileの別測定も併記する。

raw evidence: `benchmarks/results/directional-root-heldout/`。

## 規模別の全status

CLIは32探索試行＋独立最終照合1、固定率／η、branch-off、60秒上限。
22実行は19 partial／2 parser failure／1 timeout。9/9の両版返却条件で推定状態・木・scoreが一致する。
1000葉ladderの高速なfailureは推論完了として数えない。

| species / genes / shape | 旧status | 新status | 旧秒 | 新秒 | 旧peak MiB | 新peak MiB |
|---|---|---|---:|---:|---:|---:|
| 50 / 100 / balanced | partial | partial | 0.025577 | 0.024411 | 8.422 | 8.359 |
| 50 / 100 / ladder | partial | partial | 0.032899 | 0.032278 | 8.328 | 8.156 |
| 50 / 500 / balanced | partial | partial | 0.099945 | 0.101731 | 20.859 | 21.188 |
| 50 / 500 / ladder | partial | partial | 0.094672 | 0.099789 | 22.141 | 22.453 |
| 50 / 1000 / balanced | partial | partial | 0.127687 | 0.143474 | 34.578 | 35.312 |
| 50 / 1000 / ladder | failed | failed | 0.007159 | 0.008260 | 2.656 | 2.656 |
| 8 / 1000 / balanced | partial | partial | 0.049532 | 0.058794 | 29.891 | 30.453 |
| 100 / 100 / balanced | partial | partial | 0.053619 | 0.054450 | 12.500 | 12.406 |
| 500 / 100 / balanced | partial | partial | 0.913220 | 0.904735 | 60.828 | 60.828 |
| 1000 / 100 / balanced | partial | partial | 5.053504 | 5.093546 | 191.891 | 192.078 |
| 1000 / 1000 / balanced | timeout | partial | 60.003456 | 16.638477 | 196.016 | 277.109 |

## 1000種・1000葉の母数とメモリ

| 条件 | 旧60秒内返却 | 新60秒内返却 | 旧秒範囲 | 新秒範囲 | 旧peak MiB範囲 | 新peak MiB範囲 |
|---|---:|---:|---:|---:|---:|---:|
| root-prefix | 0/3 | 3/3 | 60.003–60.007 | 16.721–17.168 | 196.031–196.703 | 261.672–284.125 |
| root-full | 0/3 | 3/3 | 60.005–60.006 | 29.212–30.069 | 196.719–196.859 | 760.297–772.656 |
| evaluate | 3/3 | 3/3 | 13.788–14.223 | 13.662–14.093 | 292.938–293.359 | 260.562–281.578 |
| ML | 1/1 | 1/1 | 43.504–43.504 | 42.987–42.987 | 411.375–411.375 | 430.984–430.984 |

root-prefix/root-fullの旧版は各3 timeout、新版は各3 partial。evaluateは各3 success、MLは各1 partial。
20コマンド・timeoutも含む20 RSS・14完全有限出力を独立に検証。3配列反復は共通樹形／対応であり独立familyではない。
追加診断として旧版prefix32を300秒上限で完了させた。実測86.874945秒、294.484 MiB、同33計数・score差0・木／trace一致。
この追加返却は60秒返却率に算入しない。primaryの全resultファイルhashが診断前後で不変である。
異なるmodulo7対応の全1997根単体は確認実行1/1 timeout、60.004330秒、184.000 MiB。
その最初の追加実行は完了assertの前にcollector objectを保存しなかったため、正確なwall／exitは欠測。
60.00秒の異常終了raw logと不完全記録を保存し、上記の確認実行でstatusを取り直した。欠測を成功に置き換えない。
この条件はsequence／NNI／独立最終照合を含まないため、全CLIとの差分を正確なphase RSSとして引かない。

## 根尤度単体とprofile

同じ新coreで方向別再利用off/on、fixed-rate32根、species/gene balanced・modulo7対応。
各条件はpaired warmup1＋測定2反復、新プロセス。36実行は33 success／3 timeout、15返却pairで同32評価・score一致（1e-7）。
下表は測定2反復の外部wall中央値であり、sequence／最終照合／MLを含まない。

| species / genes | 旧off success / timeout | 新on success / timeout | 旧秒中央値 | 新秒中央値 | 旧peak MiB範囲 | 新peak MiB範囲 |
|---|---:|---:|---:|---:|---:|---:|
| 50 / 100 | 2 / 0 | 2 / 0 | 0.053721 | 0.054122 | 3.953–3.984 | 4.031–4.125 |
| 100 / 100 | 2 / 0 | 2 / 0 | 0.219150 | 0.219354 | 6.453–6.453 | 6.516–6.594 |
| 500 / 100 | 2 / 0 | 2 / 0 | 0.326843 | 0.314034 | 37.938–37.969 | 38.094–38.141 |
| 1000 / 100 | 2 / 0 | 2 / 0 | 1.708394 | 1.691184 | 119.281–119.500 | 119.438–119.453 |
| 50 / 1000 | 2 / 0 | 2 / 0 | 0.074314 | 0.086959 | 6.359–6.375 | 6.797–6.812 |
| 1000 / 1000 | 0 / 2 | 2 / 0 | 60.004971 | 38.716470 | 182.797–182.984 | 183.938–184.062 |

profileはprimaryと混ぜない追加6実行、3 success／1 partial／2 timeout。
modulo7の1000/1000再利用on32根は38.411812秒、5437 joins、59193方向別hits。
保持41,213,048 bytes、owned見積り59,377,465→scope後18,124,465 bytes、RSS183.938 MiB。
recipient aggregationのinclusive35.633786秒、linear solve35.484529秒。両者は重複するので加算しない。
iterative6437、dense0、fallback0、residual拒否0。差し引きによるrecipient集計の明示和経路が重い条件で、
方向別再利用だけでは全根60秒内を保証できない。native1000/100では保持追加があってもhits0／joins903は同じで、速度差は小さい。

## 5手法と保存

共通112入力／20family、各60秒上限・CPU1 workerの固定regression suite。
新epoch全560はsuccess／新規測定、GeneRaxも今回は過去時間を再利用していない。
測定日時は全手法2026-10-14 08:10:29～08:14:23 JST、macOS27.0.1 arm64／Apple M2 Max。
同じ記録条件でも測定日の負荷・熱状態の一致を保証しない。単一反復であり速度の一般的優位を主張しない。
cache確認は560/560完全inventory再利用、新規推論0、key・status・metrics・wall・RSS不変。
独立auditはRF1120、native schema336、GeneRax DL/DTL contract224、inventory560。
前回からnative336推定状態・木／traceが一致し最大score差0、GeneRax224科学metricも一致する。
初回の全560はauditとの一部重なりのため主時間から除外し、全体を新epochで再測定した。初回・cache・旧studyは全て保存する。
[5手法表](five_method_comparison.md)と実装状況を更新した。

## 再現

```sh
export PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python
python3 benchmarks/generax/directional_root_study.py setup benchmarks/results/new-directional-study
python3 benchmarks/generax/directional_root_returns.py run benchmarks/results/new-directional-study
python3 benchmarks/generax/directional_root_study.py run benchmarks/results/new-directional-study
python3 benchmarks/generax/directional_root_study.py analyze benchmarks/results/new-directional-study
python3 benchmarks/generax/directional_root_returns.py analyze benchmarks/results/new-directional-study
python3 benchmarks/generax/directional_root_verify.py benchmarks/results/new-directional-study
python3 benchmarks/generax/directional_root_profile.py benchmarks/results/new-directional-study
python3 benchmarks/generax/fair_compare.py --aioi build-directional-root/aioi \
  --directory benchmarks/results/new-five-directional --timing-epoch new-serial-epoch
```

旧版／新版／kernel／generatorの実行パスはstudy冒頭で明示する。既存directoryは上書きしない。
通常製品はPython・msprime・DendroPyを使わない。数学oracleとsimulation／audit専用の開発依存である。
原本bundleとSHA manifest、historical結果を保持する。remote／push／publicationは実施しない。
