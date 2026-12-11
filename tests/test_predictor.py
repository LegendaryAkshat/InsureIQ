import pytest

from backend.app.predictor import Predictor
from backend.app.schemas import Profile


def test_predictor(bundle, profile):
    service = Predictor(bundle)
    item = Profile(**profile)
    result = service.explain(item)
    assert result.baseline + sum(result.contributions.values()) == pytest.approx(
        result.prediction.estimated_charges, abs=0.11
    )
    assert (
        service.predict([item, item])[1].estimated_charges
        == result.prediction.estimated_charges
    )


def test_pin(bundle):
    with pytest.raises(ValueError, match="mismatch"):
        Predictor(bundle.model_copy(update={"metadata_sha256": "0" * 64}))
