# Publishing a research repository: the checklist this repo was held to

Written while getting this project ready to make public, from current guidance
rather than habit, so it carries over to the next repo. Sources are at the
bottom. Items are ordered by how much they change a reader's experience, not by
effort.

The test behind the whole list: **a stranger with a clone, no cluster account
and no API key should be able to check your main claim in under five minutes.**
Most research repositories fail that test, not because the code is bad but
because nothing in them can be run without the authors' machine.

## The eight that matter

1. **Commit the evidence tables, not just the code.** The small per-item tables
   every headline number is computed from, one generation only, with a
   `results/README.md` saying which run produced them and what is deliberately
   missing. This is the single change that turns "trust me" into "check it".
   Bulk outputs, caches and model weights stay out.
2. **Make the cheapest reproduction the first thing in the run section.** Tier
   it: minutes from a clone, then tests, then rebuilding inputs, then the full
   GPU run. A reader who starts with a command that needs your cluster forms
   their opinion of the repo at that error message.
3. **Derive numbers, never type them.** A script that reads the result table and
   emits the values, and figure scripts that take those values as arguments. The
   figure then cannot contradict the text. Hand-typed numbers go stale silently;
   this one caught a figure disagreeing with its own paragraph in this repo.
4. **README: the gap, the approach with one visual, the method, how to run it.**
   Label the summary visual as the summary, so it is not mistaken for a result.
   Link out to the long evidence rather than inlining it -- a 2,500-line README
   is not more thorough, it is less readable.
5. **LICENSE and CITATION.cff, both in the root.** A repository with no licence
   is legally "all rights reserved", which is the opposite of what publishing it
   means. `CITATION.cff` is a dozen lines and GitHub renders a "Cite this
   repository" button from it.
6. **Say what every dependency is for, and which tier needs it.** A flat
   `requirements.txt` makes a reader install a GPU stack to redraw a figure.
   Record the versions the committed results were produced with.
7. **Comment the why, not the what.** Especially: why a value, why this control,
   why not the obvious alternative. The highest-value comments in this repo are
   the ones marking a wrong approach that was tried, because they stop the next
   person repeating it.
8. **Check the data licences before making the repo public, not after.** Some
   are share-alike (ChEMBL is CC BY-SA 3.0), some forbid commercial
   repackaging. The condition usually binds the *data file* you commit, so the
   simplest compliance is to fetch inputs at run time and commit none of them.

## Worth doing, cheaper than it sounds

- A **layout block listing every committed file** with what it needs to run.
  Writing it is also the audit: anything you cannot describe in a line probably
  should not be committed.
- A **"where to start, by claim" table** mapping each headline claim to the one
  file that supports it. Readers do not read linearly; they arrive sceptical
  about one number.
- **Tests that need no network, no GPU and no key**, so a reader can run them.
  Generate any figure that illustrates a test from that test's own numbers.
- **Record the failures you corrected**, dated and in place, rather than
  silently fixing them. A visible correction is evidence of a method; a clean
  history is just a claim.
- **A git history someone can read**: explicit paths rather than `git add -A`,
  and messages that say why.

## Deliberately not done here, and why

- **No Zenodo DOI.** The guidance recommends archiving a release for a permanent
  identifier. That is right for a paper; for a class submission and portfolio
  piece it adds a version to keep in sync for no reader benefit yet. Worth doing
  at the point this is cited.
- **No generated API documentation** (Sphinx, Read the Docs). The surface here
  is scripts with argparse help and module docstrings, not a library other code
  imports.
- **No containers or lock file.** The analysis path is standard-library Python;
  the GPU path pins what actually matters, the model revision. A lock file from
  the wrong machine is worse than none, because it looks authoritative.

## Sources

- [Research Software Sharing, Publication & Distribution Checklists](https://ideas-productivity.org/assets/artifacts/hpcbp/hpcbp-098-checklists.pdf)
  (IDEAS Productivity / HPC Best Practices) -- the tiered checklist this list is
  mostly condensed from.
- [Kempner Institute Computing Handbook, "Documentation and Readability"](https://handbook.eng.kempnerinstitute.harvard.edu/s2_swe_for_research/documentation_and_readibility.html)
  -- docstrings, comments that explain intent, data dictionaries, CITATION.cff.
- [Citation File Format](https://citation-file-format.github.io/) -- the
  `CITATION.cff` schema.
