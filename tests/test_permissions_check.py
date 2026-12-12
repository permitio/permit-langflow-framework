from collections.abc import Iterator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from lfx.io import SecretStrInput
from permit import PermitConnectionError

from permit_langflow.components.permit import permissions_check as module
from permit_langflow.components.permit.permissions_check import PermissionsCheckComponent


@pytest.fixture
def permit() -> Iterator[MagicMock]:
    """The Permit SDK client the component creates, with `check` mocked."""
    with patch.object(module, "Permit") as permit_class:
        permit_class.return_value.check = AsyncMock(return_value=True)
        yield permit_class


def checker(**overrides: str) -> PermissionsCheckComponent:
    component = PermissionsCheckComponent()
    values = {
        "user_key": "user-001",
        "action": "search",
        "resource": "flight",
        "pdp_url": "http://pdp:7000",
        "api_key": "env-key",
    }
    component.set(**(values | overrides))
    component._pre_run_setup()
    return component


@pytest.mark.usefixtures("permit")
async def test_allowed_fills_allowed_and_empties_denied() -> None:
    component = checker()

    assert (await component.allowed_result()).text == (
        "Permission granted for user-001 to search on flight"
    )
    assert (await component.denied_result()).text == ""


async def test_denied_fills_denied_and_empties_allowed(permit: MagicMock) -> None:
    permit.return_value.check.return_value = False
    component = checker(user_key="user-002")

    assert (await component.allowed_result()).text == ""
    assert (await component.denied_result()).text == (
        "Permission denied for user-002 to search on flight"
    )


async def test_both_outputs_share_one_pdp_call(permit: MagicMock) -> None:
    component = checker()

    await component.allowed_result()
    await component.denied_result()

    permit.return_value.check.assert_awaited_once()


async def test_a_new_run_asks_the_pdp_again(permit: MagicMock) -> None:
    component = checker()
    await component.allowed_result()
    permit.return_value.check.return_value = False

    component._pre_run_setup()

    assert (await component.allowed_result()).text == ""
    assert permit.return_value.check.await_count == 2


async def test_sends_the_key_and_the_pdp_url(permit: MagicMock) -> None:
    await checker().allowed_result()

    permit.assert_called_once_with(token="env-key", pdp="http://pdp:7000")
    permit.return_value.check.assert_awaited_once_with("user-001", "search", {"type": "flight"})


async def test_resource_instance_and_tenant(permit: MagicMock) -> None:
    await checker(resource="booking:booking-1001", action="create", tenant="acme").allowed_result()

    permit.return_value.check.assert_awaited_once_with(
        "user-001", "create", {"type": "booking", "key": "booking-1001", "tenant": "acme"}
    )


async def test_pdp_errors_are_not_turned_into_a_denial(permit: MagicMock) -> None:
    permit.return_value.check.side_effect = PermitConnectionError("PDP unreachable")

    with pytest.raises(PermitConnectionError, match="PDP unreachable"):
        await checker().allowed_result()


async def test_the_api_key_is_a_langflow_global_variable() -> None:
    api_key = next(field for field in PermissionsCheckComponent.inputs if field.name == "api_key")

    assert isinstance(api_key, SecretStrInput)
    assert api_key.value == "PERMIT_API_KEY"
    assert api_key.load_from_db is True
