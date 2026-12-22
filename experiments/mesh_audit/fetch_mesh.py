import json, time, urllib.request, urllib.parse, os, sys
B=os.environ.get('MESH_AUDIT_DIR', os.path.dirname(os.path.abspath(__file__)))
pmids=json.load(open(f'{B}/pmids.json'))
os.makedirs(f'{B}/raw', exist_ok=True)
URL='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi'
for i in range(0, len(pmids), 100):
    chunk=pmids[i:i+100]
    path=f'{B}/raw/batch_{i:04d}.xml'
    if os.path.exists(path) and os.path.getsize(path)>1000: continue
    data=urllib.parse.urlencode({'db':'pubmed','id':','.join(chunk),'retmode':'xml',
                                 'tool':'mesh-citation-audit'}).encode()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, data=data), timeout=120) as r:
                xml=r.read()
            break
        except Exception as e:
            print('retry', i, e); time.sleep(3*(attempt+1))
    else:
        sys.exit(f'failed batch {i}')
    open(path,'wb').write(xml)
    print('batch', i, len(chunk), len(xml))
    time.sleep(0.5)
print('done')
