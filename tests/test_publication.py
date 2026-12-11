from deployment.results import DOCS, render


def test_published_results_match_evaluation() -> None:
    assert (DOCS / "results.md").read_text(encoding="utf-8") == render()
