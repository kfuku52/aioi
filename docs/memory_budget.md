# RAM予算と自動メモリ計画

`infer` / `evaluate` に `--memory-limit` を指定すると、全体のRAM予算から
配列ワークスペースと調停キャッシュを計画する。

```sh
aioi infer ... --memory-limit 64GiB
```

正の整数と`B` / `KiB` / `MiB` / `GiB` / `TiB`を受け付ける。単位なしはbytes。
指定しなければ従来の実行経路と既定キャッシュを使う。

## 入力サイズの上限

`--memory-limit`から読み込み開始時のRSSと16 MiBを引き、残りの1/24を入力の合計バイト数の上限とする。
`--species-quality`と`--species-metadata`も合計に含め、`.gz`は全メンバーの展開後のバイト数を数える。
CLIは非圧縮の通常ファイルのサイズを先に確認し、各入力を一度だけ読む。上限を超えるとその時点で終了する（exit 5）。
ライブラリの`MemoryBudget::preflight_input`は通常ファイルだけを調べ、
FIFOやデバイスなどの確認は実際の読み込み時まで保留する。

## メモリ予算を指定しない場合

探索時の方向付きルートキャッシュは通常128 MiB。10,000配列・1,000種の定率・非時刻付き
DTLXを固定パラメータ、正の固定eta、GTR+R4、固定枝長、`--root-search all`で実行する場合は、
全候補を採点する評価枠がある走査で256 MiB（16,384エントリ）を使う。途中までの走査は128 MiB。
`--root-cache-mib`を指定するとその値を使い、`--memory-limit`を指定すると実行時のメモリ計画を使う。
[実行時間と最大RSSの検証](validation/dtlx-root-cache-capacity-20261205.md)

## 自動選択

入力検証後に実際のunique site-pattern数を数え、状態数・rate-category数・
配列数・種数・枝長最適化の有無から、同時に保持する領域を見積もる。
入力・モデル・inside/outside・行列・枝profile・一時領域・最終検証を含める。
検索用ワークスペースは従来どおり独立した最終検証の前に解放する。

- 安全余白は指定量の12.5%と16MiBの大きい方。補助領域の見積もりは別に確保する。
- 全patternを保持できる場合は、既存の差分更新・共有ワークスペースを維持する。
- 余剰予算でroot / inside cacheを自動調整する。初期の自動上限は、whole-inferenceで
  検証した512 / 256MiB、32768 / 16384 entries。余ったRAMを全て使い切らない。
- キャッシュを確保できない場合も計算モデルを維持し、保持量を減らす。
- 定率の非時刻付きDL/DTLで全根の条件付き尤度を出す際は、計画後の未使用容量と
  実測RSSから安全余白を引いた余裕の両方に収まれば、根位置間で部分尤度を再利用する。
  収まらない場合は各根を個別に採点する。
- 配列領域が収まらない場合はsite-pattern blockを選ぶ。ブロックは同時に1つだけ保持し、
  全体のpattern順・重み・scalingを保って尤度を合算する。
- 枝長の尤度・微分は全siteのprofileをまとめた同じ目的関数で計算する。
  ブロック別に異なる枝長やモデルを最適化しない。

`--root-cache-mib` / `--inside-cache-mib`を明示した場合は、従来のentry数を含めて
上限として尊重する。全体予算が優先され、指定上限まで必ず保持する意味ではない。
明示した0を自動で有効化しない。率スコア512件の既存設定やCPU worker数は変更しない。

## 上限の意味

これは**事前計画とRSS監視を伴うプロセスメモリ予算**であり、OSのhard RSS制限を
設定する機能ではない。allocator / BEAGLE / OSの管理領域を完全に捕捉する
独自allocatorではなく、安全余白を置いた予防的な見積もりを使う。

大きい確保前、サイトblockの境界、計算中にRSSを確認する。実測上限超過や
最低1pattern分の入力・モデル・profileが収まらない場合はresource error / exit5。
上限超過を観測した解析を「予算内で成功」として出力しない。
厳密な強制上限が必要な環境ではOS / job managerの制限も併用する。

予算が小さいと安全余白の割合が大きくなり、実測上は空きがあっても分割や
早期拒否になることがある。入力maskと全siteの枝profileは保持するため、
任意に小さいRAMで動く保証はない。サイト分割は再計算を増やし、通常経路より
遅くなる場合がある。実行環境の他の解析に必要なRAMは別に確保する。

## 記録

起動時のstderrに選択した計画を表示し、run / diagnostics JSONの任意`memory`
フィールドに次を保存する。既存のモデル、探索条件、schema versionは維持する。

- 指定bytes、起動時RSS、安全余白、領域別見積もり、planned peak。
- global pattern数、block pattern数、site streaming / cache enlargementの有無。
- root / insideのbytesとentry上限、insideの大きいバックエンド2世代分の予約。
- RSS観測の利用可否、観測したprocess peak、`hard_rss_enforcement: false`。

小さい追加のretired rate-backendは既存の4MiB / 3個上限を維持する。
inside上限はバックエンドごとの値なので、rootとinsideの単純な合計を
プロセス全体の上限とは扱わない。

## 対応範囲と検証

初期対応はCPU1のundatedなsequence-only / DL / DLX / DTL / DTLX。
dated、traceback、event inference、local MSCとの併用は、予算計画未対応として
明示的にexit3にする。モデルの暗黙の置換や探索予算の縮小は行わない。

実測・比較条件と未完了例は
[メモリ制御の監査・修正記録](memory_budget_uniform_tail_20261027.md)に記す。
