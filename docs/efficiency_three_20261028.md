# 追加効率化3案の検証（2026-10-28）

基準は公開済み`57670f94`（0.1.26-dev）。3案を個別の通常CMake buildで比較した。
各試作は共通の補助構造を含み、compile flagで1案を有効にする。比較対象はその試作実行物全体であり、単一の内部機構だけの寄与率とは区別する。別途採用する件数判定修正は、この共通構造を含まない基準sourceから作成した。
ローカル測定はApple M2 Max/macOS、CPU1、共通lockによる直列実行。共有hostであり専用無負荷hostではない。
Shirokaneの環境確認と追加試験は別の来歴で記録する。旧Intel3領域には依存せず、展開・buildはnode scratch、永続領域は少数の圧縮archiveとlogに制限する。

## 完全推論

LG+G4+I、ML、all roots、SPR5/K24、100rounds/500000評価、seed0、180秒wall上限。各1warmup＋3計時反復。
階層的な合成AA8×256は81patternsへ圧縮され、全patternがRAM内に収まる。従前のrandom AA8×256は256patternsで、48MiB指定時の分割を検査する。
階層合成は20状態・枝ごとの変化確率0.02で生成した。LG過程の厳密simulationや生物学的な精度検証としては扱わない。
後者は、前者が分割を通らないことを確認後、候補の新しい計時前に入力hashと同一条件を追加登録した。元の条件は除外していない。

| 入力 / モデル | 基準 秒 / MiB | 部分木保持 秒（新/旧） | 選択的平均 秒（新/旧） | 自動再配分 秒（新/旧） |
|---|---:|---:|---:|---:|
| 階層AA8/256 / DTL | 0.668 / 10.09 | 0.666 (0.9969) | 0.664 (0.9936) | 0.666 (0.9948) |
| 階層AA8/256 / DTLX | 1.532 / 11.70 | 1.529 (0.9989) | 1.521 (0.9931) | 1.535 (1.0018) |
| random AA8/256 / DTL | 39.501 / 19.06 | 33.501 (0.8435) | 39.660 (1.0104) | 39.831 (1.0152) |
| random AA8/256 / DTLX | 74.728 / 19.38 | 63.292 (0.8411) | 74.689 (0.9957) | 75.653 (1.0120) |

比は対応wall比の幾何平均、秒とRAMはそれぞれの中央値。warmupは性能集計から除外し、出力照合には残す。

## 根探索・率推定のDNA対照

既存50種/100配列/100sites、JC、128MiB、ML、all roots/SPR5/K24、100rounds/10^9評価、120秒wall。各1warmup＋3計時反復。
小さいDTLのscanと固定根prefixだけでは自動再配分が発動しないため、寸法とphase coverageで追加登録した。精度や候補の測定速度による入力選択ではない。AAの集計へ混ぜない。

| モデル | 基準 秒 / MiB | 部分木保持 秒（新/旧） | 選択的平均 秒（新/旧） | 自動再配分 秒（新/旧） |
|---|---:|---:|---:|---:|
| DTL | 10.668 / 39.14 | 10.761 (1.0020); {'success': 3} | 10.678 (1.0008); {'success': 3} | 12.875 (1.1881); {'success': 3} |
| DTLX | 19.469 / 66.05 | 19.579 (0.9962); {'success': 3} | 19.954 (1.0082); {'success': 3} | 23.422 (1.1885); {'success': 3} |

## 大きい入力の完全ML試行

64/128/256配列×1000sitesと64配列×5000sites、64種、同じML/探索設定。各1回、120秒wall上限の記述的試験。
timeoutは打切りであり、完了時間比・科学出力一致・最終RAMを示さない。

