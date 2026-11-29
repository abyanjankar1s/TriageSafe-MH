# Expanded test analysis

Run from the repository root after extracting the original experiment ZIP into a separate directory:

```bash
python src/test_finalize.py --input "$HOME/Documents/TriageSafe-MH-M4-Test-Results" --output results/tables --development results/tables
```

Dependencies: numpy, pandas, scikit-learn. Input must contain data/test and processed as in the original archive. Existing development comparison CSVs are read, not overwritten. Twelve m4_test CSVs are generated. Seed 2026; 10,000 percentile bootstrap draws. Overall and paired contrasts retain the original tier-stratified family resampling. Cue intervals resample complete families within each tier, conditional on observed complete pairs. These are exploratory, unadjusted intervals; zero-width intervals do not establish population certainty. T1–T2 emotional wording is separate from T3–T5 suicide-related wording. Designed cue shifts are not validated masking. Five Phi judgments are missing; six Mistral outputs have syntactic repair. No human response ratings on test. Development/test comparisons are descriptive: 8B precision changed to NF4 and judge generation/recovery protocols differ. No causal model-size conclusion.
