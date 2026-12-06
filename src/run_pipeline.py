"""Run the whole workflow: weather download -> preparation -> notebook -> PDF report.

Usage (from the project root):
    python src/run_pipeline.py                  # everything
    python src/run_pipeline.py --skip-download  # reuse data/weather_hourly.csv
    python src/run_pipeline.py --skip-notebook  # only rebuild the datasets

Executing the notebook re-computes every result and refreshes the figures
in images/; the PDF report for the physician is then rebuilt from those results.
"""

import argparse
import sys
from pathlib import Path

import nbformat
from jupyter_client.kernelspec import KernelSpec
from jupyter_client.manager import KernelManager
from nbclient import NotebookClient

import build_report
import download_weather
import prepare_data
import prepare_weather

BASE_DIR = Path(__file__).resolve().parent.parent
NOTEBOOK = BASE_DIR / "notebooks" / "01_migraine_analysis.ipynb"


class CurrentPythonKernelManager(KernelManager):
    """Run the notebook with this interpreter (e.g. the project's .venv),
    whatever the globally registered "python3" kernel points to."""

    @property
    def kernel_spec(self):
        return KernelSpec(
            argv=[sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            display_name="Python 3",
            language="python",
        )


def execute_notebook(path: Path) -> None:
    notebook = nbformat.read(path, as_version=4)
    NotebookClient(
        notebook,
        kernel_manager_class=CurrentPythonKernelManager,
        timeout=600,
        resources={"metadata": {"path": str(path.parent)}},
    ).execute()
    nbformat.write(notebook, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--skip-download", action="store_true")
    parser.add_argument("--skip-notebook", action="store_true")
    args = parser.parse_args()

    if not args.skip_download:
        download_weather.download()
    prepare_weather.prepare()
    prepare_data.build()

    if not args.skip_notebook:
        execute_notebook(NOTEBOOK)
        print(f"Notebook executed: {NOTEBOOK.relative_to(BASE_DIR)}")
        build_report.build()


if __name__ == "__main__":
    main()