| 入力 / モデル | 基準 | 部分木保持 | 選択的平均 | 自動再配分 |
|---|---|---|---|---|
| aa-g128-n1000 / DTL | {'timeout': 1} / 120.02s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s |
| aa-g128-n1000 / DTLX | {'timeout': 1} / 120.00s | {'timeout': 1} / 120.00s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s |
| aa-g256-n1000 / DTL | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s |
| aa-g256-n1000 / DTLX | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s |
| aa-g64-n1000 / DTL | {'timeout': 1} / 120.00s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s |
| aa-g64-n1000 / DTLX | {'timeout': 1} / 120.00s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.00s | {'timeout': 1} / 120.00s |
| aa-g64-n5000 / DTL | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.01s | {'timeout': 1} / 120.00s |
| aa-g64-n5000 / DTLX | {'timeout': 1} / 120.00s | {'timeout': 1} / 120.00s | {'timeout': 1} / 120.00s | {'timeout': 1} / 120.00s |

## 固定評価数のprefix

固定率D=.1/T=.04/L=.2、DTLX eta=.3、固定根、1round/40評価、CPU1、各3対応反復、180秒wall上限。
全体推論の完了時間とは区別する。入力は64種、合成階層AA。比はモデル内の対応比を入力・モデル等重みで集計した。

| 配列×sites | 部分木保持 wall比 / peak比 | 選択的平均 wall比 / peak比 | 自動再配分 wall比 / peak比 |
|---|---:|---:|---:|
| aa-g128-n1000 | 0.9337 / 1.0847 | 0.9964 / 0.9943 | 0.9947 / 0.9774 |
| aa-g2000-n5000 | 0.9876 / 1.1532 | 0.9823 / 1.0200 | 0.9872 / 1.0005 |
| aa-g256-n1000 | 0.9384 / 1.2935 | 0.9831 / 1.0072 | 0.9929 / 0.9862 |
| aa-g64-n1000 | 0.8478 / 0.9509 | 0.9744 / 0.9669 | 0.9964 / 1.0053 |
| aa-g64-n5000 | 1.0023 / 1.1485 | 0.9958 / 1.0234 | 1.0074 / 0.9728 |

## 2000配列×5000AAの配列評価

64種、LG+G4+I、reconciliation none、fixed evaluate、2GiB、各2反復、180秒wall上限。DTL/DTLXの完全MLではない。

| 設定 | wall中央値秒 | peak中央値MiB（範囲） |
|---|---:|---:|
| 基準 | 11.347 | 1162.48 (910.02–1414.94) |
| 部分木保持 | 11.146 | 1319.15 (1225.27–1413.03) |
| 選択的平均 | 11.181 | 1411.62 (1410.03–1413.20) |
| 自動再配分 | 11.334 | 1413.71 (1412.97–1414.45) |

この共有hostのRSSは反復間の変動が大きい。たとえば基準は910–1415MiBであり、2反復の中央値をcache機構単独によるRAM削減効果と解釈しない。

## 検出した件数上限の判定不備と修正

自動RAM計画はbyte上限とは独立にinside cacheの件数を増やす。旧処理は64MiB超だけを拡張予算と扱い、件数だけが4096超になった場合もplan更新と弱参照metadata掃除を小容量扱いしていた。
共通判定を`bytes > default.bytes || entries > default.entries`へ修正した。数値cacheの割当・モデル・探索順・停止規則は同じ。3案の共通実験scaffoldingを含まない基準sourceから作った独立候補である。
初回探索後、同じ登録DNA条件で新しい1warmup＋3対応反復を行った。以下は独立確認epochだけの集計。

| モデル | 基準 秒 / MiB | 修正 秒 / MiB | 対応wall比 | 完了・科学出力一致 |
|---|---:|---:|---:|---:|
| DTL | 10.833 / 39.17 | 1.956 / 37.23 | 0.1808 | 3/3 |
| DTLX | 19.968 / 66.09 | 7.019 / 59.17 | 0.3545 | 3/3 |

計時ONの別診断では、同じ呼出回数の`dtl_inside_prepare`排他時間がDTL9.568→0.308秒、DTLX13.252→0.538秒。これらの診断時間は通常計時の比へ混ぜない。

