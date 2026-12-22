# Checking the verdicts against the library's own subject headings

A second model reading the same abstracts is the same judgement twice. This
check uses a different source instead: the Medical Subject Headings that the
National Library of Medicine attaches to a record to say what that record is
about. For every paper cited behind the 36 verdicts in
`results/full2201/evidence.json`, two questions are asked of its headings. Does
it carry a heading for the compound itself, as opposed to merely naming it in
the abstract? And does it carry a heading for lung neoplasms or one of their
descendants? The pass rule was fixed before any scoring ran and was not changed
afterwards.

`RESULTS.md` is the write-up. The three limits stated at the top of it govern
every number in it: a heading says what a paper is about and not which way it
points, a third of the cited records carry no headings at all, and about half of
those that do were indexed by algorithm rather than by a person.

No model was called and nothing was spent. The scripts fetch from NCBI
E-utilities and are rate limited; `records.json`, `rows.json`, `drug_mesh.json`,
`lung_descriptors.json`, `heading_search_all.json`, `missed_records.json` and
`scored.csv` are the stored results, so the scoring can be repeated offline.
The raw XML as NLM served it is not committed, being large and refetchable with
`fetch_mesh.py`.

| Script | What it does |
|---|---|
| `collect_pmids.py` | gathers every cited identifier out of the verdict file and the judged corpus |
| `fetch_mesh.py`, `parse_mesh.py` | fetch the records and pull out their headings and indexing method |
| `lung_tree.py` | resolves which descriptors sit under lung neoplasms, rather than matching on the word lung |
| `resolve2.py` | resolves each drug name to its own descriptor |
| `score.py` | applies the two questions and writes `scored.csv`, one row per citation |
| `insufficient.py`, `fetch_missed.py` | search by heading, independently of the agent's own queries, for the compounds the agent called insufficient, to separate a real absence from something the agent never retrieved |
