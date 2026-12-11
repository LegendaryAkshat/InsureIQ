"""Training-only selection. Keep the Phase 2 references in the search."""

import json
from pathlib import Path
from typing import Any

import optuna
from sklearn.model_selection import KFold, cross_val_score
from xgboost import XGBRegressor

from ml.preprocessing import EXTRA, pipeline
from ml.training_data import TrainingData, training_data


def build(params: dict[str, Any], *, include_sex: bool = True) -> Any:
    options = params.copy()
    features = EXTRA if options.pop("expanded") else ()
    return pipeline(
        XGBRegressor(**options, n_jobs=1, random_state=42),
        features,
        include_sex=include_sex,
    )


def search(data: TrainingData, trials: int = 30) -> dict[str, Any]:
    if trials < 2:
        raise ValueError("Both reference configurations are required")
    x = data.frame.drop(columns="charges")
    y = data.frame.charges
    folds = KFold(5, shuffle=True, random_state=42)

    def objective(t: optuna.Trial) -> float:
        params = {
            "expanded": t.suggest_categorical("expanded", [False, True]),
            "n_estimators": t.suggest_int("n_estimators", 100, 400, step=25),
            "max_depth": t.suggest_int("max_depth", 2, 6),
            "learning_rate": t.suggest_float("learning_rate", 0.01, 0.2, log=True),
            "subsample": t.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": t.suggest_float("colsample_bytree", 0.6, 1.0),
            "reg_alpha": t.suggest_float("reg_alpha", 0.0, 10.0),
            "reg_lambda": t.suggest_float("reg_lambda", 0.001, 20.0, log=True),
        }
        errors = -cross_val_score(
            build(params),
            x,
            y,
            cv=folds,
            scoring="neg_mean_absolute_error",
            error_score="raise",
        )
        t.set_user_attr("fold_mae", errors.tolist())
        return float(errors.mean())

    study = optuna.create_study(
        direction="minimize", sampler=optuna.samplers.TPESampler(seed=42)
    )
    for expanded in (False, True):
        study.enqueue_trial(
            {
                "expanded": expanded,
                "n_estimators": 100,
                "max_depth": 3,
                "learning_rate": 0.05,
                "subsample": 1.0,
                "colsample_bytree": 1.0,
                "reg_alpha": 0.0,
                "reg_lambda": 1.0,
            }
        )
    study.optimize(objective, n_trials=trials)
    return {
        "dataset_sha256": data.dataset_sha256,
        "train_sha256": data.train_sha256,
        "seed": 42,
        "winner": study.best_trial.number,
        "trials": [
            {"params": t.params, "mae": t.value, "fold_mae": t.user_attrs["fold_mae"]}
            for t in study.trials
        ],
    }


if __name__ == "__main__":
    from time import perf_counter

    from ml.tracking import record_search

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    started = perf_counter()
    result = search(training_data())
    Path("docs/selection.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(record_search(Path("docs/selection.json"), perf_counter() - started))
    print(result["winner"], result["trials"][result["winner"]])
