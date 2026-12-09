# Hold-out validation of the revised disease mapper (pre-specified 7 December 2026)

## Purpose
The revised dictionary was corrected using the same 500-title sample that measured it, so its
accuracy on that sample (precision 0.963, recall 0.808) is optimistic. This hold-out measures
the frozen revised mapper on titles that played no part in the revision.

## Frozen state
The mapper source and the mapped corpus were frozen before sampling; their SHA-256 hashes are in
`frozen_hashes.txt`. The dictionary will not be changed in response to this validation. Whatever
the hold-out shows is reported as the mapper's accuracy, and any error pattern it reveals is
reported as a limitation, not fixed.

## Sample
Stratified random sample (seed 20261207) from the 197,144 corpus papers not drawn into any earlier
validation sample: 200 that the revised mapper assigned at least one cause (frame 77,141 less prior
draws) and 200 it left unmapped. Script: `draw_holdout_sample.py`.

## Reference standard
1. Blind title-level coding by an AI model (a fresh instance given only the titles, the 115-cause
   list and the coding rules in `CODING_RULES.md`; no access to the mapper output or to any other
   project file).
2. Every title where the reference and the mapper disagree is adjudicated by the author, blind to
   which coding came from which source (A/B randomised per case).
3. Agreements are accepted without review; a random spot-check of 20 agreements is optional.

The coding rules are the author's rules from the first adjudication (including the decision that
diabetic retinopathy is coded to Diabetes mellitus).

## Metrics (identical code to the primary validation)
Paper-level precision among mapped papers, strict and lenient, with Wilson 95% intervals;
corpus-weighted recall using the sampling-frame sizes (77,141 mapped; 120,703 unmapped); recall by
GBD Level 1 group; F1. Script: `score_holdout.py` / `apply_holdout_review.py`.

## Reporting
The hold-out estimates will be reported as the primary accuracy figures in the Abstract, §2.3,
§3.1, the Limitations and Supplement S2. The in-sample figures for the revised and the original
dictionary will be retained as secondary context.

## Note 1 (7 December 2026, recorded at scoring, before any adjudication)
When scoring, one sampled paper (H149) was found in the mapped stratum with no study cause: the
dictionary still contains a "Sepsis" entry, which is not one of the 115 causes. Corpus-wide, 863
papers carry only that label (so the reported 77,141 mapped papers include them) and 78 papers
carry it alongside a study cause (halving that cause's fractional weight). This was found from
the mapper output alone; the reference codes had not been viewed. It does not change the hold-out
metrics, because both validations score only the 115 study causes and the sampling frame is the
one actually sampled. The Sepsis entry will be removed and the analysis rerun after the hold-out
is adjudicated; this is a correction to the stated method (sepsis is not a GBD cause), not a
response to hold-out errors. The hold-out mapper outputs restricted to the 115 causes are
unchanged by that fix.

## Outcome (7 December 2026)
The author adjudicated all 72 disagreements (reference upheld 58, mapper upheld 13, other 1;
spot-check 19 of 20 confirmed). Frozen revised mapper on the hold-out: strict precision 0.879
(95% CI 0.827–0.918), lenient 0.910, weighted recall 0.766, F1 0.819. Reported as pre-specified,
with no dictionary change in response. Error clusters and a labelled post-hoc bound
(`holdout_error_bound.py`) are reported in Supplement S2. The Sepsis entry (note 1) was then
removed and the analysis rerun; hold-out and development-sample metrics are unchanged by it.
