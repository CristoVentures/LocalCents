"""Package metadata."""

import runpy
from pathlib import Path
from unittest.mock import patch

import localcents


def test_version() -> None:
    assert localcents.__version__ == "0.1.0"


def test_main_module_invokes_cli_app() -> None:
    main_py = Path(localcents.__file__).resolve().parent / "__main__.py"
    with patch("localcents.cli.app") as mock_app:
        runpy.run_path(str(main_py), run_name="__main__")
    mock_app.assert_called_once()
