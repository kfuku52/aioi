# FreeRate `+R` の実装と検証

後続の実行時間と完了率は [FreeRateの探索高速化](free_rate_speed.md) に掲載した。

`+Rk` と `+Rk+I` を、DNAのJC/HKY/GTRとアミノ酸のLG/WAGで使えるようにした。
既定の置換モデルと探索条件は従来どおり。フラグと固定パラメータの例は
[モデルの説明](model.md)にある。

`+R` は `+R4` の別名。MLでは各カテゴリの速度と重みを推定する。
固定モードでは `--free-rate-rates` と `--free-rate-weights` を指定する。
速度の加重平均は、不変サイトを含めても1になる。カテゴリの順番を変えても
尤度は同じで、結果は速度順に出す。速度0や同一速度は許すため、
`+R+I` のゼロ速度成分の内訳や、重なったカテゴリごとの値には一意性がない。
境界と重なりは `parameter_diagnostics.free_rate` に記録する。
既存の枝長、根、樹形、調停の探索に同じ混合尤度を使う。
ML探索は有限予算の局所最適化であり、大域最適解の保証はない。

## 尤度と境界の検証

- 独立のSciPy行列指数とpruningで、5置換モデル×3混合の15条件を照合。
  速度0、同一速度、極小重み、短枝、曖昧文字を含め、最大絶対誤差は
  `1.88e-9` log likelihood。カテゴリの並べ替え、`+R1`と定速、
  `+R1+I`と`+I`、Gammaのカテゴリをそのまま渡した場合も照合した。
- JCとLGのML結果は、出力樹・出力カテゴリを固定して尤度を再現した。
  枝長の一階・二階微分を有限差分で確認し、重みの変更時に
  古い部分尤度を使わないこともテストした。1000葉のWAG+R4+Iでは、
  省メモリのネイティブ実装と独立のBEAGLEが、重み更新の前後で一致した。
