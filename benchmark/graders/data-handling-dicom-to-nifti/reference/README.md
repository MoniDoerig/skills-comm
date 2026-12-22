# Reference data

Fetched here before grading, from the gated dataset
`neurodeskorg/skills-comm-ground-truth`:

    python benchmark/harness/fetch_reference.py --task data-handling-dicom-to-nifti --case <case>

- `T1w.nii.gz`: the series converted losslessly
- `T1w.json`: the series' acquisition fields
- `scaling.json`: the vendor scaling factor, or `{}` where there is none
- `rubric.json`: written by the fetch from this pack's policy

The dataset path and the pinned revision live in
[`benchmark/harness/run_manifest.json`](../../../harness/run_manifest.json), which is what
the fetch reads; they are deliberately not repeated here.

The dataset is gated, which is what keeps the reference out of the plane where the agent
works. Grading reads a token from `HF_TOKEN`; in CI that comes from a repository secret.
Ask the maintainers about access for local use.
