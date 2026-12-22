import json, csv
B=os.environ.get('MESH_AUDIT_DIR', os.path.dirname(os.path.abspath(__file__)))
recs=json.load(open(f'{B}/records.json'))
rows=json.load(open(f'{B}/rows.json'))
drug=json.load(open(f'{B}/drug_mesh.json'))
lung=json.load(open(f'{B}/lung_descriptors.json'))
LUNG_UI={k for k,v in lung.items() if v['lung']}
def terms(d):
    p=drug[d]['pick']
    if not p: return set()
    t={p['name'].lower()}|{e.lower() for e in p['entry_terms']}
    return t
TERMS={d:terms(d) for d in drug}
out=[]
for r in rows:
    rec=recs.get(r['pmid'])
    t=TERMS[r['drug']]
    names=[c['name'] for c in rec['chems']]+[h['name'] for h in rec['mesh']]
    cmatch=[n for n in names if n.lower() in t]
    lungh=[h for h in rec['mesh'] if h['ui'] in LUNG_UI]
    o=dict(r)
    o.update(indexed=rec['indexed'], indexing=rec['indexing'], status=rec['status'],
             year=rec['year'], journal=rec['journal'], rec_title=rec['title'],
             compound_heading=(cmatch[0] if cmatch else ''),
             lung_headings=';'.join(h['name'] for h in lungh),
             lung_quals=';'.join(q['name'] for h in lungh for q in h['quals']),
             lung_major=any(h['major']=='Y' or any(q['major']=='Y' for q in h['quals']) for h in lungh),
             compound_quals=';'.join(q['name'] for h in rec['mesh'] if h['name'].lower() in t for q in h['quals']),
             n_mesh=len(rec['mesh']))
    if not rec['indexed']: o['outcome']='not_indexed'
    else:
        o['outcome']={(True,True):'both',(True,False):'compound_only',
                      (False,True):'lung_only',(False,False):'neither'}[(bool(cmatch), bool(lungh))]
    out.append(o)
json.dump(out, open(f'{B}/scored.json','w'), indent=0)
keys=['corpus','drug','verdict','pmid','basis','stance','strength','keyword_kept','outcome','indexed',
      'indexing','status','year','compound_heading','lung_headings','lung_quals','lung_major',
      'compound_quals','n_mesh','journal','rec_title']
with open(f'{B}/scored.csv','w',newline='') as f:
    w=csv.DictWriter(f, fieldnames=keys, extrasaction='ignore'); w.writeheader()
    for o in out: w.writerow(o)
from collections import Counter
for corp in ['full2201_citation','judged_record','older_arm_citation']:
    sub=[o for o in out if o['corpus']==corp]
    print(corp, len(sub), Counter(o['outcome'] for o in sub))
