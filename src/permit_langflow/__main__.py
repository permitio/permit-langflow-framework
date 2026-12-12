"""Prints the folder to put on `LANGFLOW_COMPONENTS_PATH`.

LANGFLOW_COMPONENTS_PATH="$(python -m permit_langflow)" langflow run
"""

import sys

from permit_langflow import COMPONENTS_PATH


def main() -> None:
    """Print the components folder."""
    sys.stdout.write(f"{COMPONENTS_PATH}\n")


if __name__ == "__main__":
    main()
