import json, glob, xml.etree.ElementTree as ET
B=os.environ.get('MESH_AUDIT_DIR', os.path.dirname(os.path.abspath(__file__)))
recs={}
for f in sorted(glob.glob(f'{B}/raw/*.xml')):
    root=ET.parse(f).getroot()
    for art in root.iter('PubmedArticle'):
        mc=art.find('MedlineCitation')
        pmid=mc.findtext('PMID')
        heads=[]
        for mh in mc.iter('MeshHeading'):
            d=mh.find('DescriptorName')
            heads.append(dict(ui=d.get('UI'), name=d.text, major=d.get('MajorTopicYN'),
                              quals=[dict(ui=q.get('UI'), name=q.text, major=q.get('MajorTopicYN'))
                                     for q in mh.findall('QualifierName')]))
        chems=[dict(ui=(c.find('NameOfSubstance').get('UI')), name=c.findtext('NameOfSubstance'))
               for c in mc.iter('Chemical')]
        suppl=[dict(ui=s.get('UI'), name=s.text) for s in mc.iter('SupplMeshName')]
        recs[pmid]=dict(pmid=pmid, status=mc.get('Status'), indexing=mc.get('IndexingMethod') or 'human',
                        owner=mc.get('Owner'),
                        year=(mc.find('Article/Journal/JournalIssue/PubDate').findtext('Year')
                              if mc.find('Article/Journal/JournalIssue/PubDate') is not None else None),
                        title=mc.findtext('Article/ArticleTitle'),
                        journal=mc.findtext('Article/Journal/Title'),
                        pubtypes=[p.text for p in mc.iter('PublicationType')],
                        mesh=heads, chems=chems, suppl=suppl, indexed=bool(heads))
    # records that are not yet MEDLINE may appear as PubmedBookArticle or lack MedlineCitation
json.dump(recs, open(f'{B}/records.json','w'))
pmids=json.load(open(f'{B}/pmids.json'))
missing=[p for p in pmids if p not in recs]
print('parsed', len(recs), 'requested', len(pmids), 'missing', len(missing), missing[:20])
from collections import Counter
print('indexing', Counter(r['indexing'] for r in recs.values()))
print('status', Counter(r['status'] for r in recs.values()))
print('has mesh', Counter(r['indexed'] for r in recs.values()))
