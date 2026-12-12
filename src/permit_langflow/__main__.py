"""Prints the folder to put on `LANGFLOW_COMPONENTS_PATH`.

LANGFLOW_COMPONENTS_PATH="$(python -m permit_langflow)" langflow run
"""

from permit_langflow import COMPONENTS_PATH


def main() -> None:
    """Print the components folder."""
    print(COMPONENTS_PATH)


if __name__ == '__main__':
    main()
