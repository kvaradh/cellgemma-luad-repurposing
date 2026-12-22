import json, re, os, time, urllib.request, urllib.parse
B=os.environ.get('MESH_AUDIT_DIR', os.path.dirname(os.path.abspath(__file__)))
E='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
drugs=sorted({r['drug'] for r in json.load(open(f'{B}/rows.json'))})
os.makedirs(f'{B}/drug_cand', exist_ok=True)
def get(u): return urllib.request.urlopen(u, timeout=90).read().decode('utf-8','replace')
def parse(txt):
    out=[]
    for blk in re.split(r'\n(?=\d+:\s)', txt.strip()):
        lines=blk.split('\n')
        first=lines[0]
        name=re.sub(r'^\d+:\s*','',first).replace('[Supplementary Concept]','').strip()
        kind='supplementary' if 'Supplementary Concept' in first else 'descriptor'
        def block(label):
            res=[]
            try: i=next(j for j,l in enumerate(lines) if l.strip()==label)
            except StopIteration: return res
            for l in lines[i+1:]:
                if not l.strip(): break
                res.append(l.strip().lstrip('*').strip())
            return res
        out.append(dict(name=name, kind=kind, entry_terms=block('Entry Terms:'),
                        mapped_to=block('Heading Mapped to:')))
    return out
res={}
for d in drugs:
    p=f'{B}/drug_cand/{d}.txt'
    if not os.path.exists(p):
        q=urllib.parse.quote(d.lower())
        j=json.loads(get(E+f'esearch.fcgi?db=mesh&term={q}&retmax=30&retmode=json')); time.sleep(0.4)
        ids=j['esearchresult']['idlist']
        txt=get(E+'efetch.fcgi?db=mesh&retmode=text&rettype=full&id='+','.join(ids)) if ids else ''
        open(p,'w').write(txt); time.sleep(0.4)
    cands=parse(open(p).read()) if open(p).read().strip() else []
    low=d.lower()
    exact=[c for c in cands if c['name'].lower()==low or low in [e.lower() for e in c['entry_terms']]]
    pick=exact[0] if exact else None
    res[d]=dict(own_heading=bool(pick), pick=pick, n_candidates=len(cands),
                near=[c['name'] for c in cands[:3]])
json.dump(res, open(f'{B}/drug_mesh.json','w'), indent=1)
for d,v in sorted(res.items()):
    p=v['pick']
    print(f"{d:16s} own={'Y' if v['own_heading'] else 'n':2s} "
          f"{(p['kind'][:5] if p else '-'):6s} {(p['name'] if p else '(none) near: '+', '.join(v['near'][:2]))[:60]}")
