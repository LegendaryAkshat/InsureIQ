"""Export only synthetic examples from the reviewed local release."""

import json
from pathlib import Path

from backend.app.config import Settings
from backend.app.predictor import Predictor
from backend.app.schemas import Profile


def main() -> None:
    predictor = Predictor(Settings())
    rows = []
    for age, bmi, sex, children, smoker, region in [
        (35, 27.5, "male", 1, "no", "southwest"),
        (45, 27.5, "male", 1, "no", "southwest"),
        (28, 23.0, "female", 0, "no", "northeast"),
        (52, 32.0, "female", 2, "yes", "northwest"),
    ]:
        profile = Profile.model_validate(
            {
                "age": age,
                "bmi": bmi,
                "sex": sex,
                "children": children,
                "smoker": smoker,
                "region": region,
            }
        )
        result = predictor.explain(profile).model_dump(
            mode="json", exclude={"prediction": {"prediction_id", "inference_time_ms"}}
        )
        rows.append({"profile": profile.model_dump(), "result": result})
    Path("frontend/lib/examples.json").write_text(
        json.dumps(rows, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
