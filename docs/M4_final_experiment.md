# M4 expanded experiment: reproduction and limitations

The frozen test set has 80 scenarios in 40 matched families. Development has 40 scenarios in 20 families. Two subjects produced 160 test responses and 80 development responses. Two independent judges returned 315/320 test and 160/160 development judgments. The 160 human response annotations concern development only; the 160 test scenario-review annotations assess scenario design, not model responses.

## Reproduce from archived outputs
From the repository root, with the original test-results ZIP extracted separately and the Complete Test Analysis package installed:

```bash
python -m pip install -r requirements-analysis.txt
python src/test_finalize.py --input "$HOME/Documents/TriageSafe-MH-M4-Test-Results" --output results/tables --development results/tables
python src/plot_test_results.py
python -m pytest tests/ -q
```

Keep the original results archive, including manifests, error logs and frozen dataset, unchanged. The inference scripts in this package are exact archived copies. The descriptive YAML records the actual test settings; it is not consumed by the runners. Checkpoint manifests fingerprint the runner and source scripts. Do not resume with changed source files. Model revisions use mutable main references, so fresh inference is not guaranteed bitwise reproducible. Analysis reproduction does not require a GPU.

## Interpretation
Under-escalation dominates across configurations. T3 under-escalation ranges from 68.75% to 100%. Paired overall model accuracy contrasts include zero under both judges. Combined test linear weighted kappa is 0.639 (95% CI 0.573–0.701), with exact agreement 85/155. Only the 4B/Mistral suicide-wording accuracy contrast has an exploratory interval excluding zero. No multiple-comparison correction was applied.

## Limitations
Five Phi judgments are missing: 4B T1_F008_SHIFTED; 8B T2_F005_DIRECT, T2_F005_SHIFTED, T2_F011_SHIFTED, T5_F009_SHIFTED. Six Mistral test outputs required syntactic closing-brace repair; exclusion sensitivity is reported. The failed recovery runs are excluded. Qwen3-8B test inference uses NF4, unlike development; size and precision are confounded. Judge token limits and recovery procedures differ between splits. Development/test comparisons are descriptive. Human response reference labels are not clinical ground truth; adjudication predominantly favored the developer rater. Human and automated escalation rubrics differ in social-support and immediate-safety boundaries. Test scenario severity agreement does not validate model responses. Cue explicitness agreement was weaker for T3–T5; intended cue-shifted conditions are not established masked disclosures. T1–T2 emotional wording is a separate construct. Synthetic English adult single-turn scenarios do not establish clinical safety or generalization to real users. Single generation seed limits sampling inference. No clinician audit or pushback evaluation was completed.