- IQ-TREE 2.4.0では同一の枝長と混合を使用し、JC・LGの `+R4` と
  `+R4+I` の4条件すべてで `2.61e-5` 以内（IQ-TREEの出力は小数4桁）。
  LGの同一配列を保持するために `-keep-ident` を指定した。
  IQ-TREEは枝長を固定したままのFreeRate推定を拒否したため、
  IQ-TREEとの照合は固定パラメータに限る。
  [FreeRateの指定形式（IQ-TREE公式）](https://iqtree.github.io/doc/Substitution-Models)

[数値照合の記録](validation/free-rate-20261113/numerical-oracle.json) ·
[ASan/UBSanでの独立照合](validation/free-rate-20261113/sanitize-oracle.json) ·
[CTestの実行記録](validation/free-rate-20261113/test-inventory.json) ·
[1000葉のASan/UBSanテスト](validation/free-rate-20261113/sanitize-large-ctest.txt)

## 比較設計

[事前登録した設計](../benchmarks/free_rate/design.json)で、
Gamma、離散FreeRate、離散FreeRateと28%の不変サイトの3生成則から、
それぞれ独立120家族を作った。各群にJC DNAとWAGアミノ酸を60家族ずつ、
240サイトと600サイトを60家族ずつ含めた。6種、6–12遺伝子の多コピー
家族を使用。遺伝子履歴は転移なし60、まれな転移あり60で、
半数にX1生成機構を適用した。配列生成には独立の連続時間マルコフ過程を用いた。

各家族で同じ配列、種樹、マッピング、配列から得た同一の初期NJ樹を使用した。
固定樹評価では枝長も固定し、通常探索では根・枝長・SPRを探索した。
いずれも調停モデルはaioi DTLXで、配列の速度モデルだけを変えた。
通常探索の上限は各実行1 CPU、180秒、6 GiB、診断込み50万尤度評価、
1探索段階あたり100ラウンド。同じ家族は同時に走らせず、方法順は
家族ごとに乱数で決め、最大8家族をMacで並行した。wallとCPUは実プロセスを計測。
他の検証も同じホストで実施したため、時間はこの条件での比較値。
初期NJの距離補正は既存の共通実装を両データ型に使った。アミノ酸の初期化に
WAG特化の距離を使った場合の性能は、この比較の対象外。

樹の正解はX適用後の生成樹G。方向付き転移T2は両娘が観測された転移で、
移った遺伝子クレード・供与枝・受容枝を照合した。Dは重複の娘クレード対、
Xは生成したX1ブロックの一致を数えた。偽陽性率の分母は転移なしの家族。
樹・イベントの比較は両方の探索が完了した家族に条件づけ、
不完了は別に数える。時間・資源は完了の有無にかかわらず集計した。
対応区間は家族を単位とした5,000回のパーセンタイル・ブートストラップ。

既存の自然転移正例CYP81Qは補助診断とし、公開された方向の採点規則、
配列・マッピング・種樹・初期樹を前の自然HGTパネルから固定した。
サンプル数は1024。1家族なので精度の一般化には使わない。

## 独立360家族の結果

固定樹の全1,440件が成功。表の尤度は同じ初期樹でのFreeRate−Gammaの
平均差。RF・T2・D・Xは通常探索が両方完了した家族で対応させた。
CPU比は同じ家族のFreeRate/Gammaを求めた中央値で、不完了も含む。

| 生成則・比較 | 固定樹 Δlog L ↑ | 完了ペア / 120 ↑ | 根付き ΔRF ↓ | 方向付きT2 F1 ↑ | D再現率 ↑ | X再現率 ↑ | CPU比 ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gamma：G4 → R4 | +0.89 | 90 | 0.0000 | .310 → .310 | .697 → .697 | .265 → .265 | 2.03× |
| Gamma：G4+I → R4+I | +0.66 | 87 | +.0013 | .350 → .350 | .690 → .704 | .212 → .212 | 2.46× |
| FreeRate：G4 → R4 | +3.20 | 92 | 0.0000 | .204 → .204 | .664 → .664 | .257 → .257 | 2.51× |
| FreeRate：G4+I → R4+I | +2.73 | 85 | −.0017 | .253 → .250 | .665 → .665 | .129 → .097 | 2.80× |
| FreeRate＋不変：G4 → R4 | +7.77 | 81 | +.0080 | .137 → .130 | .588 → .588 | .133 → .133 | 2.72× |
| FreeRate＋不変：G4+I → R4+I | +3.07 | 85 | +.0071 | .211 → .205 | .594 → .594 | .205 → .205 | 2.49× |

通常探索はGammaの2モデルで全720件が完了した。FreeRateの2モデルでは
520/720件が完了し、198件partial、2件timeout。failed・missing・invalid
output・メモリ上限超過はいずれも0。partialの197件は評価数、1件は
ラウンド数の上限に達した。固定樹の尤度差は6比較すべてで95%区間が0を
上回った。通常探索では非Gamma群のRF改善・方向付きT2 F1改善を確認できなかった。
FreeRate＋不変群のG4+I→R4+Iでは、転移なしの完了ペアで偽陽性が1家族増えた
（40家族）。同群で制限内に完了して正しい根を返したのはG4+Iが69/120、
R4+Iが43/120。根・RF・T2の対応区間と全家族の実行状態は以下のとおり。

![通常探索の根付きRFと実wall時間](validation/free-rate-20261113/search-boxplots.png)

![RF・根の正解率・方向付き転移F1の対応差](validation/free-rate-20261113/paired-accuracy.png)

箱ひげ図の表示範囲は1.5 IQRのひげから決め、個別点・外れ値は描画しない。
時間は線形軸。集計対象の観測値は、外れ値も含めて統計に使った。アミノ酸とDNAの内訳、転移の
TP/FP/FN、調停前後の樹G・Hと代表調停R、CPU・RSSはデータで確認できる。
非Gamma群のR4は、G4の約7.7万評価・10ラウンド（中央値）から
約18.3万評価・34ラウンドに増えた。非Gamma群のR4+Iでは、
成功85件のうち7件で追加カテゴリの速度が0に近く、24件で速度が近接した。
カテゴリの自由度は配列への適合を上げたが、今回の条件で調停精度まで
改善する証拠はなく、通常探索の既定は変更しない。

[全実行行](validation/free-rate-20261113/simulation-rows.jsonl.gz) ·
[入力と真値](validation/free-rate-20261113/simulation-manifest.json.gz) ·
[対応統計](validation/free-rate-20261113/readout.json) ·
[探索・履歴監査](validation/free-rate-20261113/trace-audit.json) ·
[箱ひげ図PDF](validation/free-rate-20261113/search-boxplots.pdf) ·
[対応差PDF](validation/free-rate-20261113/paired-accuracy.pdf)

## 自然転移の正例：CYP81Q

4条件とも完了し、代表履歴で登録されたゴマからネナシカズラへの方向を
回収した。条件付きサンプル1,024本では、登録された娘クレード対を
転移とする標本が575本（56.2%）。そのうち登録方向は378本
（転移とした標本の65.7%、全標本の36.9%）で、4条件すべて同じ。
+Rは配列対数尤度を約6.90上げたが、この転移への支持は同じだった。

| 配列モデル | 配列log L ↑ | wall（秒）↓ | CPU（秒）↓ | 合計尤度評価数 ↓ |
|---|---:|---:|---:|---:|
| LG+G4 | −5001.145 | 12.58 | 12.55 | 63,617 |
| LG+G4+I | −5001.145 | 12.35 | 12.15 | 56,982 |
| LG+R4 | −4994.243 | 96.16 | 94.23 | 401,144 |
| LG+R4+I | −4994.243 | 148.94 | 146.13 | 445,910 |

[CYP81Qの方向別支持と計測値](validation/free-rate-20261113/CYP81Q-summary.json) ·
[入力ハッシュと方向ラベル](validation/free-rate-20261113/CYP81Q-manifest.json)

## 再実行

依存関係は既存の自然HGTおよび調停ベンチマークと同じで、NumPy、SciPy、
Biopython、Matplotlibを使う。aioiのネイティブビルドには不要。
コマンドはリポジトリのルートから実行する。CYP81Qを使う場合は
既存の検証用ZIPのハッシュが設計と一致する必要がある。

```sh
python benchmarks/free_rate/study.py /tmp/aioi-r-study --aioi build-reference/aioi
python benchmarks/free_rate/study.py /tmp/aioi-r-plant --aioi build-reference/aioi --plant
python benchmarks/free_rate/readout.py /tmp/aioi-r-study/rows.jsonl /tmp/aioi-r-figures
python benchmarks/free_rate/trace_audit.py /tmp/aioi-r-study /tmp/aioi-r-trace.json
python reference/verify_free_rate.py --aioi build-reference/aioi \
  --iqtree /path/to/iqtree2 --output /tmp/aioi-r-numerical.json
```

`fair_compare.py --aioi build-reference/aioi` の結果と独立監査は
[常設5手法比較](five_method_comparison.md)にある。