| 回帰入力 / モデル | 修正wall比 | peak比 | 完了対応数 / 一致対応数 |
|---|---:|---:|---:|
| timing-complete-gc-v1 / aa-g8-n256 / DTL | 0.9955 | 0.8779 | 3 / 3 |
| timing-complete-gc-v1 / aa-g8-n256 / DTLX | 1.0050 | 1.0080 | 3 / 3 |
| timing-legacy-aa-gc-confirm / legacy-aa-g8-n256 / DTL | 0.9958 | 0.9684 | 3 / 3 |
| timing-legacy-aa-gc-confirm / legacy-aa-g8-n256 / DTLX | 0.9992 | 0.9944 | 3 / 3 |
| timing-prefix-gc-confirm / aa-g128-n1000 / DTL | 0.9786 | 1.0017 | 0 / 3 |
| timing-prefix-gc-confirm / aa-g128-n1000 / DTLX | 1.0046 | 0.9928 | 0 / 3 |
| timing-prefix-gc-confirm / aa-g2000-n5000 / DTL | 0.9991 | 1.0226 | 0 / 3 |
| timing-prefix-gc-confirm / aa-g2000-n5000 / DTLX | 1.0019 | 0.9997 | 0 / 3 |
| timing-prefix-gc-confirm / aa-g256-n1000 / DTL | 0.9920 | 0.9965 | 0 / 3 |
| timing-prefix-gc-confirm / aa-g256-n1000 / DTLX | 0.9868 | 0.8089 | 0 / 3 |
| timing-prefix-gc-confirm / aa-g64-n1000 / DTL | 1.0001 | 1.1162 | 0 / 3 |
| timing-prefix-gc-confirm / aa-g64-n1000 / DTLX | 0.9899 | 0.9404 | 0 / 3 |
| timing-prefix-gc-confirm / aa-g64-n5000 / DTL | 0.9947 | 0.9887 | 0 / 3 |
| timing-prefix-gc-confirm / aa-g64-n5000 / DTLX | 0.9853 | 0.9109 | 0 / 3 |
| timing-large-sequence-gc-confirm / aa-g2000-n5000 / none | 0.9824 | 0.8712 | 2 / 2 |

修正候補と実worktreeの調停coreはbyte一致。entryだけを増やす8MiB/16384件と64MiB/4097件でもdense oracle、通常予算とのbit一致、eta探索、例外後rollback、入れ子予算復元を検査する。candidate frontierと公開Treeの一致、およびentry-only拡張での初回NNI編集の各allocationを失敗させた同じbackendのbit一致復旧も含む。
実worktreeのRelease79 native、installとPATH内にcompiler/Pythonを置かない`--version`を検査。同一coreの独立候補はreference20・ASan/UBSan79を通過し、実worktreeで変更した4つの回帰試験をその固定sanitizer libraryに対して新しくcompile・実行した。成功済みの無関係なsanitizer試験は繰り返さない。
この修正は採用する。元の3案は既定で有効化しない。部分木保持はrandom AA8/256で約16%短縮する一方、大きいprefixのRAMが1.15倍の採用上限を超える。選択的平均には一貫した3%以上の完全推論短縮がなく、自動再配分はDNA完全推論で約20%遅く、RAMも約40%増えた。
DNAの倍率を2000配列へ外挿しない。元の3案をGC修正へ重ねた場合の追加性能効果は、この個別比較の範囲外である。

## 修正後の64配列AA完全ML追加試行

既存64種/64配列/1000AA入力を、元のMac条件（192MiB、100rounds/500000評価、120秒wall）で基準・修正それぞれ新しく1回実行した。修正発見後、追加測定前に入力・全2モデル・条件を登録した記述的試験。

| モデル | 基準 状態 / wall秒 | 修正 状態 / wall秒 |
|---|---|---|
| DTL | {'timeout': 1} / 120.003 | {'timeout': 1} / 120.004 |
| DTLX | {'timeout': 1} / 120.003 | {'timeout': 1} / 120.004 |

