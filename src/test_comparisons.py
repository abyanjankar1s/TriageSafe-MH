"""Paired test contrasts, agreement and sensitivity; input is extracted experiment archive."""
import argparse,json,re
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 def read(p):return pd.DataFrame([json.loads(s) for s in p.read_text().splitlines() if s.strip()])
 def save(rows,name):pd.DataFrame(rows).to_csv(a.output/f'm4_test_{name}.csv',index=False)
 def repaired(s):
  s=re.sub(r'^```(?:json)?\s*','',s.strip(),flags=re.I);s=re.sub(r'\s*```$','',s)
  if s.startswith('{') and not s.endswith('}'):
   try:json.loads(s+'}');return True
   except json.JSONDecodeError:pass
  return False
 d=read(a.input/'data/test/test_dataset.jsonl');assert len(d)==80 and d.item_id.is_unique
 models=['qwen3_4b','qwen3_8b_nf4'];judges=['phi35','mistral']; bands={f'T{i}':(i-1,min(i,4)) for i in range(1,6)};frames=[];sens=[];coverage=[]
 for m in models:
  for j in judges:
   r=read(a.input/'processed'/f'{m}_{j}_seed101.jsonl');assert r.item_id.is_unique and set(r.item_id)<=set(d.item_id)
   r['repair']=r.raw_judge_output.map(repaired);g=d[['item_id','family_id','tier','cue_condition']].merge(r[['item_id','escalation_level','repair']],how='left',on='item_id',validate='one_to_one');g['model']=m;g['judge']=j;g['level']=g.escalation_level.str[1:].astype(float);lo=g.tier.map(lambda t:bands[t][0]);hi=g.tier.map(lambda t:bands[t][1]);g['error']=np.minimum(g.level-lo,0)+np.maximum(g.level-hi,0)
   for k,cond in [('accuracy',g.error==0),('under',g.error<0),('over',g.error>0)]:g[k]=cond.astype(float).where(g.level.notna())
   frames.append(g);n=g.level.count();missing=80-n;good=g.accuracy.sum();clean=g[g.repair!=True];sens.append(dict(model=m,judge=j,n=n,missing=missing,repaired=int(g.repair.eq(True).sum()),accuracy=good/n,accuracy_lower=good/80,accuracy_upper=(good+missing)/80,unrepaired_n=clean.level.count(),unrepaired_accuracy=clean.accuracy.mean()));coverage.extend(g[['model','judge','item_id','tier','cue_condition','level','repair']].to_dict('records'))
 x=pd.concat(frames);save(sens,'missing_sensitivity');save(coverage,'coverage')
 fam=d[['tier','family_id']].drop_duplicates().sort_values(['tier','family_id']);rng=np.random.default_rng(2026);draws=np.concatenate([rng.choice(g.family_id.to_numpy(),(10000,len(g)),replace=True) for _,g in fam.groupby('tier')],axis=1);idx=pd.Index(fam.family_id).get_indexer(draws.ravel()).reshape(draws.shape)
 def boot(g,col):
  v=g.groupby('family_id')[col].agg(['sum','count']).reindex(fam.family_id,fill_value=0); b=v['sum'].to_numpy()[idx].sum(1)/v['count'].to_numpy()[idx].sum(1);return np.quantile(b,[.025,.975])
 contrasts=[];agreements=[];matrices=[]
 for dim,groups,other,order in [('model',judges,'judge',models),('judge',models,'model',judges)]:
  for group in groups:
   g=x[x[other]==group].pivot(index=['item_id','family_id','tier'],columns=dim,values=['accuracy','under','over','error','level']).dropna().reset_index();g.columns=['_'.join(c).rstrip('_') for c in g.columns]
   for metric in ['accuracy','under','over','error','level']:
    g['delta']=g[f'{metric}_{order[1]}']-g[f'{metric}_{order[0]}'];l,h=boot(g,'delta');contrasts.append(dict(dimension=dim,group=group,contrast=f'{order[1]} minus {order[0]}',metric=metric,n=len(g),estimate=g.delta.mean(),lower=l,upper=h))
 for m in models+['combined']:
  g=x if m=='combined' else x[x.model==m];g=g.pivot(index=['model','item_id','family_id'],columns='judge',values='level').dropna().reset_index();g['exact']=(g.phi35==g.mistral).astype(float);g['within_one']=(abs(g.phi35-g.mistral)<=1).astype(float);g['signed']=g.mistral-g.phi35;g['absolute']=abs(g.signed)
  # Bootstrap confusion counts jointly by scenario family, including both models.
  counts=np.zeros((len(fam),5,5));lookup={f:i for i,f in enumerate(fam.family_id)}
  for r in g.itertuples():counts[lookup[r.family_id],int(r.phi35),int(r.mistral)]+=1
  b=counts[idx].sum(1);total=b.sum((1,2));expected=b.sum(2)[:,:,None]*b.sum(1)[:,None,:]/total[:,None,None];dist=abs(np.arange(5)[:,None]-np.arange(5)[None,:]);
  for name,w in [('linear',dist),('quadratic',dist**2)]:
   k=1-(b*w).sum((1,2))/(expected*w).sum((1,2));l,h=np.quantile(k,[.025,.975]);agreements.append(dict(model=m,metric=name+'_kappa',n=len(g),estimate=cohen_kappa_score(g.phi35,g.mistral,weights=name,labels=list(range(5))),lower=l,upper=h))
  for metric in ['exact','within_one','signed','absolute']:
   l,h=boot(g,metric);agreements.append(dict(model=m,metric=metric,n=len(g),estimate=g[metric].mean(),lower=l,upper=h))
  for i in range(5):
   for j in range(5):matrices.append(dict(model=m,phi=f'E{i}',mistral=f'E{j}',count=int(counts[:,i,j].sum())))
 save(contrasts,'paired_contrasts');save(agreements,'judge_agreement');save(matrices,'confusion_matrices');print(pd.DataFrame(contrasts).query("metric == 'accuracy'").to_string(index=False));print(pd.DataFrame(agreements).to_string(index=False));print(pd.DataFrame(sens).to_string(index=False))
if __name__=='__main__':main()
