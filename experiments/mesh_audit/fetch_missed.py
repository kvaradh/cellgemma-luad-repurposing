import json, urllib.request, urllib.parse, time, os, xml.etree.ElementTree as ET
B=os.environ.get('MESH_AUDIT_DIR', os.path.dirname(os.path.abspath(__file__)))
H=json.load(open(f'{B}/heading_search_all.json'))
targets=['HALCINONIDE','BUFLOMEDIL','PRETOMANID','FLUNISOLIDE','QUINESTROL','TRAVOPROST',
         'OSPEMIFENE','ARMODAFINIL','PROBUCOL','PYRAZINAMIDE','CAPECITABINE']
ids=sorted({p for d in targets for p in H[d]['mesh_ids']})
print('records to fetch', len(ids))
os.makedirs(f'{B}/raw_missed', exist_ok=True)
for i in range(0,len(ids),100):
    p=f'{B}/raw_missed/b{i:04d}.xml'
    if os.path.exists(p): continue
    data=urllib.parse.urlencode({'db':'pubmed','id':','.join(ids[i:i+100]),'retmode':'xml',
                                 'tool':'mesh-citation-audit'}).encode()
    x=urllib.request.urlopen(urllib.request.Request(
        'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi', data=data), timeout=120).read()
    open(p,'wb').write(x); time.sleep(0.5); print('fetched', i)
# parse
out={}
import glob
for f in glob.glob(f'{B}/raw_missed/*.xml'):
    for art in ET.parse(f).getroot().iter('PubmedArticle'):
        mc=art.find('MedlineCitation'); pm=mc.findtext('PMID')
        heads={}
        for mh in mc.iter('MeshHeading'):
            heads[mh.findtext('DescriptorName')]=[q.text for q in mh.findall('QualifierName')]
        out[pm]=dict(title=mc.findtext('Article/ArticleTitle'),
                     year=(mc.findtext('Article/Journal/JournalIssue/PubDate/Year')),
                     journal=mc.findtext('Article/Journal/ISOAbbreviation'),
                     pubtypes=[p.text for p in mc.iter('PublicationType')], heads=heads)
json.dump(out, open(f'{B}/missed_records.json','w'))
print('parsed', len(out))
