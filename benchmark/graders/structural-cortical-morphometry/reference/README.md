# Reference data

Fetched here before grading, from the gated dataset
`neurodeskorg/skills-comm-ground-truth`:

    python benchmark/harness/fetch_reference.py --task structural-cortical-morphometry --case <case>

- `regions.json`: per hemisphere and Desikan-Killiany parcel, the mean thickness (mm), white
  surface area (mm²) and grey matter volume (mm³) of the case's reconstruction
- `rubric.json`: written by the fetch from this pack's policy

The dataset path and the pinned revision live in
[`benchmark/harness/run_manifest.json`](../../../harness/run_manifest.json), which is what
the fetch reads; they are deliberately not repeated here.

The dataset is gated, which is what keeps the reference out of the plane where the agent
works. Grading reads a token from `HF_TOKEN`; in CI that comes from a repository secret.
Ask the maintainers about access for local use.
