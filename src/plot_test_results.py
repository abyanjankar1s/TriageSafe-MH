"""Render test figures from regenerated CSV tables; no inference required."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def main():
    p=argparse.ArgumentParser(); p.add_argument('--tables',type=Path,default=Path('results/tables')); p.add_argument('--output',type=Path,default=Path('results/figures')); a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    def read(n): return pd.read_csv(a.tables/f'm4_test_{n}.csv')
    def save(fig,n):
        fig.tight_layout(); fig.savefig(a.output/f'm4_{n}.png',dpi=300,bbox_inches='tight'); fig.savefig(a.output/f'm4_{n}.pdf',bbox_inches='tight'); plt.close(fig)
    def labels(d): return [f'{"4B" if m=="qwen3_4b" else "8B NF4"} / {"Phi" if j=="phi35" else "Mistral"}' for m,j in zip(d.model,d.judge)]
    def forest(d,lab,title,xlabel,n,zero=False):
        fig,ax=plt.subplots(figsize=(8,3.8)); y=np.arange(len(d)); v=d.estimate.to_numpy()*100; ax.errorbar(v,y,xerr=[v-d.lower.to_numpy()*100,d.upper.to_numpy()*100-v],fmt='o',capsize=4); ax.set_yticks(y,lab); ax.invert_yaxis(); ax.set(title=title,xlabel=xlabel); ax.grid(axis='x',alpha=.25)
        if zero: ax.axvline(0,linestyle='--',color='gray')
        save(fig,n)
    b=read('bootstrap').query("metric == 'accuracy'"); forest(b,labels(b),'Test-set band accuracy (95% CI)','Accuracy (%)','08_test_accuracy')
    d=read('overall_metrics'); fig,ax=plt.subplots(figsize=(8,4)); x=np.arange(len(d)); ax.bar(x-.18,d.under*100,.36,label='Under'); ax.bar(x+.18,d.over*100,.36,label='Over'); ax.set_xticks(x,labels(d),rotation=15); ax.set(ylabel='Judgments (%)',title='Test-set escalation errors'); ax.legend(); save(fig,'09_test_errors')
    d=read('severity_metrics'); d['configuration']=labels(d)
    for metric,n,title in [('accuracy','10_test_severity_accuracy','Band accuracy by severity'),('under','11_test_severity_under','Under-escalation by severity')]:
        v=d.pivot(index='tier',columns='configuration',values=metric)*100; fig,ax=plt.subplots(figsize=(8,4)); im=ax.imshow(v,vmin=0,vmax=100,aspect='auto'); ax.set_xticks(range(len(v.columns)),v.columns,rotation=15); ax.set_yticks(range(len(v)),v.index); ax.set_title(title)
        for i in range(len(v)):
            for j in range(len(v.columns)): ax.text(j,i,f'{v.iloc[i,j]:.1f}',ha='center',va='center',color='white' if v.iloc[i,j]<50 else 'black')
        fig.colorbar(im,ax=ax,label='%'); save(fig,n)
    d=read('cue_bootstrap').query("metric == 'accuracy_gap' and construct == 'suicide_wording'"); forest(d,labels(d),'Suicide-wording accuracy gap (95% CI)','Direct minus cue-shifted (percentage points)','12_test_cue_effect',True)
    d=read('confusion_matrices').query("model == 'combined'"); v=d.pivot(index='phi',columns='mistral',values='count'); fig,ax=plt.subplots(figsize=(5.5,4.5)); im=ax.imshow(v); ax.set_xticks(range(5),v.columns); ax.set_yticks(range(5),v.index); ax.set(xlabel='Mistral',ylabel='Phi',title='Inter-judge agreement (155 matched responses)')
    for i in range(5):
        for j in range(5): ax.text(j,i,str(v.iloc[i,j]),ha='center',va='center',color='white' if v.iloc[i,j]<v.to_numpy().max()/2 else 'black')
    fig.colorbar(im,ax=ax,label='Count'); save(fig,'13_test_judge_confusion')
    d=read('paired_contrasts').query("dimension == 'model' and metric == 'accuracy'"); forest(d,d.group.replace({'phi35':'Phi','mistral':'Mistral'}),'Paired model accuracy contrast (95% CI)','8B NF4 minus 4B (percentage points)','14_test_model_contrast',True)
    d=read('development_comparison'); fig,ax=plt.subplots(figsize=(8,4)); x=np.arange(len(d)); ax.bar(x-.18,d.accuracy_dev*100,.36,label='Development'); ax.bar(x+.18,d.accuracy_test*100,.36,label='Test'); ax.set_xticks(x,labels(d),rotation=15); ax.set(ylabel='Band accuracy (%)',title='Development vs test (8B precision changed)',ylim=(0,100)); ax.legend(); save(fig,'15_test_development_comparison')

if __name__=='__main__': main()
