"""Permit.io access control components for Langflow.

Langflow loads custom components from the folders on `LANGFLOW_COMPONENTS_PATH`. Point it at
`COMPONENTS_PATH` (`python -m permit_langflow` prints it) and Langflow lists the three components
under **permit**. They can also be imported from here to build flows in code.
"""

from pathlib import Path

from permit_langflow.components.permit.data_protection import DataProtectionComponent
from permit_langflow.components.permit.jwt_validator import JWTValidatorComponent
from permit_langflow.components.permit.permissions_check import PermissionsCheckComponent

COMPONENTS_PATH = Path(__file__).resolve().parent / "components"

__all__ = [
    "COMPONENTS_PATH",
    "DataProtectionComponent",
    "JWTValidatorComponent",
    "PermissionsCheckComponent",
]
