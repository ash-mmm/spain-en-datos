"""Execute a saved inspection notebook with this Python's fresh offline kernel."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = {
    "epa_unemployment_annual.ipynb": 1,
    "01_EDA_trabajo_y_empleo.ipynb": 0,
}

# Runs before notebook cells. Jupyter's existing local ZMQ transport stays available.
# No notebook code needs Python socket networking; source refresh is a separate CLI.
OFFLINE_GUARD = """import sys
def _block_network(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise RuntimeError("Notebook execution is offline; use the explicit source-refresh command")
sys.addaudithook(_block_network)
"""


def input_checksums():
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for folder in (ROOT / "data/raw", ROOT / "data/processed")
            for path in folder.rglob("*") if path.is_file()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", nargs="?", choices=NOTEBOOKS,
                        default="epa_unemployment_annual.ipynb")
    parser.add_argument("--check", action="store_true", help="Execute and validate without saving notebook outputs")
    args = parser.parse_args()
    path = ROOT / "notebooks" / args.notebook
    before = input_checksums()
    # Keep runtime files in the ignored project cache, including in restricted shells.
    for name, directory in {
        "IPYTHONDIR": "ipython",
        "JUPYTER_RUNTIME_DIR": "jupyter",
        "MPLCONFIGDIR": "matplotlib",
    }.items():
        cache_path = ROOT / ".cache" / directory
        cache_path.mkdir(parents=True, exist_ok=True)
        os.environ[name] = str(cache_path)

    import nbformat
    from jupyter_client import KernelManager
    from nbclient import NotebookClient

    notebook = nbformat.read(path, as_version=4)
    nbformat.validate(notebook)
    manager = KernelManager(kernel_name="python3")
    # Explicitly use the caller's virtual environment; no global kernel installation.
    manager.kernel_spec.argv[0] = sys.executable
    client = NotebookClient(
        notebook, km=manager, timeout=120, allow_errors=False,
        record_timing=False, resources={"metadata": {"path": str(ROOT)}},
        extra_arguments=["--IPKernelApp.exec_lines=" + json.dumps([OFFLINE_GUARD])],
    )
    client.execute(cleanup_kc=True)
    nbformat.validate(notebook)
    plots = sum("image/png" in output.get("data", {})
                for cell in notebook.cells if cell.cell_type == "code"
                for output in cell.outputs)
    if plots != NOTEBOOKS[args.notebook]:
        raise RuntimeError(f"Expected {NOTEBOOKS[args.notebook]} plot(s); found {plots}")
    if input_checksums() != before:
        raise RuntimeError("A source or prepared input changed during notebook execution")
    if not args.check:
        nbformat.write(notebook, path)
    print(f"Executed and validated {path.relative_to(ROOT)}: {plots} plot(s); input checksums unchanged.")


if __name__ == "__main__":
    main()
