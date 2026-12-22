# `experiments/`: measurements that ran outside the package

Everything in `cellgemma_screen/` and `scripts/` is the pipeline. The two
directories here are something different: investigations that were run against
the pipeline's own output, in a separate working directory, to ask whether a
result it produced can be trusted. They are committed because the README quotes
them, and a quoted number whose code nobody can open is an assertion.

Neither directory is imported by the package, neither has tests, and both were
written to answer one question each rather than to be reused. The style is
looser than the rest of the repository and that is deliberate, since dressing an
investigation up as library code would suggest it is a supported path.

| Directory | The question it answers |
|---|---|
| `model_verifier/` | The evidence agent decided which retrieved papers count by asking whether the title or abstract names the drug and names a lung term. What happens to the verdicts if a model judges relevance instead? |
| `mesh_audit/` | Are the agent's verdicts supported by what an outside catalogue, the National Library of Medicine's subject headings, says those same papers are about? |

Both read the same delivered artifacts, the 36 candidates in
`results/full2201/candidates.csv` and their assessments in
`results/full2201/evidence.json`, and both are described in full in their own
`RESULTS.md` or stage files. The one method worth taking away from either is in
`model_verifier/STAGE1_RESULTS.md`: before attributing any change to a change in
design, run the unchanged arm twice and see how much it disagrees with itself.

Paths in these scripts default to this repository's layout and can be pointed
elsewhere with `CELLGEMMA_REPO`, `CANDIDATES`, `MESH_AUDIT_DIR` and
`WORKSPACE_DIR`, because they originally ran beside a clone rather than inside
one. Anything that calls a model reads `ANTHROPIC_API_KEY` from the environment
and costs money; everything that only reads a stored judgement costs nothing.
