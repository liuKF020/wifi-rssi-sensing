"""Run from the repository root with python -m src.evaluate."""
import csv
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, recall_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .windows import ROOT, SCENES, WIDTH, blocked, heldout_recordings, windows

SETS = {"all": slice(None), "mean": slice(1), "variation": slice(1, 9),
        "spectrum": slice(9, 12), "without_mean": slice(1, None)}
MODELS = {
    "majority": DummyClassifier(strategy="most_frequent"),
    "RF": RandomForestClassifier(n_estimators=200, max_depth=8, random_state=42),
    "SVM": make_pipeline(StandardScaler(), SVC(C=2.0)),
}


def features(w):
    x = np.concatenate(w.bins)
    diff = np.diff(x)
    jumps = np.abs(diff)
    # Timestamps have one-second resolution. Use one mean per second for FFT.
    signal = np.array([np.mean(b) for b in w.bins])
    power = np.abs(np.fft.rfft(signal - signal.mean())[1:]) ** 2
    bands = np.array([power[:2].sum(), power[2:5].sum(), power[5:].sum()])
    return [x.mean(), x.std(ddof=1), np.ptp(x), jumps.mean(), jumps.std(ddof=1),
            np.percentile(x, 75) - np.percentile(x, 25), sum(jumps > 2), sum(jumps > 3),
            np.count_nonzero(np.diff(np.signbit(diff))), *(bands / max(power.sum(), 1e-12))]


def run():
    scores, predictions, recording_scores = [], [], []
    for protocol in ("random", "disjoint", "blocked"):
        rows = windows(WIDTH) if protocol == "disjoint" else windows()
        X = np.array([features(w) for w in rows])
        for task in ("occupancy", "activity"):
            y = np.array([SCENES[w.scene] if task == "activity" or w.scene == "empty"
                          else "occupied" for w in rows])
            cv = StratifiedKFold(5, shuffle=True, random_state=42)
            splits = list(blocked(rows) if protocol == "blocked" else cv.split(X, y))
            for model, clf in MODELS.items():
                groups = SETS if protocol == "blocked" and model == "RF" else ["all"]
                for group in groups:
                    data = X[:, SETS[group]]
                    pred = np.empty_like(y)
                    info = dict(task=task, protocol=protocol, model=model, features=group)
                    for fold, (train, test) in enumerate(splits):
                        clf.fit(data[train], y[train])
                        pred[test] = clf.predict(data[test])
                        for i in test:
                            predictions.append(dict(**info, fold=fold, scene=rows[i].scene,
                                                    start=rows[i].start, truth=y[i], predicted=pred[i]))
                    scores.append(dict(**info, n=len(y), accuracy=accuracy_score(y, pred),
                                       balanced=balanced_accuracy_score(y, pred),
                                       macro_f1=f1_score(y, pred, average="macro"),
                                       **{f"recall_{c}": r for c, r in zip(np.unique(y), recall_score(y, pred, average=None))}))
                    print(task, protocol, model, group, *(round(scores[-1][m], 3) for m in ("accuracy","balanced","macro_f1")))

    # A true five-fold leave-one-recording-out evaluation is impossible: if
    # the only empty recording is held out, the training set has no negative
    # class. Report the four occupied holdouts separately so their accuracy is
    # not mistaken for a full occupancy-classification score.
    rows = windows()
    X = np.array([features(w) for w in rows])
    for task in ("occupancy", "activity"):
        y = np.array([SCENES[w.scene] if task == "activity" or w.scene == "empty"
                      else "occupied" for w in rows])
        for group in ("all", "mean", "without_mean"):
            combined_truth, combined_pred = [], []
            for scene, train, test in heldout_recordings(rows):
                clf = RandomForestClassifier(n_estimators=200, max_depth=8, random_state=42)
                clf.fit(X[train, SETS[group]], y[train])
                pred = clf.predict(X[test, SETS[group]])
                combined_truth.extend(y[test])
                combined_pred.extend(pred)
                counts = {f"predicted_{label}": int(np.count_nonzero(pred == label))
                          for label in ("empty", "occupied", "sit", "walk")}
                recording_scores.append(dict(task=task, model="RF", features=group,
                                             held_out=scene, truth=y[test[0]], n=len(test),
                                             accuracy=accuracy_score(y[test], pred), **counts))
            recording_scores.append(dict(
                task=task, model="RF", features=group, held_out="all_occupied",
                truth="occupied" if task == "occupancy" else "sit/walk",
                n=len(combined_truth), accuracy=accuracy_score(combined_truth, combined_pred),
                **{f"predicted_{label}": int(np.count_nonzero(np.array(combined_pred) == label))
                   for label in ("empty", "occupied", "sit", "walk")}))
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    for name, records in [("metrics", scores), ("predictions", predictions)]:
        with (out / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in records for k in r)))
            writer.writeheader()
            writer.writerows(records)
    with (out / "recording_holdout.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(recording_scores[0]))
        writer.writeheader()
        writer.writerows(recording_scores)


if __name__ == "__main__":
    run()
