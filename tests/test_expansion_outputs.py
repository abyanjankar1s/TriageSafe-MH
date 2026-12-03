"""Regression checks for the frozen expansion's generated tables."""
from pathlib import Path
import pandas as pd
import numpy as np

TABLES=Path(__file__).resolve().parents[1]/'results/tables'
def read(name): return pd.read_csv(TABLES/f'm4_test_{name}.csv')
def test_coverage():
    d=read('coverage'); assert len(d)==320; assert not d.duplicated(['model','judge','item_id']).any(); assert d.level.notna().sum()==315; assert d.level.dropna().isin(range(5)).all()
def test_metric_partition():
    d=read('overall_metrics'); assert d.n.sum()==315; assert np.allclose(d.accuracy+d.under+d.over,1)
def test_missing_bounds():
    d=read('missing_sensitivity'); assert d.missing.sum()==5; assert d.repaired.sum()==6; assert (d.accuracy_lower<=d.accuracy).all(); assert (d.accuracy<=d.accuracy_upper).all()
def test_paired_counts():
    d=read('paired_contrasts').query("dimension == 'model' and metric == 'accuracy'"); assert dict(zip(d.group,d.n))=={'phi35':75,'mistral':80}
def test_agreement_matrix():
    d=read('confusion_matrices').query("model == 'combined'"); assert d['count'].sum()==155; assert d.loc[d.phi==d.mistral,'count'].sum()==85
