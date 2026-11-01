import etl
from etl.__main__ import main


def test_package_has_version():
    assert etl.__version__ == "0.1.0"


def test_cli_accepts_known_commands():
    assert main(["fetch"]) == 0
    assert main(["build"]) == 0
