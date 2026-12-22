# Grader: `data-handling-dicom-to-nifti`

Grades **a DICOM series converted to NIfTI with its BIDS sidecar** against a lossless
reference conversion of the same series.

## The reference

Each case's DICOM export is staged for the agent by the harness from the gated reference
dataset
[`neurodeskorg/skills-comm-ground-truth`](https://huggingface.co/datasets/neurodeskorg/skills-comm-ground-truth).
The reference image is the requested series decoded with pydicom, each slice with its own
scaling, sorted by position along the slice normal and written with NiBabel; dcm2niix
converts the same series to the same image independently. Its sidecar holds the series'
acquisition fields.

## Scorer

```bash
# fetch the case's reference (see reference/README.md), then:
python3 score_dicom_to_nifti.py --submission submissions/data-handling-dicom-to-nifti/<case>/ --pack . [--json result.json]
```

The submission is the case's output directory: `output.nii.gz` (the image) and
`output.json` (its sidecar).

## Gates

A lossless conversion has one right answer, so every check is a gate, and a submission
scores 100 if it passes them all and 0 otherwise:

- the image is a gzipped 3-D NIfTI-1 in millimetres, with consistent coded transforms and
  voxel sizes
- after reordering (never resampling) it has the reference's geometry, to 0.01 mm
- its voxel values are the reference's: exactly, or under the vendor's precise scaling
- the sidecar's RepetitionTime and EchoTime (seconds) and FlipAngle (degrees) match the
  series, to a relative 1e-5