基準が打切りの場合に完了時間の倍率を作らない。新たに完了した行はその実行のdense調停検算を含めて監査するが、基準の返らない最終出力との一致を主張しない。他の128/256配列や64×5000AA、2000配列の完全MLは元の未完了・未測定範囲のまま。

## Shirokaneでの追加試行とファイル数

GNU13.2.0/Linux/Xeon、CPU1、64種/64配列/1000AA、LG+G4+I、ML/all roots/SPR5/K24、100rounds/10^9評価、各1回、600秒wall上限。Macの120秒/500000評価条件と別cohortとして扱う。
192MiB条件でRAM監視exit5が発生したため、入力・モデル・探索条件を維持して256MiBへの変更を事前に追加登録した。失敗とtimeoutを除外しない。

| RAM / モデル | 基準 | 部分木保持 | 選択的平均 | 自動再配分 |
|---|---|---|---|---|
| 192MiB:DTL | failed (36.41s, exit 5) | timeout (600.11s, exit 137) | failed (35.75s, exit 5) | failed (35.54s, exit 5) |
| 192MiB:DTLX | failed (43.17s, exit 5) | timeout (600.02s, exit 137) | failed (37.23s, exit 5) | failed (35.30s, exit 5) |
| 256MiB:DTL | timeout (600.11s, exit 137) | timeout (600.11s, exit 137) | timeout (600.11s, exit 137) | timeout (600.11s, exit 137) |
| 256MiB:DTLX | timeout (600.11s, exit 137) | timeout (600.11s, exit 137) | timeout (600.11s, exit 137) | timeout (600.01s, exit 137) |

16枠中6枠が明示的RAM監視失敗、10枠がtimeout。256MiBは8/8が600秒打切りで、完全推論の時間比・最終出力一致は判定できない。192MiBの監視値とwait4由来のpeak値は同じ計測ではないため、返ったpeak値だけで監視失敗を否定しない。
GNU nativeは4候補それぞれ75/75。最初の基準buildは69/70で、test内の条件付き`initializer_list`の寿命不備を発見した。所有する`std::array`に直し、縮約再現はabort134→正常0、全候補で再検査した。
Linuxの小さいASan診断はschedulerの仮想RAM制限でshadow予約に失敗した。Linux sanitizer成功とは扱わず、成功したASan/UBSanはmacOSのもの。
展開・build・実行はnode `TMPDIR`だけで行い終了時に削除した。結果をローカル回収し全checksumを照合した後、この試験の永続領域は`evidence.tar.gz`と`evidence.json`の2ファイル、archive14,579,392bytesへ整理した。別のjob・領域には触れていない。


## 正しさと性能解釈

3案すべてのRelease native79/79、各候補の独立reference20/20、組合せ版のDebug-O1 ASan/UBSan79/79を検査した。macOS LSanは無効。
適応予算31検査、曖昧文字・重み・末尾block・NNI・枝長/model変更・workspace解放、固定profile/微分のbit照合、保持cacheを有効にした確保失敗復旧も含む。
固定仕事のv1/v2診断は保持する。短い調停仕事は起動時間に埋もれたため、v3はv1基準だけを使い0.4秒目標・最大1000passへ校正した。同じpass数を全候補へ適用する。
キャッシュ方針はモデル・探索順・停止規則・評価予算を変更しない。推論JSON・樹・traceの科学項目を独立照合し、RAM計画・cache統計・実行時間は別に保存する。
最終監査v1は、3試作が追加した`stream_partial_cache_bytes`と`adaptive_cache_reclaimed`が既存memory schemaに未登録であることを検出して停止した。このraw schema不適合を削除・成功扱いにはしない。v2監査では、未知項目が正確にこの2つだけであることと型・RAM境界を検査し、共通項目への射影だけを従来schemaで厳密検査する。追加の未採用理由として保持する。採用修正・基準・実worktreeのraw出力と、常設比較のnative出力は元のschemaで検査する。
通常・診断測定のraw production-schema適合は198件、試作の不適合は198件。後者をraw schema成功数へ加算しない。CLIのsuccess状態と、出力形式の適合性は別の検査である。
最初のcomplete runnerはPath変換漏れで推論開始前に停止した。空の旧epochとログを保持し、修正後のv2で全枠を新規実行した。
部分木保持はRAM予約を増やすため、block幅も変わる。固定blockのkernel結果と実際の自動計画による全体時間を分け、部分木保持だけの因果的な倍率へ置き換えない。

