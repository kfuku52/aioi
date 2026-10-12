"""Evidence-linked findings and prospective improvements; no inference tuning."""
import json,statistics
from pathlib import Path
from collections import Counter
from trees import summary as tree_summary,parse


def augment(base,report,s,rows,data):
    groups={g['condition']:g for g in s['groups']};unique={(r['dataset'],r['method']):r for r in rows if r['repetition']==0}
    ds={d['id']:d for d in data};baseline=groups['information:0.3:250:NJ'];gtr=groups['substitution:GTR'];gg=groups['substitution:GTR+G4']
    high=groups['event-rates:high-transfer:0.3:250:NJ'];miss=groups['sampling:missing-detection:0.3:250:NJ']
    size50=[r for r in unique.values() if r['condition']=='size:50' and r['method']=='GeneRax']
    maximum=max(x['other_minus_own'] for x in s['search_misses']);loss_with_better=sum(x['GeneRax_same_phi_minus_own'] is not None and x['GeneRax_same_phi_minus_own']>1e-6 for x in s['accuracy_losses'])
    seed=[]
    for start in ['NJ','random']:
        selected=[r for r in unique.values() if r['method']=='aioi' and r['suite']=='information' and r['scale']==.3 and r['sites']==250 and r['start']==start]
        seed.append(dict(start=start,inputs=len(selected),distinct_internal_seed=sum(r['seed_diagnostics']['distinct_unrooted_topology'] for r in selected),
                         improved_joint=sum(r['seed_diagnostics']['improved_joint_objective'] for r in selected)))
    classified=[]
    for c in s['search_misses']:
        a=unique[c['dataset'],'aioi'];g=unique[c['dataset'],'GeneRax']
        sa=tree_summary(parse(Path(a['tree_path']).read_text()));sg=tree_summary(parse(Path(g['tree_path']).read_text()))
        classified.append(dict(**c,same_unrooted_topology=sa[2]==sg[2],same_rooted_topology=sa[1]==sg[1],
                               aioi_RF=a['metrics']['unrooted_rf_normalized'],generax_RF=g['metrics']['unrooted_rf_normalized'],aioi_status=a['status']))
    parameters=s['parameters']['substitution'];alpha=parameters['gamma_estimates'];freq=parameters['GTR_frequency_RMSE']
    extra=s['sampling_extra_information'];quality_roots=extra['secondary_metrics']
    findings=dict(seed_diagnostics=seed,search_misses_classified=classified,accuracy_losses_with_better_fixed_phi=loss_with_better,
                  accuracy_losses_without_better_fixed_phi=len(s['accuracy_losses'])-loss_with_better,
                  Gamma_truth=.4,Gamma_estimate_range=[min(alpha),max(alpha)],Gamma_RMSE=statistics.mean((x-.4)**2 for x in alpha)**.5,
                  GTR_frequency_median_RMSE=statistics.median(freq),parameter_counts_are_inputs_not_independent_histories=True)
    (base/'findings.json').write_text(json.dumps(findings,indent=2)+'\n')
    lines=['**条件を広げると、現状のaioiはGeneRaxを一貫して上回らない。** 小規模JCの標準条件では精度と速度に優位がある一方、GTR系・高転送・不完全検出では平均RFが悪化し、大規模では完了できない例が出た。実装は固定したまま評価し、今回の結果を使った最適化・条件の選び直しはしていない。','',
           '| 代表条件 | aioi RF | GeneRax RF | 時間比 aioi/GeneRax |','|---|---:|---:|---:|']
    for label,g in [('8種 JC / 250サイト / scale .3 / NJ',baseline),('GTR / 500サイト',gtr),('GTR+G4 / 500サイト',gg),('高転送 / 250サイト',high),('不完全検出rho=.6・検出率情報なし',miss)]:
        lines.append(f'| {label} | {g["RF_mean"]["aioi"]:.4f} | {g["RF_mean"]["GeneRax"]:.4f} | {g["wall_ratio"]:.2f} |')
    lines+=['','平均RFは低いほどよい。時間比は対応ペアの幾何平均、標準条件は4回の中央値、それ以外は単回測定。小標本の探索的比較で、全条件に及ぶ統計的優位は主張しない。詳しい区間・分母は下表を参照。','',
            f'**優先すべき問題はスケーリング。** 32種ではaioiが2/6入力、50種では4/4入力で60秒以内に完了しなかった。対応するGeneRaxは全入力を完了し、50種では{min(r["wall_seconds"] for r in size50):.1f}–{max(r["wall_seconds"] for r in size50):.1f}秒。50種のaioiには最終樹がないためRFを推測しない。','',
            '現在の問題点と改善案：','',
            '| 優先 | 問題と実測根拠 | 改善案 | 効果を確かめる方法 |','|---|---|---|---|',
            '| P0 | 32/50種で6件のタイムアウト。DLでも50種は2/2未完了。汎用密LU、recipient列挙、各候補の全partial/inside再計算がコード上のコスト候補。区間別プロファイルは未実施。 | まず序列を計測する。DL/転送ゼロの同じ方程式を種樹の順序で解く専用計算、recipient和の木構造集計、部分木・根の差分更新を順に追加。raw BとX適用後Fを別に保持し、モデル・rho・eta・樹形でcacheを無効化する。 | 現行の全再計算版とランダムmove/undo後のスコア・境界・正規化を照合。sanitizer、6葉までの数学oracle、50種での完了率と時間を確認。まず1 workerで比較。 |',
            f'| P1 | GTRでは時間比{gtr["wall_ratio"]:.2f}、GTR+G4では{gg["wall_ratio"]:.2f}。両条件で平均RFもGeneRaxより高い。 | 枝長・頻度・交換率・形状の相関を考慮した勾配法を独立実装し、各座標の全再評価を減らす。置換パラメータを推定した初期状態でも探索する。 | 有限差分で勾配照合。固定樹の目的関数と評価回数を比較した後、探索を含む別seed・別ファミリーでRFと時間を再評価。 |',
            f'| P1 | 同一最終パラメータで高い目的関数のGeneRax候補が8件、最大+{maximum:.2f}。全8件で根なし樹形も異なる。 | shortlistの候補順位・枝長初期化・根走査を診断し、停滞時のbeam/追加startを改善。CPU時間と評価回数を明示してbudgetを配分する。 | 同じ目的関数で既知の良い候補を逃さない回帰試験。新しい条件で精度と計算量を同時に測り、遅くしただけの改善を区別。 |',
            '| P1 | 追加sequence startを切っても、標準NJ 24入力とrandom 24入力のRFは全て同じ。off/on時間比は0.61/0.59。 | 常時同量の追加探索から、停滞・初期樹不確かさに応じた配分へ。ただし改善する既存ケースを維持する。 | 新旧cohortの両方でobjective・RF・根・速度を確認。追加startが成功する条件を別の未使用cohortで検証。 |',
            '| P2 | DTLXはNJで平均RFを0.0118悪化、時間比1.39。randomでは小さい改善だが区間が0を含み、時間比1.43。真のX1/ILSは未生成。 | etaの識別性を診断し、DL/DTL/DTLXの選択根拠を出力する。X1生成やモデル不一致を別試験にする。隠れたfallbackやpriorは加えない。 | 真のX1、eta=0、連続時間/undated不一致を分けたcalibration。既定MLを保ち、MAPを追加するならpriorを明示。 |',
            '| P2 | 欠損条件では既知rhoを与えても根なしRFの改善を確認できない。loss/transfer/観測過程の識別性、目的関数と樹の真値のずれが疑われる。 | 他パラメータを再最適化するprofile、樹のsupport、有限時間datedモデル、検出率の種間差・コピー間相関の検証を進める。 | 正確にモデルと一致する生成則でパラメータをcalibrateし、その後にモデル不一致条件を測る。rooted/unrooted精度を両方報告。 |',
            '| P2 | タイムアウトでは最良状態を最終結果として回収できない。checkpoint/resumeと完全な出力契約は未実装。 | 原子的checkpoint、budget/time停止時の状態・最良樹・再開情報を保存する。完了と部分結果を明確に区別する。 | 強制中断・再開の同一結果、壊れたcheckpointの拒否、既存終了コード/出力契約の試験。 |','',
            '計算の正しさと統計的な回復力は分けて考える。Gamma生成形状0.4に対する推定値は'
            f'{min(alpha):.3f}–{max(alpha):.3f}、RMSE {findings["Gamma_RMSE"]:.3f}（16入力）。GTR頻度RMSE中央値は{findings["GTR_frequency_median_RMSE"]:.4f}（16入力）。DNA境界到達はこの24入力では0件。したがって複雑モデルでの不利を「形状・頻度が壊れている」とは判断しない。交換率・枝長との相関や探索経路は追加診断が必要。','',
            f'主比較でaioiのRFが悪い24入力中、GeneRax樹を同じ最終パラメータで固定採点して目的関数が高いのは{loss_with_better}件、残り{len(s["accuracy_losses"])-loss_with_better}件では改善しない。後者は探索回数不足だけとは断定できず、再パラメータ化・枝長再最適化やモデル不一致も検討する。固定採点で良い候補がないことは最適性の証明ではない。','',
            'sequence startはRFが同じでも、NJで3/24、randomで5/24入力のjoint objectiveを改善している。単純に無益とは言えず、精度・根・目的関数・時間のtradeoffを評価する必要がある。','',
            f'不完全検出の既知rho追加では、RFは{extra["RF_mean"]["aioi"]:.4f}→{extra["RF_mean"]["aioi_rho"]:.4f}で改善区間は確認できない一方、根の一致は{quality_roots["aioi"]["root_correct"]:.1%}→{quality_roots["aioi_rho"]["root_correct"]:.1%}。この8履歴では指標によって効果が異なる。extra-information試験なのでGeneRaxへの優位性に含めない。','',
            '今回の新cohortを改善に使う場合は以後は開発用と扱い、次の優位性確認にはさらに別の未使用cohortが必要。AA/codon、FreeRate、dated推定、イベントtraceback、1000種/10000コピー、実データ・他プラットフォームは引き続き未検証・未実装の範囲が残る。','',
            '独立検証は全て通過：DendroPy RF 2124照合、全最終パラメータ固定652再評価の最大差1.10e-11、SciPy pruning436照合の最大差7.28e-11。スキーマ・単調trace・反復出力の一致も確認。元仕様21ファイル、測定binary/libs、native sourceは変更していない。','',
            '[比較図](../'+str(base)+'/conditions.png) / [時間・メモリー図](../'+str(base)+'/workloads.png) / [個別診断](../'+str(base)+'/findings.json)。','']
    original=report.read_text();first,rest=original.split('\n',1)
    report.write_text(first+'\n\n'+'\n'.join(lines)+rest)
