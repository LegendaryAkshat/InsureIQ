"""Export only aggregate statistics from the checksum-verified training split."""

import json
from pathlib import Path

from ml.training_data import TrainingData, training_data


def summarize(data: TrainingData) -> dict[str, object]:
    frame = data.frame
    result: dict[str, object] = {"rows": len(frame), "train_sha256": data.train_sha256}
    for field in ("age", "bmi", "region", "sex", "smoker", "children"):
        keys = frame[field]
        if field == "bmi":
            keys = (keys // 4) * 4
        result[field] = [
            {
                "label": str(label),
                "count": len(group),
                "mean": round(float(group.charges.mean()), 2),
                "median": round(float(group.charges.median()), 2),
            }
            for label, group in frame.groupby(keys)
            if len(group) >= 5
        ]
    return result


if __name__ == "__main__":
    Path("docs/training.json").write_text(
        json.dumps(summarize(training_data()), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
