#!/usr/bin/env python3
"""score_dicom_to_nifti.py: grade a DICOM-to-NIfTI conversion against the lossless reference.

The submission is the case's output directory: `output.nii.gz`, the converted series, and
`output.json`, its BIDS sidecar. A lossless conversion has one right answer, so every check
is a gate and there is no partial credit:

    format         a 3-D NIfTI-1 image, gzipped
    dimensions     the reference's dimensions, in any axis order
    units          spatial units in millimetres
    real_data      integer or floating-point voxels
    coordinates    every coded transform (sform, qform) places the image's corners where its
                   affine does, to 0.01 mm
    spacing        the header's voxel sizes match the affine's
    geometry       after reordering to the closest canonical orientation (never resampling),
                   the image's corners are the reference's, to 0.01 mm
    voxels         the voxel values are the reference's: exactly, or, where the reference
                   records a vendor scaling, the reference times its precise factor, to 1e-6
    sidecar        output.json is a JSON object
    <field>        each acquisition field of the reference sidecar (RepetitionTime and
                   EchoTime in seconds, FlipAngle in degrees, ...) is a number within 1e-5
                   of the reference; SeriesNumber and MagneticFieldStrength only if present

Pack layout (--pack DIR):
    rubrics/policy.json             verdict thresholds, gates
    reference/T1w.nii.gz            the reference image
    reference/T1w.json              the reference acquisition fields
    reference/scaling.json          the vendor scaling factor, or {} where there is none

Usage:
    score_dicom_to_nifti.py --submission SUBMISSION_DIR --pack PACK_DIR [--json out.json]

Exit code is 0 when the submission passes every gate, 1 otherwise.
"""
import argparse
import json
import math
import sys
from itertools import product
from pathlib import Path

import nibabel as nib
import numpy as np

IMAGE, SIDECAR = "output.nii.gz", "output.json"


def corners(shape, affine):
    indices = list(product(*[(0, n - 1) for n in shape]))
    return nib.affines.apply_affine(affine, indices)


def check(image, ref, expected, scaling):
    gates = {}
    img = nib.load(image)
    if not isinstance(img, nib.Nifti1Image) or len(img.shape) != 3:
        return {"format": False}
    gates["dimensions"] = sorted(img.shape) == sorted(ref.shape)
    gates["units"] = img.header.get_xyzt_units()[0] == "mm"
    gates["real_data"] = img.get_data_dtype().kind in "iuf"
    forms = [form for form, code in (img.get_sform(coded=True), img.get_qform(coded=True)) if code]
    gates["coordinates"] = bool(forms) and all(
        np.allclose(corners(img.shape, form), corners(img.shape, img.affine), atol=0.01, rtol=0)
        for form in forms)
    gates["spacing"] = bool(np.allclose(
        img.header.get_zooms(), nib.affines.voxel_sizes(img.affine), atol=0.0001, rtol=0))
    if all(gates.values()):
        # Reorder voxels and update the affine together. Never interpolate.
        aligned = nib.as_closest_canonical(img)
        gates["geometry"] = aligned.shape == ref.shape and bool(np.allclose(
            corners(ref.shape, ref.affine), corners(aligned.shape, aligned.affine),
            atol=0.01, rtol=0))
        if gates["geometry"]:
            actual, truth = aligned.get_fdata(), ref.get_fdata()
            if scaling:
                # Allow float32 slope serialization, never fit a scale to the submission.
                gates["voxels"] = any(np.allclose(actual, truth * f, rtol=1e-6, atol=1e-6)
                                      for f in (1, scaling["precise_factor"]))
            else:
                gates["voxels"] = bool(np.array_equal(actual, truth))
    try:
        values = json.loads((image.parent / SIDECAR).read_text())
    except (OSError, ValueError):
        values = None
    gates["sidecar"] = isinstance(values, dict)
    if gates["sidecar"]:
        for key, target in expected.items():
            if key in ("SeriesNumber", "MagneticFieldStrength") and key not in values:
                continue
            value = values.get(key)
            gates[key] = type(value) in (float, int) and math.isclose(value, target, rel_tol=1e-5)
    return gates


def score(submission, pack):
    submission, pack = Path(submission), Path(pack)
    # Missing reference data is a pack failure, never a failed submission: let it raise.
    ref = nib.as_closest_canonical(nib.load(pack / "reference" / "T1w.nii.gz"))
    expected = json.loads((pack / "reference" / "T1w.json").read_text())
    scaling = json.loads((pack / "reference" / "scaling.json").read_text()) or None
    notes = []
    image = submission / IMAGE
    if not image.is_file():
        gates = {"format": False}
        notes.append(f"no {IMAGE} in the submission")
    else:
        try:
            gates = check(image, ref, expected, scaling)
        except (OSError, ValueError, EOFError, OverflowError,
                nib.filebasedimages.ImageFileError, nib.spatialimages.HeaderDataError,
                np.linalg.LinAlgError) as e:
            gates = {"format": False}
            notes.append(f"{IMAGE} could not be read: {type(e).__name__}")
    failures = [name for name, ok in gates.items() if not ok]
    return {"verdict": "invalid" if failures else "within_reference_variability",
            "quality": 0.0 if failures else 100.0, "gate_failures": failures,
            "load_notes": notes, "metrics": {k: float(v) for k, v in gates.items()}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--submission", required=True, help="the case's output directory")
    ap.add_argument("--pack", required=True, help="the grader pack")
    ap.add_argument("--json", help="write the result here as well as to stdout")
    a = ap.parse_args()
    res = score(a.submission, a.pack)
    text = json.dumps(res, indent=2) + "\n"
    if a.json:
        Path(a.json).write_text(text)
    sys.stdout.write(text)
    return 1 if res["gate_failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
