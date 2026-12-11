import pytest

from insureiq_agent.tools import EXAMPLES, TOOLS, compare_scenarios, get_prediction


def test_examples_reconstruct_estimates():
    for item in EXAMPLES:
        result = item["result"]
        assert (
            abs(
                result["baseline"]
                + sum(result["contributions"].values())
                - result["prediction"]["estimated_charges"]
            )
            < 0.1
        )


def test_order_and_range():
    assert "-3,748.73" in compare_scenarios("2", "1")["answer"]
    assert "+0.00" in compare_scenarios("2", "2")["answer"]
    for bad in ("0", "5", "-1", "01", "1.0", "", None, True):
        with pytest.raises(ValueError):
            get_prediction(bad)


def test_evidence():
    for name, fn in TOOLS.items():
        args = (
            ("1", "2")
            if name == "compare_scenarios"
            else ("1",)
            if name.endswith("_prediction")
            else ()
        )
        result = fn(*args)
        assert result["source"] and result["answer"]
