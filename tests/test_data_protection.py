from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from permit import PermitConnectionError

from permit_langflow.components.permit import data_protection as module
from permit_langflow.components.permit.data_protection import DataProtectionComponent

# The shape of the PDP's /user-permissions answer, keyed by tenant and by resource instance.
USER_PERMISSIONS: dict[str, Any] = {
    "__tenant:default": {
        "tenant": {"key": "default", "attributes": {}},
        "permissions": ["booking:create", "flight:search"],
    },
    "booking:booking-1001": {
        "resource": {"key": "booking-1001", "type": "booking", "attributes": {}},
        "permissions": ["booking:create", "booking:view"],
    },
    "booking:booking-1002": {
        "resource": {"key": "booking-1002", "type": "booking", "attributes": {}},
        "permissions": ["booking:view"],
    },
    "flight:fl-1": {
        "resource": {"key": "fl-1", "type": "flight", "attributes": {}},
        "permissions": ["booking:create"],
    },
}


@pytest.fixture
def permit() -> Iterator[MagicMock]:
    with patch.object(module, "Permit") as permit_class:
        client = permit_class.return_value
        client.get_user_permissions = AsyncMock(return_value=USER_PERMISSIONS)
        client.bulk_check = AsyncMock(return_value=[])
        yield permit_class


def protector(**overrides: Any) -> DataProtectionComponent:
    component = DataProtectionComponent()
    values = {
        "user_key": "user-001",
        "action": "create",
        "resource_type": "booking",
        "pdp_url": "http://pdp:7000",
        "api_key": "env-key",
    }
    component.set(**(values | overrides))
    return component


async def test_lists_the_instances_of_the_type_with_the_permission(permit: MagicMock) -> None:
    result = await protector().validate_auth()

    assert result.text == "booking-1001"
    permit.return_value.get_user_permissions.assert_awaited_once_with(
        "user-001", resource_types=["booking"]
    )


async def test_no_instances_gives_an_empty_list(permit: MagicMock) -> None:
    permit.return_value.get_user_permissions.return_value = {}

    assert (await protector().validate_auth()).text == ""


async def test_filter_ids_are_bulk_checked(permit: MagicMock) -> None:
    permit.return_value.bulk_check.return_value = [True, False, True]

    result = await protector(filter_ids=["b-1, b-2", "b-3", ""]).validate_auth()

    assert result.text == "b-1,b-3"
    permit.return_value.get_user_permissions.assert_not_awaited()
    checks = permit.return_value.bulk_check.await_args.args[0]
    assert [check["resource"] for check in checks] == [
        {"type": "booking", "key": "b-1"},
        {"type": "booking", "key": "b-2"},
        {"type": "booking", "key": "b-3"},
    ]
    assert {(check["user"], check["action"]) for check in checks} == {("user-001", "create")}


async def test_a_single_filter_id_string(permit: MagicMock) -> None:
    permit.return_value.bulk_check.return_value = [False]

    assert (await protector(filter_ids="b-9").validate_auth()).text == ""


async def test_pdp_errors_propagate(permit: MagicMock) -> None:
    permit.return_value.get_user_permissions.side_effect = PermitConnectionError("no PDP")

    with pytest.raises(PermitConnectionError, match="no PDP"):
        await protector().validate_auth()
