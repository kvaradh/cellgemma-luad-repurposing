"""Companion check for 32_agnostic_baseline.py: score CellGemma and the
drug-agnostic consensus on IDENTICAL gene sets.

The benchmark scores the model on the genes each draw emitted; the baseline is
scored on every significantly moved gene. This script removes that difference
by scoring both only on the genes a draw emitted that also moved, using the
per-compound run cache. Only the discovery-arm cache is committed as an
archive, and only 11 of its 123 compounds have a Tahoe A549 measurement, so
this is a small corroborating check and not a replacement for the main run.

Both inputs live outside the repository, so both are arguments: the Tahoe
ground truth this project's benchmark scores against, and the per-compound
run cache the screen wrote.

    python scripts/32b_matched_gene_sets.py \
        --ground-truth 'data/ground_truth_A549_part*of6.parquet' \
        --run-cache 'runs/discovery_A549/shard_*/*.jsonl'
"""
import argparse, glob, json
import numpy as np, pandas as pd

SEED=20261215

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--ground-truth',default='data/ground_truth_A549_part*of6.parquet',
                help='glob for the Tahoe A549 pseudobulk parquet shards')
ap.add_argument('--run-cache',default='runs/discovery_A549/shard_*/*.jsonl',
                help='glob for the per-compound prediction cache the screen wrote')
ap.add_argument('--out',default='results/baselines/agnostic_matched_gene_sets.csv')
args=ap.parse_args()

fs=sorted(glob.glob(args.ground_truth))
if not fs:
    raise SystemExit(f'no ground-truth parquet matched {args.ground_truth!r}')
d=pd.concat([pd.read_parquet(f) for f in fs],ignore_index=True)
d['k']=d['drug'].str.upper().str.strip(); d['gene']=d['gene'].str.upper()
d['sgn']=np.sign(d['lfc']).astype(np.int8); d['sig']=d['padj']<0.05

files=sorted(glob.glob(args.run_cache))
if not files:
    raise SystemExit(f'no run cache matched {args.run_cache!r}; it is gitignored, '
                     'so point this at the cache the screen wrote')
names={}
for f in files:
    recs=[json.loads(l) for l in open(f)]
    if not recs: continue
    d0=recs[0].get('drug'); nm=d0['name'] if isinstance(d0,dict) else d0
    names[str(nm).upper().strip()]=(f,recs)
shared=sorted(set(names)&set(d['k'].unique()))
print('discovery compounds with Tahoe measurements:',len(shared),'of',len(names))

# fit the agnostic predictor WITHOUT any of the compounds it is scored on
tr=d[~d['k'].isin(shared)]
s=tr[tr['sig']]; vote=s.groupby('gene')['sgn'].sum(); mean=tr.groupby('gene')['lfc'].mean()
ag=np.sign(vote).replace(0,np.nan).reindex(mean.index).fillna(np.sign(mean)).astype(np.int8)
print('training compounds for the predictor:',tr['k'].nunique())

rows=[]
for k in shared:
    f,recs=names[k]
    g=d[(d['k']==k)&d['sig']]
    if len(g)<50: continue
    meas=dict(zip(g['gene'],g['sgn']))
    per=[]
    for r in recs:
        pred={str(x[0]).upper():x[1] for x in r['ranked']}
        sh=[x for x in pred if x in meas]
        if len(sh)<20: continue
        m=np.array([meas[x] for x in sh])
        p=np.sign(np.array([pred[x] for x in sh]))
        a=ag.reindex(sh).to_numpy().astype(float)
        ok=~np.isnan(a)
        per.append((float((p[ok]==m[ok]).mean()),float((a[ok]==m[ok]).mean()),int(ok.sum())))
    if per:
        A=np.array(per)
        rows.append({'drug':k,'model':np.median(A[:,0]),'agnostic':np.median(A[:,1]),
                     'n_draws':len(per),'genes':int(np.median(A[:,2]))})
r=pd.DataFrame(rows)
r['delta']=r.model-r.agnostic
print('\nMATCHED gene sets, n=%d compounds'%len(r))
print('model    median %.4f mean %.4f'%(r.model.median(),r.model.mean()))
print('agnostic median %.4f mean %.4f'%(r.agnostic.median(),r.agnostic.mean()))
print('median delta %+.4f, model wins on %.1f%%'%(r.delta.median(),100*(r.delta>0).mean()))
print('median genes scored per draw %.0f'%r.genes.median())
r.to_csv(args.out,index=False)
print('wrote',args.out)