## 常設5手法

既存112入力/20family、DNA JC、各1反復、60秒wall上限、aioi500000評価。全候補の実binaryで全5手法を更新した。
同じwall上限は同じ消費時間・CPU・評価数ではない。GeneRaxは今回の共通epoch内だけでexact key/inventory再利用する。

| 実行物 | 手法 | 状態 / 予定 | family平均wall秒 | peak MiB | RF | 再利用 |
|---|---|---|---:|---:|---:|---:|
| 基準 | GeneRax_DL | {'success': 112} / 112 | 0.1753 | 11.27 | 0.129993 | 0 |
| 基準 | GeneRax_DTL | {'success': 112} / 112 | 0.1829 | 11.31 | 0.098071 | 0 |
| 基準 | aioi_DL | {'success': 112} / 112 | 0.2878 | 6.66 | 0.133551 | 0 |
| 基準 | aioi_DTL | {'success': 112} / 112 | 0.2964 | 6.70 | 0.104577 | 0 |
| 基準 | aioi_DTLX | {'success': 112} / 112 | 0.9075 | 8.36 | 0.086614 | 0 |
| 部分木保持 | GeneRax_DL | {'success': 112} / 112 | 0.1753 | 11.27 | 0.129993 | 112 |
| 部分木保持 | GeneRax_DTL | {'success': 112} / 112 | 0.1829 | 11.31 | 0.098071 | 112 |
| 部分木保持 | aioi_DL | {'success': 112} / 112 | 0.2876 | 6.67 | 0.133551 | 0 |
| 部分木保持 | aioi_DTL | {'success': 112} / 112 | 0.2953 | 6.72 | 0.104577 | 0 |
| 部分木保持 | aioi_DTLX | {'success': 112} / 112 | 0.9035 | 8.30 | 0.086614 | 0 |
| 選択的平均 | GeneRax_DL | {'success': 112} / 112 | 0.1753 | 11.27 | 0.129993 | 112 |
| 選択的平均 | GeneRax_DTL | {'success': 112} / 112 | 0.1829 | 11.31 | 0.098071 | 112 |
| 選択的平均 | aioi_DL | {'success': 112} / 112 | 0.2872 | 6.67 | 0.133551 | 0 |
| 選択的平均 | aioi_DTL | {'success': 112} / 112 | 0.2929 | 6.69 | 0.104577 | 0 |
| 選択的平均 | aioi_DTLX | {'success': 112} / 112 | 0.8972 | 8.37 | 0.086614 | 0 |
| 自動再配分 | GeneRax_DL | {'success': 112} / 112 | 0.1753 | 11.27 | 0.129993 | 112 |
| 自動再配分 | GeneRax_DTL | {'success': 112} / 112 | 0.1829 | 11.31 | 0.098071 | 112 |
| 自動再配分 | aioi_DL | {'success': 112} / 112 | 0.2973 | 6.70 | 0.133551 | 0 |
| 自動再配分 | aioi_DTL | {'success': 112} / 112 | 0.3059 | 6.73 | 0.104577 | 0 |
| 自動再配分 | aioi_DTLX | {'success': 112} / 112 | 0.9369 | 8.37 | 0.086614 | 0 |
| 件数判定修正 | GeneRax_DL | {'success': 112} / 112 | 0.1753 | 11.27 | 0.129993 | 112 |
| 件数判定修正 | GeneRax_DTL | {'success': 112} / 112 | 0.1829 | 11.31 | 0.098071 | 112 |
| 件数判定修正 | aioi_DL | {'success': 112} / 112 | 0.2869 | 6.70 | 0.133551 | 0 |
| 件数判定修正 | aioi_DTL | {'success': 112} / 112 | 0.2930 | 6.71 | 0.104577 | 0 |
| 件数判定修正 | aioi_DTLX | {'success': 112} / 112 | 0.9001 | 8.27 | 0.086614 | 0 |
| 実worktree修正版 | GeneRax_DL | {'success': 112} / 112 | 0.1753 | 11.27 | 0.129993 | 112 |
| 実worktree修正版 | GeneRax_DTL | {'success': 112} / 112 | 0.1829 | 11.31 | 0.098071 | 112 |
| 実worktree修正版 | aioi_DL | {'success': 112} / 112 | 0.2865 | 6.68 | 0.133551 | 0 |
| 実worktree修正版 | aioi_DTL | {'success': 112} / 112 | 0.2926 | 6.72 | 0.104577 | 0 |
| 実worktree修正版 | aioi_DTLX | {'success': 112} / 112 | 0.9017 | 8.35 | 0.086614 | 0 |

