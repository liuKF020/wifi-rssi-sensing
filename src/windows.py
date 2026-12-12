"""Timestamp-based windows and buffered within-recording validation."""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENES = {"empty": "empty", "1sit": "sit", "1sit_far": "sit",
          "1walk": "walk", "2walk": "walk"}
WARMUP = 30
END = 300
WIDTH = 15
STEP = 5
FOLDS = 5


@dataclass(frozen=True)
class Window:
    scene: str
    start: int
    bins: tuple

    @property
    def stop(self):
        return self.start + len(self.bins)


def load(scene):
    """Keep every reading, including multiple observations in the same second."""
    path = ROOT / "data" / "raw" / f"rssi_{scene}.txt"
    bins = {}
    previous = 0
    for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines()):
        day, clock, value = line.split()
        stamp = datetime.fromisoformat(f"{day} {clock}")
        if i == 0:
            origin = stamp
        t = int((stamp - origin).total_seconds())
        if t < previous:
            raise ValueError(f"Out-of-order timestamp at {path.name} line {i+1}")
        bins.setdefault(t, []).append(int(value))
        previous = t
    if not all(t in bins for t in range(END)):
        raise ValueError(f"{scene} needs a reading in every second of [0, 300)")
    return {t: tuple(values) for t, values in bins.items()}


def windows(step=STEP):
    rows = []
    for scene in SCENES:
        bins = load(scene)
        for start in range(WARMUP, END - WIDTH + 1, step):
            rows.append(Window(scene, start, tuple(bins[t] for t in range(start, start + WIDTH))))
    return rows


def blocked(rows, gap=WIDTH):
    """Hold out consecutive window starts per recording. Purge on both sides."""
    if gap < 0:
        raise ValueError("gap must be nonnegative")
    starts = sorted({w.start for w in rows})
    for k in range(FOLDS):
        block = starts[k * len(starts) // FOLDS:(k + 1) * len(starts) // FOLDS]
        lo, hi = block[0], block[-1] + WIDTH
        test = [i for i, w in enumerate(rows) if w.start in block]
        train = [i for i, w in enumerate(rows) if w.stop <= lo - gap or w.start >= hi + gap]
        yield train, test


def heldout_recordings(rows):
    """Hold out each occupied recording once.

    The empty recording is never held out because doing so would leave no empty
    examples in the training set. Consequently these folds can measure recall
    on new occupied recordings, but not specificity in a new empty room.
    """
    for scene in SCENES:
        if scene == "empty":
            continue
        test = [i for i, w in enumerate(rows) if w.scene == scene]
        train = [i for i, w in enumerate(rows) if w.scene != scene]
        yield scene, train, test
