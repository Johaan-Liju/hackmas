"""Trains the photo model and scores it with the app's own photo code.

    pip install ultralytics onnx
    python model/train.py <dataset folder> <hours>      0 hours only scores the model already here

The dataset is named in README.md. Its label files are rewritten in place as plain boxes.
"""
import random
import shutil
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
from photo import PARTS, SIDE, find_damage, shrink

ALIKE = 26  # two photos are copies when at most this many of their 256 fingerprint points differ
TRAIN_END, VAL_END = .7, .85  # where the groups of photos are cut into train, practise and score
SMALL_WEIGHT = 100  # weights with no more numbers than this stay 32-bit, too small to matter


def boxes_only(root):
    """Ultralytics misreads a label file that mixes boxes and outlines, so every outline becomes its box."""
    for file in root.glob("*/labels/*.txt"):
        rows = []
        for part, *points in (map(float, line.split()) for line in file.read_text().splitlines() if line.strip()):
            if len(points) > 4:
                x, y = points[::2], points[1::2]
                points = [(min(x) + max(x)) / 2, (min(y) + max(y)) / 2, max(x) - min(x), max(y) - min(y)]
            rows.append(f"{int(part)} " + " ".join(f"{p:.6f}" for p in points))
        file.write_text("\n".join(rows))


def damaged(photo):
    label = photo.parent.parent / "labels" / f"{photo.stem}.txt"
    return {list(PARTS)[int(line.split()[0])] for line in label.read_text().splitlines() if line.strip()} if label.exists() else set()


def shape(photo):
    """Where the picture gets brighter from left to right. A resized or recoloured copy gives the same answer."""
    grey = np.asarray(Image.open(photo).convert("L").resize((17, 16)), int)
    return (grey[:, 1:] > grey[:, :-1]).ravel()


def split(photos):
    """70% to train, 15% to practise, 15% to score. Copies of a photo, mirrored ones too, stay together."""
    shapes = np.array([shape(photo) for photo in photos])
    mirrored = ~shapes.reshape(-1, 16, 16)[:, :, ::-1].reshape(len(shapes), -1)
    parent = list(range(len(photos)))

    def group(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, own in enumerate(shapes):
        differences = np.minimum((shapes != own).sum(1), (mirrored != own).sum(1))  # out of 256
        for j in np.flatnonzero(differences <= ALIKE):
            parent[group(j)] = group(i)
    groups = {}
    for i, photo in enumerate(photos):
        groups.setdefault(group(i), []).append(photo)
    groups = list(groups.values())
    random.Random(1).shuffle(groups)
    a, b = int(len(groups) * TRAIN_END), int(len(groups) * VAL_END)
    return {name: [photo for group in part for photo in group] for name, part in (("train", groups[:a]), ("val", groups[a:b]), ("test", groups[b:]))}


def train(sets, hours):
    from ultralytics import YOLO

    work = Path("runs").resolve()
    work.mkdir(exist_ok=True)
    for name, photos in sets.items():
        (work / f"{name}.txt").write_text("\n".join(photo.as_posix() for photo in photos))
    (work / "split.yaml").write_text(yaml.safe_dump(dict(path=work.as_posix(), names=dict(enumerate(PARTS)), **{name: f"{name}.txt" for name in sets})))
    YOLO("yolo11n.pt").train(data=str(work / "split.yaml"), imgsz=SIDE, batch=16, freeze=10, time=hours, workers=4, cache="ram", warmup_epochs=1,
                             device="cpu", project=str(work), name="parts", exist_ok=True, plots=False, verbose=False)
    best = YOLO(work / "parts" / "weights" / "best.pt")
    model = Path(__file__).parent / "parts.onnx"
    shutil.copy(best.export(format="onnx", imgsz=SIDE), model)
    halve(model)


def halve(path):
    """Stores the big weights as 16-bit numbers that are turned back to 32-bit when the model loads, which halves the file."""
    import onnx

    model = onnx.load(path)
    casts = []
    for weight in model.graph.initializer:
        if weight.data_type == onnx.TensorProto.FLOAT and np.prod(weight.dims) > SMALL_WEIGHT:
            name, small = weight.name, onnx.numpy_helper.to_array(weight).astype(np.float16)
            weight.CopyFrom(onnx.numpy_helper.from_array(small, name + "_16"))
            casts.append(onnx.helper.make_node("Cast", [name + "_16"], [name], to=onnx.TensorProto.FLOAT))
    for node in reversed(casts):
        model.graph.node.insert(0, node)
    onnx.checker.check_model(model)
    onnx.save(model, path)


def score(photos):
    right = marked = real = 0
    for photo in photos:
        truth, found = damaged(photo), set(find_damage(shrink(photo.read_bytes())))
        right, marked, real = right + len(truth & found), marked + len(found), real + len(truth)
    return f"{len(photos)} photos: {right / max(marked, 1):.0%} of the marked parts were right, {right / max(real, 1):.0%} of the damaged parts were found"


if __name__ == "__main__":
    root, hours = Path(sys.argv[1]).resolve(), float(sys.argv[2])
    boxes_only(root)
    sets = split(sorted(p for p in root.glob("*/images/*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")))
    if hours:
        train(sets, hours)
    print(score(sets["test"]))
