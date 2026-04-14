import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
VENV_PYTHON = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"


def main():
    python_executable = VENV_PYTHON if VENV_PYTHON.exists() else Path(sys.executable)
    subprocess.run(
        [str(python_executable), "-m", "streamlit", "run", str(PROJECT_ROOT / "app.py")],
        cwd=str(PROJECT_ROOT),
        check=False,
    )


if __name__ == "__main__":
    main()
