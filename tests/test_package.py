import subprocess
import sys

from lfx.custom.utils import build_custom_components

import permit_langflow
from permit_langflow import COMPONENTS_PATH


def test_langflow_lists_the_three_components_under_permit() -> None:
    components = build_custom_components([str(COMPONENTS_PATH)])

    assert set(components) == {"permit"}
    assert set(components["permit"]) == {
        "PermitDataProtection",
        "PermitJWTValidator",
        "PermitPermissionsCheck",
    }
    display_names = {node["display_name"] for node in components["permit"].values()}
    assert display_names == {"Data Protection", "JWT Validator", "Permissions Check"}


def test_the_component_classes_are_exported() -> None:
    assert permit_langflow.__all__ == [
        "COMPONENTS_PATH",
        "DataProtectionComponent",
        "JWTValidatorComponent",
        "PermissionsCheckComponent",
    ]


def test_module_entry_point_prints_the_components_path() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "permit_langflow"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == str(COMPONENTS_PATH)
