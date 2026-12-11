import json
import re

from deployment.results import DOCS, render


def test_published_results_match_evaluation() -> None:
    assert (DOCS / "results.md").read_text(encoding="utf-8") == render()


def test_local_documentation_links_resolve() -> None:
    root = DOCS.parent
    for page in [
        *root.glob("*.md"),
        *DOCS.rglob("*.md"),
        root / "data/README.md",
        root / "assistant/README.md",
    ]:
        for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if link.startswith(("https://", "http://", "#")):
                continue
            target = (page.parent / link.split("#")[0]).resolve()
            assert target.is_relative_to(root) and target.is_file(), (page, link)


def test_readme_reports_frozen_metrics() -> None:
    report = json.loads((DOCS / "evaluation.json").read_bytes())
    readme = (DOCS.parent / "README.md").read_text(encoding="utf-8")
    scores = report["metrics"]["primary"]["all"]
    for value in (
        f"${scores['mae']:,.2f}",
        f"${scores['rmse']:,.2f}",
        f"{scores['r2']:.4f}",
        f"{scores['coverage']:.2%}",
        f"${scores['width']:,.2f}",
        f"${report['explanations']['synthetic_example']['prediction']:,.2f}",
    ):
        assert value in readme
