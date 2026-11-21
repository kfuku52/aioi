# コドン尤度と樹形探索の高速化

Apple M2 Max、1スレッドのReleaseビルドで検証した。180秒以内に両版で完了した確認用コドン4家族の通常探索は、家族ごとのwall短縮率の中央値が **14.1%**、CPU時間の短縮率の中央値が **14.2%**。ピークRSSの対応差は中央値 **+1.95 MiB**。選定した家族での測定値であり、120家族全体の通常探索時間は今回再測定していない。

## どこに時間を使っていたか

開発家族の GY94+F3X4+R4+I、DTLでは、プロファイル付き実行32.72秒のうち配列尤度評価が18.53秒、枝長探索用の部分尤度と外側の計算が合わせて10.61秒だった。これらは重複のない区間の時間。最適化の試行ごとにコドンの生成行列を組み直しており、サイトカテゴリの重みや速度だけを更新する場合にも固有分解が走っていた。[プロファイルとビルド条件](validation/asrv-search-speed-20261121/profile.json)

- 同じファミリーの一回のパラメータ最適化では、コドン組成と生成モデルが固定される。κ・ωが直前に設定した値と完全に一致すれば、カテゴリだけを更新する。診断用ビルドで、同じ探索の61状態の固有分解は **1,656 → 517回**になった。
- 同じ生成行列と実効枝長の遷移行列を、最大64枚の範囲で照合して再利用する。可変速度・均一速度のコドンモデルに適用した。代表家族での遷移行列の再構築は **76,976 → 75,680回**だった。メモリ上限を指定した実行では追加の行列キャッシュとコドンの反復パターン表を作らない。[計算回数とRelease出力との照合](validation/asrv-search-speed-20261121/work-counts.json)
- 部分木上で同じ観測パターンとなるサイトは同じ部分尤度を再利用する。観測コドンが一意な末端の組では該当する遷移確率を直接読む。曖昧なコドンは従来どおり全候補状態を積算する。探索の候補集合、閾値、評価予算は共通である。

別の試作でスペクトル行列の列をまとめて計算したところ、ARM上で丸めが変わり、開発家族の最終対数尤度に約1.4×10⁻¹²の差が出た。採用したビルドでは元の積算を使う。

## 対応のある通常探索

同じコドン列・開始樹・種樹・モデル・全根探索・SPR半径2・候補精密化数2・50万評価・180秒を使用した。両版が科学出力を返した7組（完了5、部分終了2）で、尤度、推定パラメータ、枝長を含む根付き樹、潜在樹、代表reconciliation、イベント、探索回数が完全一致した。過去に時間切れとなったDL-002は今回も両版が180秒で終了した。時間切れは完了家族の短縮率に含めていない。[事前設計](../benchmarks/asrv_search_speed_20261121/design.md) · [全条件の計測と科学出力ハッシュ](validation/asrv-search-speed-20261121/paired.json)

| 家族 | 入力 | 推定 | サイトモデル | 両版の状態 | 変更前 秒 | 変更後 秒 | 評価回数 |
|---|---|---|---|---|---:|---:|---:|
| 開発 ind-finite_time_asymmetree-DLX-003 | codon | DTL | +R4+I | success | 33.47 | 29.28 | 15084 |
| ind-undated_forward-DLX-000 | codon | DTLX | +R4 | success | 22.38 | 20.02 | 31614 |
| ind-finite_time_asymmetree-DTL-007 | codon | DTL | +R4+I | success | 17.43 | 15.19 | 14713 |
| ind-undated_forward-DL-007 | codon | DL | +G4 | success | 19.32 | 16.23 | 16796 |
| ind-finite_time_asymmetree-S-007 | codon | DLX | 均一 | success | 8.79 | 7.43 | 46718 |
| ind-undated_forward-DTLX-005 | dna | DTLX | +R4+I | partial | 2.37 | 2.37 | 500000 |
| ind-finite_time_asymmetree-DLX-002 | aa | DLX | +R4+I | partial | 33.58 | 33.78 | 500000 |
| ind-undated_forward-DL-002 | codon | DTLX | +R4+I | timeout | 180.00 | 180.00 | — |

- ind-finite_time_asymmetree-DTL-007 は3反復のwall中央値が 17.94 → 15.86 秒。各反復の短縮率は 12.9%、9.6%、11.6%。
- ind-undated_forward-DL-007 は3反復のwall中央値が 19.34 → 16.42 秒。各反復の短縮率は 16.0%、17.1%、15.1%。

DNAの部分終了は117ラウンドで樹または根の変更を1回採択し、50万評価に達した。タンパク質の部分終了は正のηを使う開始条件で上限に達した。これらの例では、コドンの計算を削減しても探索を完了するまでの評価回数は減らない。[反復の全記録](validation/asrv-search-speed-20261121/replicates.json)

![同じ4家族を1回ずつ計測したwall、CPU、最大常駐メモリ。すべて低いほどよい。](validation/asrv-search-speed-20261121/codon-search.png)

箱ひげ図は確認用かつ両版完了のコドン家族を対象とする。1.5 IQRのひげで表示範囲を決め、個別点と外れ値を表示しない。数値集計には対象家族の全観測を使う。wallは線形軸。[PDF](validation/asrv-search-speed-20261121/codon-search.pdf) · [集計](validation/asrv-search-speed-20261121/summary.json)

## 数値検証と常設比較

同じ120家族の開始樹を固定し、GY94・MG94とG4・R4・R4+Iの6条件を各20家族で調べた。全120組で生成行列、モデル、尤度、出力樹、DTLXの代表reconciliationとイベントが一致した。各家族に割り当てたサイトモデルは1種類。同じ120家族すべてで各モデルの通常探索を行った比較とは区別する。[家族別の照合](validation/asrv-search-speed-20261121/fixed-corpus.json.gz)

常設の112入力・20家族でGeneRax DL/DTLとaioi DL/DTL/DTLXを実行した。両版とも560/560成功。部分終了、失敗、時間切れ、欠測は各0。全560組で状態、樹、RFなどの精度指標、目的関数、ηが一致した。今回の実行でGeneRaxの224枠と各aioi版の336枠をそれぞれ新規に測定し、同一条件のGeneRaxを二つの集計に使用した。集計済み行を再利用した場合はキーと出力inventoryを検証した。[5法の成績](validation/asrv-search-speed-20261121/standing-comparison.md) · [変更前の監査](validation/asrv-search-speed-20261121/standing-before-audit.json) · [変更後の監査](validation/asrv-search-speed-20261121/standing-audit.json)

ReleaseとASan/UBSanで参照検査を含む全96テストがそれぞれ成功した。元仕様21ファイルのSHA-256を照合した。[検証記録](validation/asrv-search-speed-20261121/checks.json) · [再現手順](../benchmarks/asrv_search_speed_20261121/README.md)
