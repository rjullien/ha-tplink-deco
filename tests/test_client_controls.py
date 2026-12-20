"""Tests for the experimental Deco device-page controls."""

from types import SimpleNamespace
from unittest.mock import AsyncMock
from unittest.mock import MagicMock
from unittest.mock import patch

from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError
from homeassistant.exceptions import Unauthorized
import pytest

import custom_components.tplink_deco as integration
from custom_components.tplink_deco import client_controls
from custom_components.tplink_deco.api import TplinkDecoApi
from custom_components.tplink_deco.const import CONF_EXPERIMENTAL_CLIENT_BLOCK_CONTROLS
from custom_components.tplink_deco.const import CONF_EXPERIMENTAL_CLIENT_RENAME_CONTROLS
from custom_components.tplink_deco.const import COORDINATOR_CLIENTS_KEY
from custom_components.tplink_deco.const import COORDINATOR_DECOS_KEY
from custom_components.tplink_deco.const import COORDINATOR_MOBILE_KEY
from custom_components.tplink_deco.const import COORDINATOR_MODE_KEY
from custom_components.tplink_deco.const import COORDINATOR_RESERVATIONS_KEY
from custom_components.tplink_deco.const import COORDINATOR_WIRELESS_KEY
from custom_components.tplink_deco.const import DOMAIN
from custom_components.tplink_deco.const import SERVICE_SET_CLIENT_BLOCKED
from custom_components.tplink_deco.exceptions import UnsupportedFirmwareException

ONLINE = "02:00:00:00:00:01"
BLOCKED = "02:00:00:00:00:02"


@pytest.fixture
def setup():
    hass = MagicMock()
    entry = SimpleNamespace(entry_id="one", data={})
    api = SimpleNamespace(async_get_blocked_clients=AsyncMock(return_value={}))
    decos = SimpleNamespace(api=api)
    clients = SimpleNamespace(
        data={ONLINE.replace(":", "-"): SimpleNamespace(name="Tablet", online=True)}
    )
    return hass, entry, {COORDINATOR_DECOS_KEY: decos, COORDINATOR_CLIENTS_KEY: clients}


@pytest.mark.asyncio
async def test_controls_are_opt_in_and_skip_unsupported_firmware(setup):
    hass, entry, data = setup
    read = data[COORDINATOR_DECOS_KEY].api.async_get_blocked_clients
    assert await client_controls.async_setup_client_block_controls(*setup) is None
    read.assert_not_awaited()

    entry.data[CONF_EXPERIMENTAL_CLIENT_BLOCK_CONTROLS] = True
    read.side_effect = UnsupportedFirmwareException("unsupported")
    with patch.object(client_controls, "async_dispatcher_send"):
        assert await client_controls.async_setup_client_block_controls(*setup) is None
    read.assert_awaited_once()


