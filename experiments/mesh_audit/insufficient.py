import json, urllib.request, urllib.parse, time, os, re
B=os.environ.get('WORKSPACE_DIR', os.path.dirname(os.path.abspath(__file__)))
M=f'{B}/mesh-audit'
E='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
V=json.load(open(f'{B}/evidence-rerun/results/evidence_full2201.json'))
drug=json.load(open(f'{M}/drug_mesh.json'))
cache={}
for f in ['model-verifier/cache_frozen.json','model-verifier/cache_stage2.json']:
    cache.update(json.load(open(f'{B}/{f}')))
# what did the agent retrieve per drug (all rounds, before verification)
retrieved={}
for x in V:
    got=set()
    for q in x['queries']:
        for k,v in cache.items():
            if k.split(':',1)[1]==q:
                got |= {r['pmid'] for r in v}
    retrieved[x['drug']]=got
# judged records per drug (what survived into judging), with keyword_kept
judged={}
for r in json.load(open(f'{B}/model-verifier/out/full_v2-strength.json')):
    judged.setdefault(r['drug'],{})[r['pmid']]=r
os.makedirs(f'{M}/mesh_search', exist_ok=True)
def esearch(term, retmax=200):
    u=E+'esearch.fcgi?db=pubmed&retmax=%d&retmode=json&term=%s'%(retmax, urllib.parse.quote(term))
    j=json.loads(urllib.request.urlopen(u, timeout=90).read().decode())
    time.sleep(0.4)
    return int(j['esearchresult']['count']), j['esearchresult']['idlist']
res={}
targets=[x['drug'] for x in V]
for d in targets:
    p=drug[d]['pick']; name=p['name']
    field='Supplementary Concept' if p['kind']=='supplementary' else 'MeSH Terms'
    term=f'"{name}"[{field}] AND "Lung Neoplasms"[MeSH Terms]'
    cp=f'{M}/mesh_search/{d}.json'
    if os.path.exists(cp):
        o=json.load(open(cp))
    else:
        n_c, ids_c = esearch(f'"{name}"[{field}]')            # compound heading anywhere
        n, ids = esearch(term)                                 # compound + lung
        o=dict(term=term, count=n, ids=ids, compound_total=n_c)
        json.dump(o, open(cp,'w'))
    got=retrieved.get(d,set()); jd=judged.get(d,{})
    hits=set(o['ids'])
    res[d]=dict(heading=name, kind=p['kind'], own_heading=(d.lower()==name.lower() or d.lower() in [e.lower() for e in p['entry_terms']]),
                mesh_hits=o['count'], mesh_ids=sorted(hits), compound_total=o['compound_total'],
                agent_retrieved=len(got), overlap=sorted(hits & got),
                missed=sorted(hits - got),
                dropped_of_overlap=[q for q in sorted(hits & got) if q in jd and not jd[q]['keyword_kept']],
                judged_of_overlap=[q for q in sorted(hits & got) if q in jd])
json.dump(res, open(f'{M}/heading_search_all.json','w'), indent=1)
for d,v in res.items():
    print(f"{d:14s} heading={v['heading'][:22]:24s} own={'Y' if v['own_heading'] else 'N'} "
          f"cmpd_total={v['compound_total']:6d} cmpd+lung={v['mesh_hits']:4d} agent_got={v['agent_retrieved']:3d} "
          f"overlap={len(v['overlap']):2d} missed={len(v['missed']):3d} dropped={len(v['dropped_of_overlap'])}")
