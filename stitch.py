#!/usr/bin/env python3
"""Stitch overhead drone frames into mosaics with OpenCV.

Each subfolder of the input folder is treated as one set (for example
"1 High", "2 Medium", "3 Low"). If the input folder has images directly in it,
that folder is the set. For each set the script makes:
  - one mosaic of every image in the set
  - one mosaic per flight pass (images grouped by time gaps)

Works without GPS data. Results have no real-world scale or location;
scale them in CAD from a known distance.
"""
import argparse, datetime, glob, os, re, sys
import cv2

IMG_EXT = ('.jpg', '.jpeg', '.png')
STAMP = re.compile(r'(\d{4})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})')


def taken_at(path):
    """Time from a DJI-style file name (YYYY-MM-DD-HH-MM-SS...), else file time."""
    m = STAMP.search(os.path.basename(path))
    if m:
        return datetime.datetime(*map(int, m.groups()))
    return datetime.datetime.fromtimestamp(os.path.getmtime(path))


def images_in(folder):
    return sorted((f for f in glob.glob(os.path.join(folder, '*'))
                   if f.lower().endswith(IMG_EXT)), key=taken_at)


def group_passes(files, gap_s):
    groups = [[files[0]]]
    for a, b in zip(files, files[1:]):
        if (taken_at(b) - taken_at(a)).total_seconds() > gap_s:
            groups.append([])
        groups[-1].append(b)
    return groups


def stitch(files, out_path, mode, confidence):
    imgs = [cv2.imread(f) for f in files]
    s = cv2.Stitcher_create(mode)
    try:
        s.setPanoConfidenceThresh(confidence)
    except Exception:
        pass
    status, pano = s.stitch(imgs)
    if status == cv2.Stitcher_OK:
        cv2.imwrite(out_path, pano, [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(f"OK    {os.path.basename(out_path)}  ({len(files)} images, {pano.shape[1]}x{pano.shape[0]})")
        return True
    print(f"FAIL  {os.path.basename(out_path)}  ({len(files)} images, status {status})")
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('input', help='folder of images, or folder of subfolders (one set each)')
    ap.add_argument('output', help='folder for the stitched mosaics')
    ap.add_argument('--gap', type=float, default=15, help='seconds between frames that starts a new pass (default 15)')
    ap.add_argument('--mode', choices=['scans', 'panorama'], default='scans',
                    help='scans = flat overhead mosaic (default); panorama = rotating camera')
    ap.add_argument('--confidence', type=float, default=0.6, help='match confidence, lower = more permissive (default 0.6)')
    ap.add_argument('--no-passes', action='store_true', help='only make the whole-set mosaic')
    a = ap.parse_args()

    mode = cv2.Stitcher_SCANS if a.mode == 'scans' else cv2.Stitcher_PANORAMA
    os.makedirs(a.output, exist_ok=True)
    subdirs = [d for d in sorted(os.listdir(a.input)) if os.path.isdir(os.path.join(a.input, d))]
    sets = [(d, os.path.join(a.input, d)) for d in subdirs if images_in(os.path.join(a.input, d))]
    if images_in(a.input):
        sets.insert(0, (os.path.basename(os.path.abspath(a.input)), a.input))
    if not sets:
        sys.exit('No .jpg/.jpeg/.png images found.')

    for name, folder in sets:
        files = images_in(folder)
        if len(files) < 2:
            continue
        print(f"\n== {name}: {len(files)} images")
        stitch(files, os.path.join(a.output, f"{name} - all {len(files)}.jpg"), mode, a.confidence)
        if a.no_passes:
            continue
        passes = group_passes(files, a.gap)
        if len(passes) > 1:
            for i, g in enumerate(passes, 1):
                if len(g) >= 2:
                    stamp = taken_at(g[0]).strftime('%H%M%S')
                    stitch(g, os.path.join(a.output, f"{name} - pass {i} ({stamp}, {len(g)}).jpg"), mode, a.confidence)


if __name__ == '__main__':
    main()
