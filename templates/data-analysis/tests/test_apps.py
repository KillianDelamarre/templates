"""Runs the dashboard and every notebook on the data in data/."""

import runpy
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).parent.parent


def test_dashboard_runs_and_filters() -> None:
    app = AppTest.from_file(str(ROOT / "dashboard.py"), default_timeout=30).run()
    assert not app.exception
    total = app.metric[0].value

    app.multiselect[0].set_value(app.multiselect[0].options[:1]).run()
    assert not app.exception
    assert app.metric[0].value != total

    app.multiselect[0].set_value([]).run()
    assert not app.exception
    assert app.info[0].value == "Pick at least one country."


@pytest.mark.parametrize(
    "notebook", sorted((ROOT / "notebooks").glob("*.py")), ids=lambda p: p.stem
)
def test_notebook_runs(notebook: Path) -> None:
    runpy.run_path(str(notebook), run_name="__main__")
