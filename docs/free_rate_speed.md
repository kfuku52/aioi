# FreeRate の探索高速化

前回の [FreeRate 比較](free_rate_benchmark.md) では、同じ評価上限で
`+R4` と `+R4+I` の通常探索720件のうち200件が完了しなかった。
プロファイルでは、DNAの診断例で枝長探索が全体の約3分の2を占めた。
CYP81Qの `LG+R4` では、枝長探索55.1秒、配列モデルのパラメータ推定32.0秒
（全体98.2秒）。受理された樹形変更は3回で、パラメータ更新は91回あった。
多くの後半ラウンドでは、尤度増分が100万分の1 nat前後でも候補全体を再走査していた。
[計測の内訳](validation/free-rate-speed-20261113/baseline-timing-profile.json)

FreeRateのML通常探索では、根・樹形の候補が改善せず、連続パラメータを
更新してもjoint対数尤度の増分が0.001 nat以下のとき、更新後の状態で候補を
再評価し、既存の枝長付き追加探索まで進める。そこで改善する根や樹形があれば
探索を続ける。見つからず連続パラメータだけが改善したときは、最良の評価済み状態を
返し、`search.stop_reason` を `free-rate-small-continuous-gain` と記録する。
この終了条件は探索スケジュールの変更で、最終尤度の差も採否に含めた。
許容差の事前登録と比較対象を下記に保存した。
[探索の事前設計](../benchmarks/free_rate_speed/search_design.json)

遷移行列は有効枝長の完全一致で再利用し、Q・頻度・固有系が変わると破棄する。
速度ゼロのカテゴリは、枝長試行の前にパターンごとの確率を一度計算する。
可逆行列の周辺頻度の比も再利用する。明示メモリ制限下では追加キャッシュを使わない。
行列とゼロ速度のキャッシュだけの48件の再実行では、モデル、樹、調停、
尤度、評価回数、探索ログ、終了状態が全件一致した。CPU中央値の短縮は1.4%だった。
[キャッシュ単独の比較](validation/free-rate-speed-20261113/matrix-and-zero-cache-summary.json)

同じ計測区間で旧版と最終版を交互に実行した24家族では、
CPU時間比の中央値が +R4で0.545、+R4+Iで0.374だった。
完了数は +R4で14→23、+R4+Iで15→24。
[再実行の計測結果](validation/free-rate-speed-20261113/development-summary.json)

## 比較条件

前回の360家族から、試作の計測に選んだ24家族を除いた336家族を再実行した。
このうち事前プロファイルに使った4家族は、確認比較から別途除いた。
確認比較はGamma 111、FreeRate 111、FreeRateと不変サイト110の計332家族。
両版で同一の配列・初期樹・種樹・マッピングと探索オプションを使った。
1 CPU、180秒、6 GiB、診断込み50万尤度評価を上限とした。
比較対照は前回の未変更FreeRateバイナリによる保存済み実行。
CPU時間、実wall時間、最大RSSはプロセス実測。実行日は同日で、ホスト上の負荷は
計測区間で異なる。主比較はCPUと尤度評価回数を用い、wallの比は参考値とした。
精度は両版で完了した同じ家族、完了率と資源は全試行を対象にした。
CYP81Qと24家族では、両バイナリを同じ計測区間で交互に実行した。

## 確認比較332家族

| 指標 | +R4 旧版 → 新版 | +R4+I 旧版 → 新版 |
|---|---:|---:|
| 制限内完了 ↑ | 246/332 → 330/332 | 240/332 → 332/332 |
| CPU中央値（秒）↓ | 6.32 → 3.66 | 8.68 → 4.02 |
| wall中央値（秒）↓ | 9.10 → 5.27 | 11.64 → 6.02 |
| ピークRSS中央値（MiB）↓ | 12.38 → 12.17 | 13.57 → 13.59 |
| 完了し、正しい根を返した家族 ↑ | 130 → 177 | 123 → 179 |
| 方向付き転移F1 ↑ | .221 → .225 | .275 → .276 |
| 重複再現率 ↑ | .639 → .635 | .648 → .645 |
| X再現率 ↑ | .231 → .231 | .185 → .196 |

