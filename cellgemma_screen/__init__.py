"""The CellGemma LUAD repurposing screen.

Import-light by design: nothing here imports torch, pandas or the model at
package level, so the scoring, selection and comparison code can be used -- and
tested -- on a laptop with no GPU and no model present.

Modules, in the order the pipeline uses them:

    prompts    build a CellGemma prompt and parse its ranked gene list
    inference  batched generation, checkpointed per compound (the only GPU step)
    scoring    connectivity, selectivity and the dose gate, from cached rankings
    selection  the diversified candidate set that replaces ranking by score
    chem       one canonicalisation path, and the seen/unseen evidence class
    agent      the LangGraph evidence loop and its single-pass baseline
    evidence   Europe PMC retrieval and citation verification
    l1000      measured L1000 access and the classical reversal baseline
    compare    agreement, hit-overlap and coverage metrics
"""
