import json, re, os
B=os.environ.get('WORKSPACE_DIR', os.path.dirname(os.path.abspath(__file__)))
out={}
def pm(u): 
    m=re.search(r'(\d+)/?$', u); return m.group(1) if m else None
# 1. tonight's verdict file
V=json.load(open(f'{B}/evidence-rerun/results/evidence_full2201.json'))
rows=[]
for x in V:
    for i,u in enumerate(x['citations']):
        rows.append(dict(corpus='full2201_citation', drug=x['drug'], verdict=x['verdict'],
                         pmid=pm(u), basis=(x['citation_basis'][i] if i<len(x['citation_basis']) else '')))
# 2. judged record corpus (stance per record)
R=json.load(open(f'{B}/model-verifier/out/full_v2-strength.json'))
vmap={x['drug']:x['verdict'] for x in V}
for r in R:
    rows.append(dict(corpus='judged_record', drug=r['drug'], verdict=vmap.get(r['drug'],''),
                     pmid=r['pmid'], basis=r['basis'], stance=r['stance'], strength=r['strength'],
                     keyword_kept=r['keyword_kept'], title=r['title']))
# 3. older pubmed arm (calibration only: saquinavir, dipyridamole)
O=json.load(open(f'{B}/evidence-rerun/results/FINAL_evidence_pubmed.json'))
for x in O:
    for i,u in enumerate(x['citations']):
        rows.append(dict(corpus='older_arm_citation', drug=x['drug'], verdict=x['verdict'],
                         pmid=pm(u), basis=(x['citation_basis'][i] if i<len(x['citation_basis']) else '')))
json.dump(rows, open(f'{B}/mesh-audit/rows.json','w'), indent=0)
pmids=sorted({r['pmid'] for r in rows if r['pmid']})
json.dump(pmids, open(f'{B}/mesh-audit/pmids.json','w'))
print('rows', len(rows), 'unique pmids', len(pmids))
from collections import Counter
print(Counter(r['corpus'] for r in rows))