CPU時間は家族ごとの比の中央値で42.2%と52.2%短縮した。
新版では+R4の2件がpartial、+R4+Iは全件完了した。failed、missing、timeout、
メモリ上限超過は新版の両モデルで0。旧版では+R4が86件partial、+R4+Iが90件partial、
2件timeoutだった。精度の対応比較は246と240家族。根付きRFの平均差は
それぞれ +0.00081、−0.00046。転移なし家族の偽陽性は39→38（122家族）と
35→35（114家族）だった。全体では事前の精度基準を満たした。
生成則別では、重複再現率の95%区間がGamma生成の+R4+Iと不変サイトを
含む生成の+R4で−2ポイントを下回る可能性を含んだ。

両版が完了した比較で、joint対数尤度が0.01 natを超えて下がったのは
+R4が6/246家族（最大0.058 nat）、+R4+Iが0/240家族（最大0.0044 nat）。
旧版partialで新版完了した家族のうち、旧版の途中出力から0.01 natを超えて
下がったのは+R4が44/84、+R4+Iが38/90だった。
代表調停のイベント配置まで一致したのは、両版完了のうち226/246と222/240。
探索停止による個々の推定結果への影響は、家族別監査に記録した。

![CPU・wall時間と完了率](validation/free-rate-speed-20261113/search-speed.png)

時間は線形軸で、箱ひげ図は1.5 IQRのひげを表示する。外れ値も統計には含めた。
[全実行行](validation/free-rate-speed-20261113/confirmation-rows.jsonl.gz) ·
[集計と対応区間](validation/free-rate-speed-20261113/confirmation-summary.json) ·
[樹と代表調停の監査](validation/free-rate-speed-20261113/history-audit.json) ·
[対照のハッシュ](validation/free-rate-speed-20261113/control-provenance.json) ·
[図のPDF](validation/free-rate-speed-20261113/search-speed.pdf)

## CYP81Q

登録された転移方向は両モデルの新版で回収した。条件付き標本での方向支持は
前回の完了結果と同じ378/1,024本だった。

| モデル | 旧版 → 新版の探索尤度評価数 ↓ | 新版のCPU / wall（秒）↓ |
|---|---:|---:|
| LG+R4 | 401,077 → 166,927 | 49.1 / 75.4 |
| LG+R4+I | 445,843 → 173,335 | 63.0 / 114.8 |

`+R4` の同じ計測区間における旧版のCPU / wallは100.9 / 154.4秒だった。
`+R4+I` の旧版は、ホスト上で他の計測と並行した2回とも180秒で終了した。
表の旧版評価数は前回の完了結果。再計測では新版がCPU 61.9秒、wall 73.8秒で完了した。
[再計測の全試行](validation/free-rate-speed-20261113/CYP81Q-rows.jsonl.gz) ·
[追加再計測](validation/free-rate-speed-20261113/CYP81Q-repeat-rows.jsonl.gz)

## 再実行

`ORIGINAL` は前回の `benchmarks/free_rate/study.py` が作成した
`simulation` と `plant` を含むディレクトリ。`BEFORE` は前回の実行物、
`AFTER` はこの版の実行物を指す。

```sh
python benchmarks/free_rate_speed/run.py "$ORIGINAL" /tmp/aioi-r-confirm --aioi "$AFTER"
python benchmarks/free_rate_speed/readout.py "$ORIGINAL" /tmp/aioi-r-confirm /tmp/aioi-r-summary.json
python benchmarks/free_rate_speed/plot.py "$ORIGINAL/simulation/rows.jsonl" /tmp/aioi-r-confirm/rows.jsonl /tmp/aioi-r-speed
python benchmarks/free_rate_speed/replay.py "$ORIGINAL" /tmp/aioi-r-replay --baseline "$BEFORE" --candidate "$AFTER"
python benchmarks/free_rate_speed/replay.py "$ORIGINAL" /tmp/aioi-r-plant --baseline "$BEFORE" --candidate "$AFTER" --plant-only
```
