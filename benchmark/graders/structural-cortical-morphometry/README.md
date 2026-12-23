# Grader: `structural-cortical-morphometry`

Grades **a table of cortical measures per Desikan-Killiany parcel**, extracted from an existing
FreeSurfer reconstruction, against the reconstruction's own parcel statistics.

## The reference

Each case's reconstruction files (white and pial surfaces, vertex thickness, aparc annotation
and cortex label of both hemispheres, wm.mgz) are staged for the agent by the harness from the
gated reference dataset
[`neurodeskorg/skills-comm-ground-truth`](https://huggingface.co/datasets/neurodeskorg/skills-comm-ground-truth);
no statistics files are staged. The reference is the reconstruction's per-parcel mean thickness
across the parcel's vertices, white surface area, and grey matter volume enclosed between the
white and pial surfaces. FreeSurfer's mris_anatomical_stats on the staged files reproduces it
exactly, and an independent NiBabel/NumPy implementation of the same definitions stays within
the limits below.

## Scorer

```bash
# fetch the case's reference (see reference/README.md), then:
python3 score.py --table submissions/structural-cortical-morphometry/<case>/output.tsv --pack . [--json result.json]
```

The submission is `output.tsv`: columns `hemisphere`, `region`, `thickness_mm`, `area_mm2`,
`volume_mm3`, one row per parcel and hemisphere, in any order.

## Gates and limits

The table must hold all 34 parcels of both hemispheres exactly once, with finite positive
numbers. For each measure, the absolute percentage error against the reference over the 68
parcels must stay within three limits (median, 90th percentile, maximum; see
[`rubrics/policy.json`](rubrics/policy.json)). The limits absorb differences between
implementations of the defined measures, not other definitions of them. A table that passes
every gate and limit is acceptable; any failure is invalid.
