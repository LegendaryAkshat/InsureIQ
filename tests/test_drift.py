import pytest

from backend.app.db import Store
from ml.drift import divergence, experiment, histograms, ks
from ml.simulate import publish
from tests.test_benchmark import sample


def test_publish(settings):
    db = Store(settings.database_url.get_secret_value())
    report = experiment(sample())
    publish(db, "fixture", report)
    saved = db.latest("fixture")
    assert saved["window"].startswith("Synthetic")
    assert saved["statistics"] == report["statistics"]
    assert db.latest("other")["window"] is None
    db.engine.dispose()


def test_distances():
    assert divergence([2, 0], [4, 0]) == (0, 0)
    assert divergence([0, 1], [1, 0])[1] == pytest.approx(1)
    assert ks([1, 1, 2], [1, 2, 2]) == pytest.approx(1 / 3)
    assert ks([1, 2], [3, 4]) == 1


@pytest.mark.parametrize(
    "a,b", [([], []), ([0], [1]), ([1], [1, 2]), ([1, -1], [1, 1])]
)
def test_invalid(a, b):
    with pytest.raises(ValueError):
        divergence(a, b)


def test_shift():
    data = sample().drop(columns="charges")
    result = experiment(data)
    assert not any(result["control"].values())
    for key in ("age_psi", "age_ks", "smoker_js"):
        assert result["statistics"][key] > 0
    assert result["statistics"]["bmi_psi"] == 0
    assert histograms(data) == result["reference"]
    with pytest.raises(ValueError):
        histograms(data.assign(region="unknown"))