@pytest.mark.asyncio
async def test_setup_entry_with_client_controls_disabled_sends_no_control_requests(
    monkeypatch,
):
    async def refresh():
        return None

    def close_background_task(_hass, task, *, name):
        task.close()

    api = TplinkDecoApi(
        MagicMock(), "http://192.0.2.1", "admin", "test", verify_ssl=False
    )
    api._async_post = AsyncMock()
    data = {
        COORDINATOR_DECOS_KEY: SimpleNamespace(
            api=api,
            async_refresh=refresh,
            config_entry=SimpleNamespace(entry_id="entry"),
            data=SimpleNamespace(decos={}),
        ),
        COORDINATOR_CLIENTS_KEY: SimpleNamespace(async_refresh=refresh),
        COORDINATOR_MOBILE_KEY: SimpleNamespace(async_refresh=refresh),
        COORDINATOR_MODE_KEY: SimpleNamespace(async_refresh=refresh),
        COORDINATOR_RESERVATIONS_KEY: SimpleNamespace(async_refresh=refresh),
        COORDINATOR_WIRELESS_KEY: SimpleNamespace(async_refresh=refresh),
    }
    monkeypatch.setattr(
        integration, "async_create_config_data", AsyncMock(return_value=data)
    )
    monkeypatch.setattr(
        integration, "async_setup_syslog_forwarder", AsyncMock(return_value=None)
    )
    hass = SimpleNamespace(
        data={},
        config_entries=SimpleNamespace(async_forward_entry_setups=AsyncMock()),
    )
    entry = SimpleNamespace(
        entry_id="entry",
        data={
            CONF_EXPERIMENTAL_CLIENT_BLOCK_CONTROLS: False,
            CONF_EXPERIMENTAL_CLIENT_RENAME_CONTROLS: False,
        },
        async_create_background_task=close_background_task,
        async_on_unload=MagicMock(),
        add_update_listener=MagicMock(return_value=MagicMock()),
    )

    assert await integration.async_setup_entry(hass, entry)

    forms = [
        call.kwargs.get("params", {}).get("form")
        for call in api._async_post.await_args_list
    ]
    assert "black_list" not in forms
    assert not any(
        call.kwargs.get("params", {}).get("form") == "client_list"
        and call.kwargs.get("data", {}).get("operation") == "write"
        for call in api._async_post.await_args_list
    )


@pytest.mark.asyncio
async def test_blocked_client_stays_selectable_and_uses_admin_action(setup):
    hass, entry, data = setup
    entry.data[CONF_EXPERIMENTAL_CLIENT_BLOCK_CONTROLS] = True
    read = data[COORDINATOR_DECOS_KEY].api.async_get_blocked_clients
    read.return_value = {BLOCKED: "Offline laptop"}

    with patch.object(client_controls, "async_dispatcher_send"):
        controls = await client_controls.async_setup_client_block_controls(*setup)
        select = client_controls.DecoClientAccessSelect(controls)
        select.hass = hass
        unblock = client_controls.DecoClientAccessButton(controls, False)
        unblock.hass = hass
        hass.services.async_call = AsyncMock()
        assert select.current_option == client_controls.NO_CLIENT_SELECTED
        assert select.options[0] == client_controls.NO_CLIENT_SELECTED
        assert not unblock.available
        with pytest.raises(ServiceValidationError, match="Select a Deco client"):
            await unblock.async_press()
        assert f"Tablet ({ONLINE}) - not blocked" in select.options
        label = f"Offline laptop ({BLOCKED}) - blocked"
        assert label in select.options
        await select.async_select_option(label)
        assert select.current_option == label
        context = Context(user_id="operator")
        unblock.async_set_context(context)
        await unblock.async_press()
        hass.services.async_call.assert_awaited_once_with(
            DOMAIN,
            SERVICE_SET_CLIENT_BLOCKED,
            {"config_entry_id": "one", "mac": BLOCKED, "blocked": False},
            blocking=True,
            context=context,
        )
        controls.apply_verified_state(BLOCKED, False, "Offline laptop")
        assert select.current_option.endswith(" - not blocked")
        read.reset_mock()
        await select.async_select_option(client_controls.NO_CLIENT_SELECTED)
        assert select.current_option == client_controls.NO_CLIENT_SELECTED
        assert not unblock.available
        assert not client_controls.DecoClientAccessButton(controls, True).available
        read.assert_not_awaited()
        hass.services.async_call.assert_awaited_once()


@pytest.mark.asyncio
async def test_non_admin_cannot_change_shared_selection(setup):
    hass, entry, data = setup
    controls = client_controls.ClientBlockControls(
        hass, entry, data[COORDINATOR_DECOS_KEY], data[COORDINATOR_CLIENTS_KEY]
    )
    select = client_controls.DecoClientAccessSelect(controls)
    select.hass = hass
    select.async_set_context(Context(user_id="guest"))
    hass.auth.async_get_user = AsyncMock(return_value=SimpleNamespace(is_admin=False))
    with pytest.raises(Unauthorized):
        await select.async_select_option(select.options[1])
    assert controls.selected_mac is None
