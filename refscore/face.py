"""正面顔の見本の瞳を基準に、同じ窓で色と暗部を比べる。"""

import json
from pathlib import Path

import numpy as np
from PIL import Image


# 瞳間距離を1とする。目の窓は画像左の瞳が原点、右は反転する。
EYE = {
    "目": (-0.51, -0.24, 0.31, 0.2),
    "目頭": (0.115, -0.192, 0.256, 0.086),
    "アイライン": (-0.4, -0.17, 0.25, -0.055),
    "上まつげ": (-0.48, -0.23, 0.18, -0.09),
    "下まつげ": (-0.36, 0.075, 0.18, 0.185),
    "眉": (-0.38, -0.47, 0.31, -0.24),
    "頬": (-0.19, 0.21, 0.22, 0.48),
}
CENTER = {
    "鼻": (-0.13, 0.21, 0.13, 0.56),
    "口": (-0.29, 0.61, 0.29, 0.88),
    "顎": (-0.2, 0.9, 0.2, 1.19),
}


def regions(shape, pupils):
    height, width = shape[:2]
    x, y, r, s = pupils
    if not (0 <= x < r < width and 0 <= y < height and 0 <= s < height):
        raise ValueError("瞳の中心を見本の画像左、画像右の順で指定してください")
    dist = np.hypot(r - x, s - y)
    if dist < 24 or abs(y - s) > 0.12 * dist:
        raise ValueError("瞳間が24px以上で、両目がほぼ水平な正面画像が必要です")
    boxes = {}

    def add(name, cx, cy, direction, rect):
        a, b, c, d = rect
        left, right = sorted(round(cx + direction * z * dist) for z in (a, c))
        top, bottom = round(cy + b * dist), round(cy + d * dist)
        if 0 <= left < right <= width and 0 <= top < bottom <= height:
            boxes[name] = (left, top, right, bottom)

    for side, cx, cy, sign in [("左", x, y, 1), ("右", r, s, -1)]:
        for name, rect in EYE.items():
            add(side + name, cx, cy, sign, rect)
    for name, rect in CENTER.items():
        add(name, (x + r) / 2, (y + s) / 2, 1, rect)
    if not all(side + "目頭" in boxes for side in "左右"):
        raise ValueError("両目の周囲に余白を含めてください")
    return boxes


def areas(boxes):
    return [
        dict(
            name=name,
            points=[[x, y], [r, y], [r, b], [x, b]],
            blur=2.5,
            part=[],
            other=[],
        )
        for name, (x, y, r, b) in boxes.items()
    ]


def brow_band(gray, box, cx):
    """瞳の真上の暗い帯を測る。前髪との区別には比較図を使う。"""
    import cv2 as cv

    x, y, r, bottom = box
    radius = max(1, round((r - x) * 0.025))
    strip = gray[y:bottom, max(x, cx - radius) : min(r, cx + radius + 1)]
    profile = np.median(strip, axis=1).astype("uint8")
    if np.ptp(profile) < 18:
        return None
    _, dark = cv.threshold(
        profile[:, None], 0, 255, cv.THRESH_BINARY_INV | cv.THRESH_OTSU
    )
    starts, stops = (
        np.flatnonzero(np.diff(np.r_[0, dark.ravel() > 0, 0])).reshape(-1, 2).T
    )
    if len(starts) != 1 or starts[0] == 0 or stops[0] == len(profile):
        return None
    return dict(
        x=cx,
        top=int(y + starts[0]),
        bottom=int(y + stops[0] - 1),
        height=int(stops[0] - starts[0]),
    )


def compare(ref, now, pupils):
    import cv2 as cv

    boxes = regions(ref.shape, pupils)
    a, b = [np.rint(i * 255).astype("uint8") for i in (ref, now)]
    gray = [cv.cvtColor(i, cv.COLOR_RGB2GRAY) for i in (a, b)]
    threshold = 95
    masks = [g < threshold for g in gray]
    metrics = {}
    guide = a.copy()
    for number, (name, box) in enumerate(boxes.items(), 1):
        x, y, r, bottom = box
        roi = np.s_[y:bottom, x:r]
        base, shot = [int(m[roi].sum()) for m in masks]
        metrics[name] = dict(
            id=number,
            xyxy=box,
            ref_dark_px=base,
            now_dark_px=shot,
            dark_delta_px=shot - base,
            changed_dark_px=int(np.count_nonzero(masks[0][roi] ^ masks[1][roi])),
        )
        cv.rectangle(guide, (x, y), (r - 1, bottom - 1), (0, 110, 158))
        cv.putText(
            guide,
            str(number),
            (x + 1, y + 10),
            cv.FONT_HERSHEY_SIMPLEX,
            0.35,
            (5, 32, 66),
            1,
            cv.LINE_AA,
        )
    mid = cv.addWeighted(a, 0.5, b, 0.5, 0)
    edges = [cv.Canny(g, 50, 120) != 0 for g in gray]
    ink = cv.addWeighted(mid, 0.36, np.full_like(mid, 255), 0.64, 0)
    ink[edges[0]] = (23, 89, 220)
    ink[edges[1]] = (220, 41, 41)
    ink[edges[0] & edges[1]] = (69, 23, 82)
    x, y, r, s = pupils
    distance = np.hypot(r - x, s - y)
    eyes = np.s_[
        max(0, round(min(y, s) - 0.25 * distance)) : round(max(y, s) + 0.22 * distance),
        max(0, round(x - 0.53 * distance)) : round(r + 0.53 * distance),
    ]
    data = dict(
        pupils=pupils,
        pupil_distance_px=float(distance),
        gray_below=threshold,
        size=[a.shape[1], a.shape[0]],
        regions=metrics,
        omitted=sorted(
            ({side + n for side in "左右" for n in EYE} | set(CENTER)) - set(boxes)
        ),
    )
    data["brow_profiles"] = {}
    for side, cx in [("左眉", x), ("右眉", r)]:
        if side in boxes:
            data["brow_profiles"][side] = {
                key: brow_band(g, boxes[side], cx)
                for key, g in zip(("ref", "now"), gray)
            }
    brow = np.s_[
        max(0, round(min(y, s) - 0.5 * distance)) : round(max(y, s) - 0.2 * distance),
        max(0, round(x - 0.44 * distance)) : round(r + 0.44 * distance),
    ]
    images = dict(
        brows=np.vstack([a[brow], b[brow]]),
        eyes=np.vstack([a[eyes], b[eyes]]),
        overlay=np.vstack([mid[eyes], ink[eyes]]),
        face=np.hstack([a, b]),
        contours=np.hstack([mid, ink]),
        regions=guide,
    )
    if not data["brow_profiles"]:
        images.pop("brows")
    else:
        images["brow_overlay"] = np.vstack([mid[brow], ink[brow]])
    return data, {k: Image.fromarray(v) for k, v in images.items()}


def save(out, data, images):
    folder = Path(out) / "face"
    folder.mkdir(parents=True, exist_ok=True)
    for name, image in images.items():
        image.save(folder / (name + ".png"))
    (folder / "metrics.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), "utf-8"
    )