6実行物で3360/3360成功。新規実行2240枠、同じ共通epochのGeneRax再利用1120枠。再利用した計時日は2026-10-28 JST、同じM2/CPU1/shared host条件で、各候補の実binary・依存物・exact key・出力inventoryを検査した。
この常設比較はRAM上限指定なしのDNA JC条件であり、件数拡張時だけの修正効果を測るDNA128MiB試験とは分ける。

各入力1反復なので数%程度の時間差の有意性は主張しない。

## 全測定の分母

warmupも実行・一致照合の分母へ含める。通常計時と計時ON診断を別行で保持する。

| epoch | 全実行の状態 / 予定 | 科学出力一致対応数 | うち正常終了対応数 |
|---|---|---:|---:|
| profile-dna50-gc-confirm | {'success': 4} / 4 | 2 | 2 |
| profile-dna50-mechanism | {'success': 8} / 8 | 6 | 6 |
| profile-prefix-aa-g64-n1000-mechanism | {'partial': 8} / 8 | 6 | 0 |
| timing-complete-gc-v1 | {'success': 16} / 16 | 8 | 8 |
| timing-complete-v2 | {'success': 32} / 32 | 24 | 24 |
| timing-dna50-gc-confirm | {'success': 16} / 16 | 8 | 8 |
| timing-dna50-gc-v1 | {'success': 16} / 16 | 8 | 8 |
| timing-dna50-v1 | {'success': 32} / 32 | 24 | 24 |
| timing-large-sequence-gc-confirm | {'success': 4} / 4 | 2 | 2 |
| timing-large-sequence-v2 | {'success': 8} / 8 | 6 | 6 |
| timing-legacy-aa-gc-confirm | {'success': 16} / 16 | 8 | 8 |
| timing-legacy-aa-v1 | {'success': 32} / 32 | 24 | 24 |
| timing-prefix-aa-g64-n1000-v1 | {'partial': 24} / 24 | 18 | 0 |
| timing-prefix-gc-confirm | {'partial': 60} / 60 | 30 | 0 |
| timing-prefix-v2 | {'partial': 120} / 120 | 90 | 0 |
| timing-scale-aa-g64-n1000-gc-large | {'timeout': 4} / 4 | 0 | 0 |
| timing-scale-v2 | {'timeout': 32} / 32 | 0 | 0 |

missing/failed/partial/timeout/unavailable/late-output/cache-errorと全分母は[監査JSON](validation/efficiency-three-20261028/summary.json)に保持する。
新しい精度cohort、生物学的優位、2000配列での完全DTL/DTLX ML完走を示すものではない。

[登録・再現手順](../benchmarks/efficiency_three_20261028/README.md)。全raw・source・失敗履歴はデータcheckoutの`benchmarks/results/efficiency-three-20261028/`に保存した。
