"""Langflow component: lists the resource instances a user may do an action on.

Langflow loads each component file on its own, so this file imports nothing from its neighbours.
"""

import os
from typing import TYPE_CHECKING

from lfx.custom.custom_component.component import Component
from lfx.io import MessageTextInput, Output, SecretStrInput
from lfx.schema.message import Message
from permit import Permit

if TYPE_CHECKING:
    from permit.enforcement.enforcer import CheckQuery

DEFAULT_PDP_URL = os.environ.get("PERMIT_PDP_URL", "http://localhost:7766")


class DataProtectionComponent(Component):
    """Outputs the keys of the `resource_type` instances that the PDP lets the user `action`.

    With Filter IDs, it checks those instances in one bulk check, which evaluates every kind of
    rule, attribute-based (ABAC) included. Without, it asks the PDP for the user's permissions
    (`get_user_permissions`), which lists only the instances that the user's roles reach (RBAC and
    ReBAC), so an ABAC policy such as the tutorial's needs Filter IDs.
    """

    display_name = "Data Protection"
    description = "Outputs the IDs of the resource instances a user may do an action on."
    icon = "shield"
    name = "PermitDataProtection"

    inputs = [  # noqa: RUF012 (Langflow reads these class attributes)
        MessageTextInput(
            name="user_key",
            display_name="User ID",
            required=True,
            info="The key of the user, for example the User ID output of JWT Validator.",
        ),
        MessageTextInput(
            name="action",
            display_name="Action",
            required=True,
            info="The action to filter by, for example read.",
        ),
        MessageTextInput(
            name="resource_type",
            display_name="Resource Type",
            required=True,
            info="The resource type, for example booking.",
        ),
        MessageTextInput(
            name="filter_ids",
            display_name="Filter IDs",
            required=False,
            is_list=True,
            info="Instance keys to check. Empty: what the user roles reach (no ABAC rules).",
        ),
        MessageTextInput(
            name="pdp_url",
            display_name="PDP URL",
            required=True,
            value=DEFAULT_PDP_URL,
            info="URL of the Permit policy decision point (PDP).",
        ),
        SecretStrInput(
            name="api_key",
            display_name="API Key",
            required=True,
            value="PERMIT_API_KEY",
            info="The API key of the Permit environment the PDP is connected to.",
        ),
    ]
    outputs = [  # noqa: RUF012 (Langflow reads these class attributes)
        Output(display_name="Allowed IDs", name="allowed_ids", method="validate_auth"),
    ]

    def _filter_ids(self) -> list[str]:
        values = self.filter_ids if isinstance(self.filter_ids, list) else [self.filter_ids]
        ids: list[str] = []
        for value in values:
            ids.extend(part.strip() for part in str(value or "").split(","))
        return [key for key in ids if key]

    async def allowed_ids(self) -> list[str]:
        """The instance keys the PDP allows, in the order it lists or checks them."""
        permit = Permit(token=self.api_key, pdp=self.pdp_url)
        user, action, resource_type = str(self.user_key), str(self.action), str(self.resource_type)
        if keys := self._filter_ids():
            checks: list[CheckQuery] = [
                {"user": user, "action": action, "resource": {"type": resource_type, "key": key}}
                for key in keys
            ]
            answers = await permit.bulk_check(checks)
            return [key for key, allowed in zip(keys, answers, strict=True) if allowed]
        permissions = await permit.get_user_permissions(user, resource_types=[resource_type])
        permission = f"{resource_type}:{action}"
        allowed: list[str] = []
        for entry in permissions.values():
            resource = entry.get("resource") or {}
            if resource.get("type") == resource_type and permission in entry.get("permissions", []):
                allowed.append(str(resource["key"]))
        return allowed

    async def validate_auth(self) -> Message:
        """The allowed instance keys, comma-separated."""
        ids = await self.allowed_ids()
        text = ",".join(ids)
        self.status = ids
        return Message(text=text)
