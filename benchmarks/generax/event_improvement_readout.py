"""Scientific figures, CSV and Japanese report from the audited held-out study."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import fair_compare as f
from event_improvement_study import BASE,METHODS
from dlx_six_analysis import ratio_interval

LABELS=['GeneRax DL','GeneRax DTL','aioi DL','aioi DTL','DTLX before','DTLX after']
COLORS=['#697680','#89979f','#17628c','#29958b','#ad7832','#8550a0']


def num(x,digits=3):
    if isinstance(x,dict):x=x.get('value')
    return '—' if x is None else f'{x:.{digits}f}'


def ci(x,digits=3):
    return '—' if x['value'] is None else f"{num(x,digits)} [{num(x['ci95'][0],digits)}, {num(x['ci95'][1],digits)}]"


def point(ax,x,y,color,offset=0):
    if x['value'] is None:return
    v=x['value'];lo,hi=x['ci95']
    ax.errorbar(v,y+offset,xerr=[[max(0,v-lo)],[max(0,hi-v)]],fmt='o',color=color,ecolor=color,capsize=3,ms=6,lw=1.4)


def save(fig,path):
    fig.savefig(path.with_suffix('.png'),dpi=180,bbox_inches='tight',facecolor='white')
    fig.savefig(path.with_suffix('.svg'),bbox_inches='tight',facecolor='white');plt.close(fig)


def bins(selectivity):
    result=[]
    for m in ('GeneRax_DTL','aioi_DTLX_before','aioi_DTLX_after'):
        table=selectivity[m];families=[x['family'] for x in table['families']]
        for j,(label,test) in enumerate([('0',lambda c:c==0),('(0, 0.5)',lambda c:0<c<.5),('[0.5, 1]',lambda c:c>=.5)]):
            nn=[];dd=[]
            for family in families:
                ns=[n for n in table['nodes'] if n['family']==family and test(n['confidence'])]
                nn.append(sum(n['removed'] for n in ns));dd.append(len(ns))
            result.append(dict(method=m,bin=j,label=label,nodes=sum(dd),positive_families=sum(x>0 for x in dd),removal=ratio_interval(nn,dd)))
    return result


def render(base,figures_only=False):
    summary=f.read(base/'confirmation/summary.json');selection=f.read(base/'selection.json')
    if summary['audit']['status']!='passed':raise ValueError('Audit must pass before figures')
    protocol=f.read(base/'confirmation/execution/protocol.json');design=protocol['design']
    out=f.ROOT/'docs/figures';evidence=f.ROOT/'docs/validation';out.mkdir(exist_ok=True);evidence.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    iid=summary['panels']['IID'];stress=summary['panels']['DCSstress']
    fig,axes=plt.subplots(2,2,figsize=(13.5,9),layout='constrained')
    for i,m in enumerate(METHODS):
        point(axes[0,0],iid['methods'][m]['events']['T2']['F1'],i,COLORS[i])
        point(axes[0,1],iid['methods'][m]['events']['D']['recall'],i,'#17628c',-.14)
        point(axes[0,1],iid['methods'][m]['events']['X']['recall'],i,'#8550a0',.14)
        point(axes[1,0],summary['selectivity']['IID'][m]['all_families'],i,COLORS[i])
        point(axes[1,1],iid['methods'][m]['wall'],i,COLORS[i])
    for ax,title in zip(axes.ravel(),['A  Strict transfer F1','B  D and X recall','C  Low-DCS duplication removal','D  End-to-end wall time']):
        ax.set_yticks(range(6),LABELS);ax.invert_yaxis();ax.set_title(title,loc='left',fontweight='bold',pad=12);ax.grid(axis='x',alpha=.15)
    axes[0,0].set_xlim(-.02,1.02);axes[0,1].set_xlim(-.02,1.02)
    axes[0,0].set_xlabel('T2 F1 (higher is better →)\nExact gene partition + species placement + direction')
    axes[0,1].set_xlabel('Recall (higher is better →)\nD2: blue; X: purple; model-imposed X zeros shown')
    axes[0,1].plot([],[],'o',color='#17628c',label='D2');axes[0,1].plot([],[],'o',color='#8550a0',label='X');axes[0,1].legend(loc='lower right',frameon=False)
    axes[1,0].axvline(0,color='#7e868c',lw=.8);axes[1,0].set_xlabel('Low-DCS selectivity (higher is better →)\nCov(removal, -DCS), baseline: aioi DTL')
    axes[1,1].set_xlim(left=0);axes[1,1].set_xlabel('Wall time, seconds (← lower is better)\nWhole command; one worker; six timing repeats')
    den=summary['selectivity']['IID']['aioi_DTLX_before']['denominators']
    fig.suptitle(f"Independent confirmation · {iid['families']} IID families · 1,000 sites · 8/16 species",fontsize=15,fontweight='bold')
    fig.supxlabel(f"Family bootstrap 95% intervals. Selectivity: {den['baseline_D_nodes']} baseline D nodes, {den['variable_DCS']} families with variable DCS.\n"
        'Common 60 s wall ceilings do not imply equal consumed time or likelihood evaluations. Posterior/decision cost is included.',fontsize=9)
    save(fig,out/'event-improvement-20261026-overview')
    fig,axes=plt.subplots(2,2,figsize=(14,8.8),layout='constrained');binned={}
    for col,panel in enumerate(('IID','DCSstress')):
        table=summary['selectivity'][panel];den=table['aioi_DTLX_before']['denominators'];ax=axes[0,col]
        for i,m in enumerate(METHODS):point(ax,table[m]['all_families'],i,COLORS[i])
        ax.set_yticks(range(6),LABELS);ax.invert_yaxis();ax.axvline(0,color='#7e868c',lw=.8);ax.set_xlabel('Low-DCS selectivity (higher is better →)\nCov(removal, -DCS); all families')
        ax.set_title(f"{panel} · {den['families']} families / {den['baseline_D_nodes']} baseline D nodes\n{den['variable_DCS']} families with variable DCS",loc='left',fontweight='bold')
        binned[panel]=bins(table);ax=axes[1,col]
        for k,m in enumerate(('GeneRax_DTL','aioi_DTLX_before','aioi_DTLX_after')):
            for item in [x for x in binned[panel] if x['method']==m]:
                x=item['bin']+(k-1)*.22;y=item['removal'];color=COLORS[METHODS.index(m)]
                if y['value'] is not None:
                    lo,hi=y['ci95'];ax.errorbar(x,y['value'],yerr=[[max(0,y['value']-lo)],[max(0,hi-y['value'])]],fmt='o',color=color,capsize=3)
                else:ax.text(x,.03,'N/A',fontsize=8,ha='center',rotation=90,color=color)
            ax.plot([],[],'o',color=COLORS[METHODS.index(m)],label=LABELS[METHODS.index(m)])
        counts=[next(x['nodes'] for x in binned[panel] if x['method']=='aioi_DTLX_before' and x['bin']==j) for j in range(3)]
        ax.set_xticks(range(3),[f'{label}\nn={n}' for label,n in zip(['0','(0, 0.5)','[0.5, 1]'],counts)])
        ax.set_ylim(-.03,1.03);ax.set_ylabel('Removal fraction (↑ more removal)');ax.set_xlabel('Baseline DCS (low ← → high)\nSpecies-overlap confidence, Jaccard');ax.legend(frameon=False,fontsize=9)
        ax.set_title('Better selectivity: high on the left, low on the right',loc='left',fontsize=10)
    # Match covariance scales across IID and stress columns.
    low=min(ax.get_xlim()[0] for ax in axes[0]);high=max(ax.get_xlim()[1] for ax in axes[0])
    for ax in axes[0]:ax.set_xlim(low,high)
    fig.suptitle('Duplication selection · baseline scores fixed before comparing methods',fontsize=15,fontweight='bold')
    fig.supxlabel('DCSstress is a separately reported conditional simulation regime, not extra IID evidence.\nDeletion can reflect topology change or event reclassification; strict true/false D changes are reported separately.',fontsize=9)
    save(fig,out/'event-improvement-20261026-selectivity')
    fig,axes=plt.subplots(1,3,figsize=(15,4.8),layout='constrained')
    for col,(kind,title) in enumerate([('T2','Strict transfer F1'),('D','D2 recall'),('X','X recall')]):
        ax=axes[col]
        for i,m in enumerate(METHODS):
            for j,panel in enumerate(('IID','DCSstress')):
                point(ax,summary['panels'][panel]['methods'][m]['events'][kind]['F1' if kind=='T2' else 'recall'],i,COLORS[i],-.14 if j==0 else .14)
        ax.set_yticks(range(6),LABELS if col==0 else []);ax.invert_yaxis();ax.set_xlim(-.03,1.03);ax.set_title(title,loc='left',fontweight='bold')
        ax.set_xlabel(('F1' if kind=='T2' else 'Recall')+' (higher is better →)')
    fig.suptitle('IID and stress estimates shown separately',fontsize=15,fontweight='bold')
    fig.supxlabel('For each method: upper point = IID (96 families), lower point = DCSstress (24 families). Family bootstrap 95% intervals.',fontsize=9)
    save(fig,out/'event-improvement-20261026-strata')
    if figures_only:return
    f.dump(base/'confirmation/selectivity-bins.json',binned)
    flat=[]
    for panel,p in summary['panels'].items():
        for m,t in p['methods'].items():
            for kind,e in t['events'].items():
                for metric in ('F1','precision','recall','FDR','event_accuracy','candidate_FPR','candidate_accuracy'):
                    x=e[metric];flat.append(dict(panel=panel,method=m,event=kind,metric=metric,value=x['value'],CI95_low=(x['ci95'] or [None,None])[0],CI95_high=(x['ci95'] or [None,None])[1],families=p['families'],TP=e['counts']['TP'],FP=e['counts']['FP'],FN=e['counts']['FN']))
            for metric in ('wall','cpu','RSS_MiB'):
                x=t[metric];flat.append(dict(panel=panel,method=m,event='',metric=metric,value=x['value'],CI95_low=x['ci95'][0],CI95_high=x['ci95'][1],families=p['families'],TP='',FP='',FN=''))
    with (evidence/'event-improvement-20261026-metrics.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(flat[0]));writer.writeheader();writer.writerows(flat)
    for src,name in [(base/'design.json','design'),(base/'selection.json','selection'),(base/'confirmation/summary.json','summary'),
                     (base/'confirmation/execution/protocol.json','protocol'),(base/'confirmation/execution/verification.json','verification'),
                     (base/'data-separation.json','data-separation')]:shutil.copyfile(src,evidence/f'event-improvement-20261026-{name}.json')
    lines=['# DTLXイベント推定の改善と独立確認（2026-10-26）','',
        f"独立確認は {summary['common_families']}/{summary['planned_families']} 家族で全6手法が成功した。IID96家族とDCSstress24家族を分け、各家族1000 sites、8/16種、遺伝子4–16を使う。校正44家族、確認120家族、過去144入力の配列ハッシュ重複は0。",'',
        '![独立確認の主要指標](figures/event-improvement-20261026-overview.png)','',
        '## 実装と校正','',
        '既存の線形η罰則に、根を混合したD2/T2/X支持度と合法履歴の選択を追加した。`conditional`は共有パラメータを固定し、`marginal`は返された1つの非根付きG上で共有D/T/L/ηを根の総和尤度に再適合する。根ごとに別パラメータを最大化した値は混ぜない。非根付き樹形探索自体は従来どおりで、完全な根周辺化探索の実装ではない。',
        '支持度は固定パラメータでのMonte Carlo推定（512 draws、専用seed0）。根の重みは数値尤度から計算する。候補は各根のViterbi履歴で、D2/T2/Xのmacro posterior-Dice surrogateが最大の合法履歴を選び、replayで検証する。全履歴に対するBayes最適解やパラメータ不確実性の積分ではない。',
        '既定のML出力と保存状態は維持し、選択した履歴は`event_inference.reconciliation_document`に保存する。比較では改善後だけこの明示的なcompanion出力を採点した。`aioi reconcile --run`は従来のprimary状態を復元する。',
        f"校正は方式3×λ4の12候補を全44家族で評価し、`{selection['selected']['mode']}`、λ={selection['selected']['penalty']}を事前規則で固定した。校正での再現率制約を満たす判定は **{selection['qualified_on_calibration']}**。主指標はstrict T2 F1、D recall低下許容0.03、X recall低下許容0.05、完了率0.95以上。確認結果での再選択はない。",'',
        '## IID独立データの結果','',
        '| 手法 | T2 F1 [95% CI] | T2 precision | T2 recall | D recall | X recall | wall秒 [95% CI] |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for m,label in zip(METHODS,LABELS):
        t=iid['methods'][m];e=t['events'];lines.append(f"| {label} | {ci(e['T2']['F1'])} | {num(e['T2']['precision'])} | {num(e['T2']['recall'])} | {num(e['D']['recall'])} | {num(e['X']['recall'])} | {ci(t['wall'])} |")
    lines+=['','改善後−改善前の家族ペアbootstrap：','',
        *[f"- {name}: {ci(value)}" for name,value in summary['paired']['IID'].items()],
        '', 'D/Xはstrictなイベント位置・観測gene partitionで照合する。T2は両側が観測され、donor/recipientの方向と種位置も一致する転移。物理的な全転移・全lossの検出率ではない。GeneRaxおよびXを持たないモデルのX recall=0は構造的制約。FPRは選択した負例宇宙に依存するため、ここではTP/FP/FN、precision、recall、FDRを主に出す。',
        '', '## 低confidence duplicationの選択性','',
        'DCSは基準aioi DTLの代表Hにおける子の種集合のJaccard係数。各手法との比較前に固定し、同じgene child partitionのDが消えたかを測る。選択性は家族ごとのCov(removed, −DCS)で、正が低DCS優先を表す。Dが無い家族、DCSが一定、全部削除・全部保持では0。したがって無条件平均と有効な分母を併記する。',
        '', '![DCS選択性と削除率](figures/event-improvement-20261026-selectivity.png)','',
        '| 集団 | 比較 | 選択性 [95% CI] | 基準Dあり家族 | DCS可変家族 | 可変かつ部分削除家族 | 追加TP/FP | 削除TP/FP |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for panel in ('IID','DCSstress'):
        for m in ('aioi_DTLX_before','aioi_DTLX_after'):
            t=summary['selectivity'][panel][m];d=t['denominators'];s=t['strict_changes_vs_DTL']
            lines.append(f"| {panel} | {m} vs aioi DTL | {ci(t['all_families'],5)} | {d['baseline_D_present']}/{d['families']} | {d['variable_DCS']} | {d['variable_DCS_and_partial_deletion']} | {s['added_TP']}/{s['added_FP']} | {s['removed_TP']}/{s['removed_FP']} |")
    lines+=['','選択性の改善後−改善前：IID '+ci(summary['selectivity']['IID']['paired_selectivity_change'],5)+'、stress '+ci(summary['selectivity']['DCSstress']['paired_selectivity_change'],5)+'。DCS分布を見て家族を採否選択していない。stressのD/T/L=.5/.03/.65、η=.35、遺伝子6–16という条件は生成前に登録した。D消失には樹形変化とイベント再分類が含まれ、選択的な偽D削除だけを意味しない。',
        '', '![IIDとstressのイベント回復](figures/event-improvement-20261026-strata.png)','',
        '## TP・FP・FNと実行状況','',
        '| 集団 | 手法 | T2 TP/FP/FN | D TP/FP/FN | X TP/FP/FN | success / planned | その他 |',
        '|---|---|---:|---:|---:|---:|---|']
    for panel in ('IID','DCSstress'):
        for m,label in zip(METHODS,LABELS):
            t=summary['panels'][panel]['methods'][m];triples=[]
            for k in ('T2','D','X'):
                c=t['events'][k]['counts'];triples.append('/'.join(str(c[x]) for x in ('TP','FP','FN')))
            status=t['statuses'];other=', '.join(f'{k}={v}' for k,v in status.items() if k!='success')
            lines.append(f"| {panel} | {label} | {' | '.join(triples)} | {status['success']} / {sum(status.values())} | {other} |")
    lines+=['','## 公平性・検証・限界','',
        '- 同一alignment、species tree、mapping、NJ初期木、JC、seed0、SPR半径5、1 worker、60秒whole-command上限。全手法を各入力の全6実行順位置へ回し、各1 warmupと6反復を新規測定。履歴生成・posterior・復元・出力の全費用を含む。確認timing中はbuild/test/analysisを並走させていない。',
        '- 共通wall上限であり同じ消費CPU・同じ尤度評価数ではない。native primary上限は1千万評価、1000 rounds。companion根尤度評価は別計上し、wall上限を共有する。GeneRaxの確率モデル・停止条件は同一ではなく、生の尤度をツール間順位に使わない。',
        '- 同一macOSホスト。既存の長時間aioi job pid7913は維持したためidle-hostではない。反復と実行順回転で偏りを抑えるが、他負荷や別ハードウェアへの一般化は残る。',
        '- 改善前・改善後・GeneRaxは同じcompilerとRelease `-O3 -DNDEBUG`。GeneRax 2.1.3は上流assert内の必須副作用を保持した別source copyのReleaseを使う。元sourceは変更していない。先行1536条件で標準版と科学出力が一致したパッチを使い、今回のengine/library SHAをprotocolに記録した。',
        '- 最終Release CTest62/62（native52＋参照10）、ASan/UBSan contract2/2と独立posterior確認、既存32条件のprimary科学状態完全一致、新DLX独立尤度5件。D2/T2/X indicator PGFによる88支持度、全root重み、共有φでの根総和目的関数、同seed再現、履歴署名の一致を確認した。',
        '- 種数8/16、最大16genes、JC、生成時ρ=1、指定された離散DTLX生成器という範囲の検証。X1は原因を限定しないdiscordanceであり、ILSや実データ全般の検証ではない。確認120家族のCIは家族再標本化5000回、6時間反復を独立家族に数えていない。複数指標の探索的CIは同時保証ではない。',
        '- 選択性の可変DCS分母が小さい場合、0を含むCIを肯定的な証拠として扱わない。改善が再現しない指標も残し、既定設定は変更していない。',
        '- 初回は追加尤度評価カウンターの不足を修正するため確認636/4320件で停止した（636成功、残り3684は未完了・中断、warmup108/720、receiptなしのrun1件）。精度を調べる前に計数だけ修正し、同じ設計・入力・校正規則で校正と全確認を別ディレクトリへ再実行した。初回の616校正、560 standing、部分確認、実行ファイル、出力、誤分類した最初の集計も元ディレクトリに保存し、最終結果へ時間を混ぜていない。',
        '', '再現例：','', '```sh',
        'python3 benchmarks/generax/event_improvement_study.py generate --directory NEW_BASE',
        'python3 benchmarks/generax/event_improvement_study.py calibration --directory NEW_BASE --before OLD_BINARY --aioi NEW_BINARY',
        'python3 benchmarks/generax/event_improvement_analysis.py calibration --directory NEW_BASE',
        'python3 benchmarks/generax/event_improvement_study.py confirmation --directory NEW_BASE --before OLD_BINARY --aioi NEW_BINARY',
        '# timing完了後',
        'python3 benchmarks/generax/event_improvement_analysis.py confirmation --directory NEW_BASE',
        'python3 benchmarks/generax/event_improvement_readout.py --directory NEW_BASE',
        '```', '',
        'NEW_BASEには生成前にdesign.jsonを登録する。既存ディレクトリの実験を上書きしない。', '',
        '[全指標CSV](validation/event-improvement-20261026-metrics.csv) · [確認summary](validation/event-improvement-20261026-summary.json) · [選択と全校正候補](validation/event-improvement-20261026-selection.json) · [実行条件・engine hash](validation/event-improvement-20261026-protocol.json) · [監査](validation/event-improvement-20261026-verification.json) · [設計](validation/event-improvement-20261026-design.json)',
        '', '常設112入力・20家族の5手法回帰比較は[別のreadout](five_method_comparison.md)に掲載する。確認用の独立データや履歴込み時間と混ぜない。','']
    (f.ROOT/'docs/dtlx_event_improvement_20261026.md').write_text('\n'.join(lines))
    print(json.dumps(dict(figures=3,metrics_rows=len(flat),report='docs/dtlx_event_improvement_20261026.md')))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,default=BASE);p.add_argument('--figures-only',action='store_true')
    o=p.parse_args();render(o.directory.resolve(),o.figures_only)
