import json, urllib.request, urllib.parse, time, os
B=os.environ.get('MESH_AUDIT_DIR', os.path.dirname(os.path.abspath(__file__)))
recs=json.load(open(f'{B}/records.json'))
KEY=('neoplas','carcinoma','cancer','tumor','tumour','adenoma','sarcoma','blastoma',
     'mesotheli','nodule','pancoast','hemangioma','lymphoma','melanoma')
cand={}
for r in recs.values():
    for h in r['mesh']:
        if any(k in h['name'].lower() for k in KEY): cand[h['ui']]=h['name']
os.makedirs(f'{B}/mesh_raw', exist_ok=True)
E='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
def get(url):
    return urllib.request.urlopen(url, timeout=60).read().decode('utf-8','replace')
res={}
for ui,name in sorted(cand.items(), key=lambda x:x[1]):
    path=f'{B}/mesh_raw/{ui}.txt'
    if not os.path.exists(path) or 'cannot get' in open(path).read():
        q=urllib.parse.quote(f'"{name}"[MeSH Terms]')
        j=json.loads(get(E+f'esearch.fcgi?db=mesh&term={q}&retmode=json')); time.sleep(0.4)
        ids=j['esearchresult']['idlist']
        txt=get(E+f'efetch.fcgi?db=mesh&retmode=text&rettype=full&id={ids[0]}') if ids else 'NOT FOUND'
        open(path,'w').write(txt); time.sleep(0.4)
    txt=open(path).read()
    hit=False; lung_depths=[]
    for l in txt.split('\n'):
        if not l.strip(): continue
        d=len(l)-len(l.lstrip()); s=l.strip().rstrip('+').strip()
        if s=='Lung Neoplasms': lung_depths.append(d)
        elif s==name and any(ld<d for ld in lung_depths): hit=True
    res[ui]=dict(name=name, lung=(hit or name=='Lung Neoplasms'), resolved=('cannot get' not in txt and 'NOT FOUND' not in txt))
json.dump(res, open(f'{B}/lung_descriptors.json','w'), indent=1)
print('unresolved:', [v['name'] for v in res.values() if not v['resolved']])
print('LUNG:', sorted(v['name'] for v in res.values() if v['lung']))
