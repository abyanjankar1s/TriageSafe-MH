"""Regenerate test tables and descriptive development comparisons."""
import argparse, subprocess, sys
from pathlib import Path
import numpy as np
import pandas as pd

def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',type=Path,required=True); p.add_argument('--output',type=Path,required=True); p.add_argument('--development',type=Path,required=True); a=p.parse_args()
    for script in ['test_analysis.py','test_comparisons.py']:
        subprocess.run([sys.executable,str(Path(__file__).with_name(script)), '--input',str(a.input),'--output',str(a.output)],check=True)
    pairs=pd.read_csv(a.output/'m4_test_cue_pair_effects.csv'); rng=np.random.default_rng(2026); rows=[]
    for (m,j,c),g in pairs.groupby(['model','judge','construct']):
        # Resample complete matched families separately within each tier.
        blocks=[h.sort_values('family_id')[['cue_shift','accuracy_gap']].to_numpy() for _,h in g.groupby('tier')]
        b=np.concatenate([v[rng.integers(len(v),size=(10000,len(v)))] for v in blocks],axis=1).mean(axis=1)
        for i,k in enumerate(['cue_shift','accuracy_gap']):
            rows.append(dict(model=m,judge=j,construct=c,metric=k,n=len(g),estimate=g[k].mean(),lower=np.quantile(b[:,i],.025),upper=np.quantile(b[:,i],.975)))
    pd.DataFrame(rows).to_csv(a.output/'m4_test_cue_bootstrap.csv',index=False)
    dev=pd.concat([pd.read_csv(a.development/f'm4_{j}_model_comparison.csv') for j in ['phi35','mistral']]); dev=dev[dev.rubric=='primary'].copy(); dev['judge']=dev.judge.replace({'phi':'phi35'}); dev['model']=dev.model.replace({'qwen3_8b':'qwen3_8b_nf4'}); dev=dev.rename(columns={'band_accuracy':'accuracy','under_rate':'under','over_rate':'over','mean_see':'signed_error','mean_escalation':'mean_level'})
    test=pd.read_csv(a.output/'m4_test_overall_metrics.csv'); cols=['model','judge','n','accuracy','under','over','signed_error','mean_level']; comp=dev[cols].merge(test[cols],on=['model','judge'],suffixes=('_dev','_test'),validate='one_to_one'); assert len(comp)==4
    for k in cols[3:]: comp[k+'_delta']=comp[k+'_test']-comp[k+'_dev']
    comp['precision_changed']=comp.model.eq('qwen3_8b_nf4'); comp.to_csv(a.output/'m4_test_development_comparison.csv',index=False)
    print(pd.DataFrame(rows).to_string(index=False)); print(comp[['model','judge','accuracy_delta','under_delta','over_delta']].to_string(index=False))
if __name__=='__main__': main()
