# drone-stitch

Stitch overhead drone frames (screen captures or photos without GPS) into flat mosaics with OpenCV.

## Setup
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Use
```bash
.venv/bin/python stitch.py "path/to/photos" "path/to/output"
```
- If `photos` has subfolders (for example `1 High`, `2 Medium`, `3 Low`), each one is stitched separately.
- For each set you get one mosaic of everything, plus one per flight pass. A new pass starts after a 15-second gap between frames (change with `--gap`).
- `--mode panorama` for a camera that rotates in place; the default `scans` suits straight-down mapping shots.
- `--no-passes` makes only the whole-set mosaic.

## Tips
- Stitch one altitude at a time; mixing heights causes warped, doubled objects.
- Moving cars or people show up more than once.
- Results have no real-world scale. Scale them in CAD from a known distance.
- For survey-grade maps, fly in photo mode with 70–80% overlap and use photogrammetry software (DroneDeploy, WebODM).
