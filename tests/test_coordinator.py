"""Tests for coordinator models and update logic."""

from __future__ import annotations

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from unittest.mock import AsyncMock
from unittest.mock import MagicMock

import aiohttp
from homeassistant.components.sensor.const import SensorDeviceClass
from homeassistant.components.sensor.const import SensorStateClass
from homeassistant.const import EntityCategory
from homeassistant.const import SIGNAL_STRENGTH_DECIBELS_MILLIWATT
from homeassistant.const import UnitOfDataRate
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed
import pytest

from custom_components.tplink_deco.coordinator import (
    async_call_and_propagate_config_error,
)
from custom_components.tplink_deco.coordinator import TpLinkDeco
from custom_components.tplink_deco.coordinator import TpLinkDecoClient
from custom_components.tplink_deco.coordinator import TpLinkDecoData
from custom_components.tplink_deco.coordinator import TplinkDecoClientUpdateCoordinator
from custom_components.tplink_deco.coordinator import TplinkDecoUpdateCoordinator
from custom_components.tplink_deco.coordinator import filter_invalid_ip
from custom_components.tplink_deco.diagnostics import _client_diagnostics
from custom_components.tplink_deco.diagnostics import _coordinator_diagnostics
from custom_components.tplink_deco.diagnostics import _deco_diagnostics
from custom_components.tplink_deco.exceptions import LoginInvalidException
from custom_components.tplink_deco.exceptions import TimeoutException
from custom_components.tplink_deco.exceptions import UnexpectedApiException
from custom_components.tplink_deco.sensor import COORDINATOR_HEALTH_SENSOR_DESCRIPTIONS
from custom_components.tplink_deco.sensor import DIAGNOSTIC_SENSOR_DESCRIPTIONS


def _make_hass() -> MagicMock:
    hass = MagicMock()
    hass.loop.call_soon = MagicMock()
    return hass


def _make_config_entry() -> MagicMock:
    entry = MagicMock()
    entry.entry_id = "test_entry"
    return entry


def _master_deco_dict(mac: str = "AA:BB:CC:DD:EE:01") -> dict:
    return {
        "mac": mac,
        "nickname": "master_deco",
        "device_ip": "192.168.1.1",
        "group_status": "connected",
        "inet_status": "online",
        "role": "master",
        "connection_type": "wifi",
        "signal_level": {"band2_4": -50, "band5": -60},
    }


def _slave_deco_dict(mac: str = "AA:BB:CC:DD:EE:02") -> dict:
    return {
        "mac": mac,
        "nickname": "bedroom",
        "device_ip": "192.168.1.2",
        "group_status": "connected",
        "inet_status": "connected",
        "role": "slave",
    }


def _make_client_coordinator(api, old_clients=None):
    master = TpLinkDeco("AA:BB:CC:DD:EE:01")
    deco_coord = MagicMock()
    deco_coord.paused = False
    deco_coord.data = TpLinkDecoData(master_deco=master, decos={master.mac: master})
    coordinator = TplinkDecoClientUpdateCoordinator(
        _make_hass(),
        api,
        _make_config_entry(),
        deco_coord,
        consider_home_seconds=180,
        data=old_clients,
    )
    return coordinator, master


def _old_online_clients(count, deco_mac, last_activity):
    clients = {}
    for index in range(count):
        mac = f"11:22:33:44:55:{index:02X}"
        client = TpLinkDecoClient(mac)
        client.online = True
        client.deco_mac = deco_mac
        client.last_activity = last_activity
        clients[mac] = client
    return clients


class TestTpLinkDecoModel:
    def test_update_with_custom_nickname(self):
        deco = TpLinkDeco("AA:BB:CC:DD:EE:01")
        deco.update({"mac": "AA:BB:CC:DD:EE:01", "custom_nickname": "Office Deco"})
        assert deco.name == "Office Deco"

    def test_update_nickname_snake_case_and_invalid_ip(self):
        deco = TpLinkDeco("AA:BB:CC:DD:EE:01")
        deco.update(_slave_deco_dict())
        assert deco.name == "Bedroom"
        assert filter_invalid_ip("192.168.1.10") == "192.168.1.10"
        assert filter_invalid_ip("not-an-ip") is None
        assert deco.online is True
        assert deco.master is False
        assert deco.internet_online is True

    def test_update_master_and_performance_fields(self):
        deco = TpLinkDeco("AA:BB:CC:DD:EE:01")
        deco.update(_master_deco_dict())
        assert deco.master is True
        assert deco.ip_address == "192.168.1.1"
        assert deco.signal_band2_4 == -50

    def test_update_extended_fields_and_extra(self):
        deco = TpLinkDeco("AA:BB:CC:DD:EE:02")
        deco.update(
            {
                "mac": "AA:BB:CC:DD:EE:02",
                "role": "slave",
                "signal_level": {"band2_4": "2", "band5": "3", "band6": "4"},
                "signal_strength": {
                    "band2_4": "-51",
                    "band5": "-62",
                    "band6": "-70",
                },
                "inet_error_msg": "well",
                "previous": "",
                "parent_device_id": "fake-parent-id",
                "device_id": "fake-device-id",
                "easymesh_role": "agent",
                "rx_rate_list": {"band2_4": 12, "band5": 34},
                "tx_rate_list": {"band2_4": 56, "band5": 78},
                "wired_port_list": [
                    {
                        "mac": "22:33:44:55:66:01",
                        "port": 1,
                        "port_speed": "1000",
                    },
                    {
                        "mac": "22:33:44:55:66:02",
                        "port": 1,
                        "port_speed": "1000",
                    },
                    {
                        "mac": "22:33:44:55:66:03",
                        "port": "2",
                        "port_speed": "100",
                    },
                ],
                "nand_flash": "128MB",
                "product_level": 2,
                "future_field": "future-value",
                "scalar_list": ["one", 2, True],
                "default_ssid": "Deco",
                "nested_field": {"ignored": "value"},
                "nested_list": [{"ignored": "value"}],
                "connection_type": "wifi",
                "master": False,
            }
        )

        assert deco.signal_strength_band2_4 == -51
        assert deco.signal_strength_band5 == -62
        assert deco.signal_strength_band6 == -70
        assert deco.signal_band6 == "4"
        assert deco.internet_status_message == "well"
        assert deco.parent_mac is None
        assert deco.parent_device_id == "fake-parent-id"
        assert deco.device_id == "fake-device-id"
        assert deco.easymesh_role == "agent"
        assert deco.rx_rate_band2_4 == 12
        assert deco.rx_rate_band5 == 34
        assert deco.tx_rate_band2_4 == 56
        assert deco.tx_rate_band5 == 78
        assert deco.wired_ports == {
            "1": {"speed": 1000, "clients": 2},
            "2": {"speed": 100, "clients": 1},
        }
        assert deco.wired_port_speed_min == 100
        assert deco.extra == {
            "nand_flash": "128MB",
            "product_level": 2,
            "future_field": "future-value",
            "scalar_list": ["one", 2, True],
            "master": False,
        }
        assert "default_ssid" not in deco.extra
        assert "wired_port_list" not in deco.extra
        assert "signal_strength" not in deco.extra
        assert "nested_field" not in deco.extra
        assert "nested_list" not in deco.extra

    def test_update_missing_or_invalid_signal_strength_and_wired_ports(self):
        deco = TpLinkDeco("AA:BB:CC:DD:EE:01")
        deco.update({"mac": "AA:BB:CC:DD:EE:01", "role": "master"})

        assert deco.master is True
        assert deco.signal_strength_band2_4 is None
        assert deco.signal_strength_band5 is None
        assert deco.signal_strength_band6 is None
        assert deco.wired_ports == {}
        assert deco.wired_port_speed_min is None

        deco.update(
            {
                "signal_strength": {
                    "band2_4": "invalid",
                    "band5": None,
                    "band6": "-65",
                },
                "wired_port_list": [{"port": "1", "port_speed": "unknown"}],
            }
        )

        assert deco.signal_strength_band2_4 is None
        assert deco.signal_strength_band5 is None
        assert deco.signal_strength_band6 == -65
        assert deco.wired_ports == {"1": {"speed": None, "clients": 1}}
        assert deco.wired_port_speed_min is None

    def test_update_invalid_ip(self):
        deco = TpLinkDeco("AA:BB:CC:DD:EE:01")
        deco.update({"mac": "AA:BB:CC:DD:EE:01", "device_ip": "not-an-ip"})
        assert deco.ip_address is None

    def test_update_inet_status_bool(self):
        deco = TpLinkDeco("AA:BB:CC:DD:EE:01")
        deco.update({"mac": "AA:BB:CC:DD:EE:01", "inet_status": 1})
        assert deco.internet_online is True


class TestTpLinkDecoClientModel:
    def test_update_connected_client(self):
        client = TpLinkDecoClient("11:22:33:44:55:66")
        now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
        client.update(
            {
                "mac": "11:22:33:44:55:66",
                "name": "Phone",
                "ip": "192.168.1.50",
                "down_speed": 8000,
                "up_speed": 4000,
                "client_type": "phone",
                "wire_type": "wireless",
                "client_mesh": True,
                "access_host": "router.local",
                "space_id": "fake-space-id",
                "enable_priority": False,
                "remain_time": 0,
                "owner_id": "fake-owner-id",
                "future_field": "future-client-value",
                "nested_field": {"ignored": "value"},
            },
            "AA:BB:CC:DD:EE:01",
            now,
        )
        assert client.name == "Phone"
        assert client.online is True
        assert client.down_kilobytes_per_s == 1000.0
        assert client.up_kilobytes_per_s == 500.0
        assert client.deco_mac == "AA:BB:CC:DD:EE:01"
        assert client.last_activity == now
        assert client.client_type == "phone"
        assert client.wire_type == "wireless"
        assert client.client_mesh is True
        assert client.extra == {
            "access_host": "router.local",
            "space_id": "fake-space-id",
            "enable_priority": False,
            "remain_time": 0,
            "owner_id": "fake-owner-id",
            "future_field": "future-client-value",
        }


def test_extended_diagnostic_sensor_descriptions():
    deco = TpLinkDeco("AA:BB:CC:DD:EE:01")
    deco.update(
        {
            "signal_strength": {"band2_4": "-51", "band5": -62, "band6": "-70"},
            "inet_error_msg": "well",
            "wired_port_list": [{"port": 1, "port_speed": "100"}],
        }
    )
    descriptions = {
        description.key: description
        for description in DIAGNOSTIC_SENSOR_DESCRIPTIONS
        if description.key
        in {
            "signal_strength_2_4ghz",
            "signal_strength_5ghz",
            "signal_strength_6ghz",
            "internet_status_message",
            "wired_port_speed_min",
        }
    }

    assert descriptions["signal_strength_2_4ghz"].value_fn(deco) == -51
    assert descriptions["signal_strength_5ghz"].value_fn(deco) == -62
    assert descriptions["signal_strength_6ghz"].value_fn(deco) == -70
    assert descriptions["internet_status_message"].value_fn(deco) == "well"
    assert descriptions["wired_port_speed_min"].value_fn(deco) == 100

    for key in (
        "signal_strength_2_4ghz",
        "signal_strength_5ghz",
        "internet_status_message",
        "wired_port_speed_min",
    ):
        assert descriptions[key].entity_registry_enabled_default is True
        assert descriptions[key].entity_category == EntityCategory.DIAGNOSTIC
    assert descriptions["signal_strength_6ghz"].entity_registry_enabled_default is False
    assert (
        descriptions["signal_strength_6ghz"].entity_category
        == EntityCategory.DIAGNOSTIC
    )
    for key in (
        "signal_strength_2_4ghz",
        "signal_strength_5ghz",
        "signal_strength_6ghz",
    ):
        assert descriptions[key].device_class == SensorDeviceClass.SIGNAL_STRENGTH
        assert descriptions[key].native_unit_of_measurement == (
            SIGNAL_STRENGTH_DECIBELS_MILLIWATT
        )
        assert descriptions[key].state_class == SensorStateClass.MEASUREMENT
    assert (
        descriptions["wired_port_speed_min"].native_unit_of_measurement
        == UnitOfDataRate.MEGABITS_PER_SECOND
    )
    assert (
        descriptions["wired_port_speed_min"].state_class == SensorStateClass.MEASUREMENT
    )


def test_extended_diagnostics_include_fields_and_redact_identifiers():
    deco = TpLinkDeco("AA:BB:CC:DD:EE:01")
    deco.update(
        {
            "signal_strength": {"band2_4": "-51"},
            "signal_level": {"band6": "4"},
            "inet_error_msg": "well",
            "previous": "11:22:33:44:55:66",
            "parent_device_id": "fake-parent-id",
            "device_id": "fake-device-id",
            "default_ssid": "fake-wifi-name",
            "wired_port_list": [{"port": 1, "port_speed": 1000}],
            "future_field": "safe-value",
        }
    )
    deco_diagnostics = _deco_diagnostics(deco, "deco_1")
    client = TpLinkDecoClient("11:22:33:44:55:66")
    client.update(
        {
            "mac": client.mac,
            "client_type": "phone",
            "wire_type": "wireless",
            "client_mesh": True,
            "access_host": "private-host",
            "space_id": "fake-space-id",
            "owner_id": "fake-owner-id",
            "future_field": "safe-client-value",
        },
        deco.mac,
        datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc),
    )
    client_diagnostics = _client_diagnostics(
        client,
        "client_1",
        {deco.mac: "deco_1"},
    )

    assert deco_diagnostics["signal_strength_2_4_ghz"] == -51
    assert deco_diagnostics["signal_6_ghz"] == "4"
    assert deco_diagnostics["wired_port_speed_min"] == 1000
    assert deco_diagnostics["extra"]["future_field"] == "safe-value"
    assert "11:22:33:44:55:66" not in str(deco_diagnostics)
    assert "fake-parent-id" not in str(deco_diagnostics)
    assert "fake-device-id" not in str(deco_diagnostics)
    assert "fake-wifi-name" not in str(deco_diagnostics)
    assert client_diagnostics["client_type"] == "phone"
    assert client_diagnostics["wire_type"] == "wireless"
    assert client_diagnostics["client_mesh"] is True
    assert client_diagnostics["extra"]["future_field"] == "safe-client-value"
    assert "private-host" not in str(client_diagnostics)
    assert "fake-space-id" not in str(client_diagnostics)
    assert "fake-owner-id" not in str(client_diagnostics)


@pytest.mark.asyncio
async def test_async_call_and_propagate_config_error_success():
    async def ok():
        return "done"

    assert await async_call_and_propagate_config_error(ok) == "done"


@pytest.mark.asyncio
async def test_async_call_and_propagate_config_error_auth():
    async def fail():
        raise LoginInvalidException(2)

    with pytest.raises(ConfigEntryAuthFailed):
        await async_call_and_propagate_config_error(fail)


@pytest.mark.asyncio
async def test_deco_coordinator_update_adds_new_deco():
    hass = _make_hass()
    api = MagicMock()
    api.async_list_devices = AsyncMock(return_value=[_master_deco_dict()])
    api.async_get_performance = AsyncMock(
        return_value={"result": {"cpu_usage": 0.42, "mem_usage": 0.55}}
    )

    coordinator = TplinkDecoUpdateCoordinator(hass, api, _make_config_entry())
    data = await coordinator._async_update_data()

    assert len(data.decos) == 1
    assert data.master_deco is not None
    assert data.master_deco.cpu_usage_raw == 42.0
    assert data.master_deco.mem_usage_raw == 55.0
    hass.loop.call_soon.assert_called_once()


@pytest.mark.asyncio
async def test_deco_coordinator_survives_performance_failure():
    """A failing performance endpoint must not invalidate the mesh refresh."""
    hass = _make_hass()
    api = MagicMock()
    api.async_list_devices = AsyncMock(return_value=[_master_deco_dict()])
    api.async_get_performance = AsyncMock(
        side_effect=UnexpectedApiException("performance form not supported")
    )

    coordinator = TplinkDecoUpdateCoordinator(hass, api, _make_config_entry())
    data = await coordinator._async_update_data()

    # Mesh data is still refreshed.
    assert len(data.decos) == 1
    assert data.master_deco is not None
    assert data.master_deco.online is True
    # CPU/memory simply stay unknown instead of breaking the update.
    assert data.master_deco.cpu_usage_raw is None
    assert data.master_deco.mem_usage_raw is None
    # The Deco coordinator is still considered healthy.
    assert coordinator.health.last_successful_update is not None
    assert coordinator.health.consecutive_failures == 0


@pytest.mark.asyncio
async def test_deco_coordinator_keeps_previous_cpu_on_performance_failure():
    """Existing CPU/memory values must not be reset when performance fails."""
    hass = _make_hass()
    api = MagicMock()
    api.async_list_devices = AsyncMock(return_value=[_master_deco_dict()])
    api.async_get_performance = AsyncMock(
        return_value={"result": {"cpu_usage": 0.40, "mem_usage": 0.50}}
    )

    coordinator = TplinkDecoUpdateCoordinator(hass, api, _make_config_entry())
    first = await coordinator._async_update_data()
    coordinator.data = first
    assert first.master_deco.cpu_usage_raw == 40.0

    api.async_get_performance = AsyncMock(side_effect=TimeoutException("timed out"))
    second = await coordinator._async_update_data()

    assert second.master_deco.cpu_usage_raw == 40.0
    assert second.master_deco.mem_usage_raw == 50.0


@pytest.mark.asyncio
async def test_deco_coordinator_performance_auth_failure_still_propagates():
    """Auth errors must not be swallowed by the performance guard."""
    hass = _make_hass()
    api = MagicMock()
    api.async_list_devices = AsyncMock(return_value=[_master_deco_dict()])
    api.async_get_performance = AsyncMock(side_effect=LoginInvalidException(2))

    coordinator = TplinkDecoUpdateCoordinator(hass, api, _make_config_entry())

    with pytest.raises(ConfigEntryAuthFailed):
        await coordinator._async_update_data()

    assert coordinator.health.consecutive_failures == 1


@pytest.mark.asyncio
async def test_deco_coordinator_marks_missing_deco_offline():
    hass = _make_hass()
    old = TpLinkDeco("AA:BB:CC:DD:EE:02")
    old.online = True
    old.internet_online = True

    api = MagicMock()
    api.async_list_devices = AsyncMock(return_value=[_master_deco_dict()])
    api.async_get_performance = AsyncMock(return_value={"result": {}})

    coordinator = TplinkDecoUpdateCoordinator(
        hass,
        api,
        _make_config_entry(),
        data=TpLinkDecoData(decos={"AA:BB:CC:DD:EE:02": old}),
    )
    data = await coordinator._async_update_data()

    assert data.decos["AA:BB:CC:DD:EE:02"].online is False
    assert data.decos["AA:BB:CC:DD:EE:02"].internet_online is False


@pytest.mark.asyncio
async def test_deco_coordinator_paused_returns_cached_data():
    hass = _make_hass()
    api = MagicMock()
    cached = TpLinkDecoData(
        decos={"AA:BB:CC:DD:EE:01": TpLinkDeco("AA:BB:CC:DD:EE:01")}
    )

    coordinator = TplinkDecoUpdateCoordinator(
        hass, api, _make_config_entry(), data=cached
    )
    coordinator.paused = True
    data = await coordinator._async_update_data()

    assert data is cached
    api.async_list_devices.assert_not_called()


@pytest.mark.asyncio
async def test_client_coordinator_empty_decos_returns_existing():
    hass = _make_hass()
    api = MagicMock()
    deco_coord = MagicMock()
    deco_coord.paused = False
    deco_coord.data = TpLinkDecoData(decos={})

    existing = {"11:22:33:44:55:66": TpLinkDecoClient("11:22:33:44:55:66")}
    coordinator = TplinkDecoClientUpdateCoordinator(
        hass,
        api,
        _make_config_entry(),
        deco_coord,
        consider_home_seconds=180,
        data=existing,
    )

    data = await coordinator._async_update_data()
    assert data is existing
    api.async_list_clients.assert_not_called()


@pytest.mark.asyncio
async def test_client_coordinator_5xx_all_nodes_fallback(monkeypatch):
    """All per-node 5xx failures force a global client query."""
    hass = _make_hass()
    api = MagicMock()
    master = TpLinkDeco("AA:BB:CC:DD:EE:01")
    master.mac = "AA:BB:CC:DD:EE:01"
    slave = TpLinkDeco("AA:BB:CC:DD:EE:02")
    slave.mac = "AA:BB:CC:DD:EE:02"

    deco_coord = MagicMock()
    deco_coord.paused = False
    deco_coord.data = TpLinkDecoData(
        master_deco=master,
        decos={
            master.mac: master,
            slave.mac: slave,
        },
    )

    err_502 = aiohttp.ClientResponseError(
        request_info=MagicMock(),
        history=(),
        status=502,
        message="Bad Gateway",
    )
    api.async_list_clients = AsyncMock(
        side_effect=[
            err_502,  # master per-node
            err_502,  # slave per-node
            [{"mac": "11:22:33:44:55:66", "name": "Phone", "ip": "192.168.1.5"}],
        ]
    )

    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )

    coordinator = TplinkDecoClientUpdateCoordinator(
        hass,
        api,
        _make_config_entry(),
        deco_coord,
        consider_home_seconds=180,
    )
    data = await coordinator._async_update_data()

    assert "11:22:33:44:55:66" in data
    assert data["11:22:33:44:55:66"].name == "Phone"
    assert api.async_list_clients.call_count == 3
    assert coordinator.client_query_mode == "global_fallback"


@pytest.mark.asyncio
async def test_per_node_5xx_cycle_does_not_relogin(api, mock_session, monkeypatch):
    master_mac = "AA:BB:CC:DD:EE:01"
    satellite_macs = [
        "AA:BB:CC:DD:EE:02",
        "AA:BB:CC:DD:EE:03",
        "AA:BB:CC:DD:EE:04",
    ]
    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )

    old_clients = {}
    old_client_macs = []
    for index, deco_mac in enumerate([master_mac, *satellite_macs], start=1):
        client_mac = f"11:22:33:44:55:{index:02X}"
        client = TpLinkDecoClient(client_mac)
        client.online = True
        client.deco_mac = deco_mac
        client.last_activity = (
            fixed_now if index == 1 else fixed_now - timedelta(hours=1)
        )
        old_clients[client_mac] = client
        old_client_macs.append(client_mac)

    coordinator, master = _make_client_coordinator(api, old_clients)
    decos = {master.mac: master}
    decos.update({mac: TpLinkDeco(mac) for mac in satellite_macs})
    coordinator._deco_update_coordinator.data = TpLinkDecoData(
        master_deco=master,
        decos=decos,
    )

    api._stok = "token"
    api._cookie = "sysauth=abc"
    api._seq = 1
    api._encode_payload = MagicMock(return_value="payload")
    api._decrypt_data = MagicMock(
        return_value={
            "error_code": 0,
            "result": {
                "client_list": [
                    {
                        "mac": old_client_macs[0],
                        "name": "VXBkYXRlZCBtYXN0ZXI=",
                        "ip": "192.168.1.10",
                    },
                    {
                        "mac": "11:22:33:44:55:99",
                        "name": "RnJlc2ggbWFzdGVy",
                        "ip": "192.168.1.11",
                    },
                ]
            },
        }
    )

    master_response = MagicMock()
    master_response.status = 200
    master_response.history = ()
    master_response.headers.getall.return_value = []
    master_response.json = AsyncMock(
        return_value={"error_code": 0, "data": "encrypted"}
    )

    satellite_response = MagicMock()
    satellite_response.raise_for_status.side_effect = aiohttp.ClientResponseError(
        request_info=MagicMock(),
        history=(),
        status=502,
        message="Bad Gateway",
    )
    mock_session.post.side_effect = [
        master_response,
        satellite_response,
        satellite_response,
        satellite_response,
    ]

    data = await coordinator._async_update_data()

    assert mock_session.post.call_count == 4
    assert api._stok == "token"
    assert api._cookie == "sysauth=abc"
    assert api._seq == 1
    assert data[old_client_macs[0]].name == "Updated master"
    assert data["11:22:33:44:55:99"].name == "Fresh master"
    assert data["11:22:33:44:55:99"].deco_mac == master.mac
    for client_mac in old_client_macs[1:]:
        assert data[client_mac].online is True


@pytest.mark.asyncio
async def test_client_coordinator_partial_node_failure_keeps_mapping(monkeypatch):
    """A single node 5xx must not force global fallback or wipe peer clients."""
    hass = _make_hass()
    api = MagicMock()
    master = TpLinkDeco("AA:BB:CC:DD:EE:01")
    master.mac = "AA:BB:CC:DD:EE:01"
    slave = TpLinkDeco("AA:BB:CC:DD:EE:02")
    slave.mac = "AA:BB:CC:DD:EE:02"

    deco_coord = MagicMock()
    deco_coord.paused = False
    deco_coord.data = TpLinkDecoData(
        master_deco=master,
        decos={
            master.mac: master,
            slave.mac: slave,
        },
    )

    old_slave_client = TpLinkDecoClient("AA:11:22:33:44:55")
    old_slave_client.deco_mac = slave.mac
    old_slave_client.online = True
    old_slave_client.last_activity = datetime(2026, 7, 11, 11, 59, tzinfo=timezone.utc)

    err_502 = aiohttp.ClientResponseError(
        request_info=MagicMock(),
        history=(),
        status=502,
        message="Bad Gateway",
    )
    api.async_list_clients = AsyncMock(
        side_effect=[
            [{"mac": "11:22:33:44:55:66", "name": "Phone", "ip": "192.168.1.5"}],
            err_502,  # slave times out / 5xx
        ]
    )

    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )

    coordinator = TplinkDecoClientUpdateCoordinator(
        hass,
        api,
        _make_config_entry(),
        deco_coord,
        consider_home_seconds=180,
        data={"AA:11:22:33:44:55": old_slave_client},
    )
    data = await coordinator._async_update_data()

    assert coordinator.client_query_mode == "per_node"
    assert data["11:22:33:44:55:66"].deco_mac == master.mac
    # Client on the failed slave retains last-known online status / mapping.
    assert data["AA:11:22:33:44:55"].online is True
    assert data["AA:11:22:33:44:55"].deco_mac == slave.mac
    assert api.async_list_clients.call_count == 2


@pytest.mark.asyncio
async def test_client_coordinator_recovers_from_global_fallback(monkeypatch):
    """After the probe interval, a successful per-node cycle leaves global mode."""
    hass = _make_hass()
    api = MagicMock()
    master = TpLinkDeco("AA:BB:CC:DD:EE:01")
    master.mac = "AA:BB:CC:DD:EE:01"

    deco_coord = MagicMock()
    deco_coord.paused = False
    deco_coord.data = TpLinkDecoData(master_deco=master, decos={master.mac: master})

    err_502 = aiohttp.ClientResponseError(
        request_info=MagicMock(),
        history=(),
        status=502,
        message="Bad Gateway",
    )
    api.async_list_clients = AsyncMock(
        side_effect=[
            err_502,  # first cycle: per-node fails
            [{"mac": "11:22:33:44:55:66", "name": "Phone"}],  # global fallback
            [{"mac": "11:22:33:44:55:66", "name": "Phone"}],  # later probe succeeds
        ]
    )

    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )

    coordinator = TplinkDecoClientUpdateCoordinator(
        hass,
        api,
        _make_config_entry(),
        deco_coord,
        consider_home_seconds=180,
    )
    await coordinator._async_update_data()
    assert coordinator.client_query_mode == "global_fallback"

    # Force probe window open (GLOBAL_FALLBACK_PROBE_INTERVAL_SECONDS = 300).
    coordinator._next_per_node_probe = 0.0
    await coordinator._async_update_data()
    assert coordinator.client_query_mode == "per_node"
    assert api.async_list_clients.call_count == 3


@pytest.mark.asyncio
async def test_client_coordinator_preserves_offline_with_consider_home(monkeypatch):
    hass = _make_hass()
    api = MagicMock()
    api.async_list_clients = AsyncMock(return_value=[])

    master = TpLinkDeco("AA:BB:CC:DD:EE:01")
    deco_coord = MagicMock()
    deco_coord.paused = False
    deco_coord.data = TpLinkDecoData(master_deco=master, decos={master.mac: master})

    old_client = TpLinkDecoClient("11:22:33:44:55:66")
    old_client.last_activity = datetime(2026, 7, 11, 11, 0, tzinfo=timezone.utc)

    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )

    coordinator = TplinkDecoClientUpdateCoordinator(
        hass,
        api,
        _make_config_entry(),
        deco_coord,
        consider_home_seconds=180,
        data={"11:22:33:44:55:66": old_client},
    )
    data = await coordinator._async_update_data()

    assert data["11:22:33:44:55:66"].online is False


@pytest.mark.asyncio
async def test_suspicious_client_list_retries_once_and_uses_recovered_results(
    monkeypatch,
):
    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )
    api = MagicMock()
    api.async_list_clients = AsyncMock(
        side_effect=[
            [],
            [
                {"mac": f"22:33:44:55:66:{index:02X}", "name": "Phone"}
                for index in range(5)
            ],
        ]
    )
    old_clients = _old_online_clients(10, "AA:BB:CC:DD:EE:01", fixed_now)
    coordinator, master = _make_client_coordinator(api, old_clients)

    data = await coordinator._async_update_data()

    assert coordinator.health.suspect_client_list_count == 1
    assert api.async_list_clients.await_count == 2
    assert api.async_list_clients.await_args_list[0].args == (master.mac,)
    assert api.async_list_clients.await_args_list[1].args == ()
    assert all(f"22:33:44:55:66:{index:02X}" in data for index in range(5))
    api.clear_auth.assert_not_called()


@pytest.mark.asyncio
async def test_suspicious_client_list_failure_keeps_old_data_and_session(
    monkeypatch,
):
    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )
    api = MagicMock()
    api.async_list_clients = AsyncMock(side_effect=[[], []])
    old_clients = _old_online_clients(10, "AA:BB:CC:DD:EE:01", fixed_now)
    coordinator, _master = _make_client_coordinator(api, old_clients)

    with pytest.raises(
        UpdateFailed,
        match="Suspicious client list: 0 clients vs 10 online before",
    ):
        await coordinator._async_update_data()

    assert coordinator.data is old_clients
    assert all(client.online for client in old_clients.values())
    assert coordinator.health.suspect_client_list_count == 1
    assert coordinator._suspicious_baseline == 10
    assert api.async_list_clients.await_count == 2
    api.clear_auth.assert_not_called()


@pytest.mark.asyncio
async def test_suspicious_client_list_issue_persists_until_baseline_recovery(
    monkeypatch,
):
    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )
    create_issue = MagicMock()
    delete_issue = MagicMock()
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.async_create_issue",
        create_issue,
    )
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.async_delete_issue",
        delete_issue,
    )
    api = MagicMock()
    api.async_list_clients = AsyncMock(
        side_effect=[
            [],
            [
                {"mac": f"22:33:44:55:66:{index:02X}", "name": "Phone"}
                for index in range(7)
            ],
            [
                {"mac": f"22:33:44:55:77:{index:02X}", "name": "Phone"}
                for index in range(10)
            ],
        ]
    )
    old_clients = _old_online_clients(50, "AA:BB:CC:DD:EE:01", fixed_now)
    coordinator, _master = _make_client_coordinator(api, old_clients)
    coordinator._suspicious_client_list_since = fixed_now - timedelta(minutes=30)
    coordinator._suspicious_baseline = 50

    data = await coordinator._async_update_data()

    assert api.async_list_clients.await_count == 1
    assert coordinator.health.suspect_client_list_count == 1
    assert coordinator._suspicious_client_list_issue_open is True
    assert coordinator._suspicious_baseline == 50
    create_issue.assert_called_once()
    assert create_issue.call_args.args[2] == "suspicious_client_list_test_entry"
    assert create_issue.call_args.kwargs["translation_key"] == "suspicious_client_list"
    assert data.keys() == old_clients.keys()
    assert all(data[mac] is old_clients[mac] for mac in old_clients)

    coordinator.data = data
    low_data = await coordinator._async_update_data()

    assert api.async_list_clients.await_count == 2
    assert coordinator._suspicious_client_list_issue_open is True
    assert coordinator._suspicious_baseline == 50
    delete_issue.assert_not_called()

    coordinator.data = low_data
    await coordinator._async_update_data()

    assert api.async_list_clients.await_count == 3
    assert coordinator._suspicious_client_list_issue_open is False
    assert coordinator._suspicious_client_list_since is None
    assert coordinator._suspicious_baseline is None
    delete_issue.assert_called_once()
    assert delete_issue.call_args.args[2] == "suspicious_client_list_test_entry"


@pytest.mark.asyncio
async def test_suspicious_client_list_cap_expires_stale_clients_and_stops_counter(
    monkeypatch,
):
    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )
    create_issue = MagicMock()
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.async_create_issue",
        create_issue,
    )
    api = MagicMock()
    api.async_list_clients = AsyncMock(return_value=[])
    old_clients = _old_online_clients(
        50,
        "AA:BB:CC:DD:EE:01",
        fixed_now - timedelta(hours=3),
    )
    coordinator, _master = _make_client_coordinator(api, old_clients)
    coordinator._suspicious_client_list_since = fixed_now - timedelta(minutes=30)
    coordinator._suspicious_baseline = 50

    data = await coordinator._async_update_data()

    assert all(client.online is False for client in data.values())
    assert coordinator.health.suspect_client_list_count == 1
    assert coordinator._suspicious_client_list_issue_open is True
    create_issue.assert_called_once()

    coordinator.data = data
    next_data = await coordinator._async_update_data()

    assert all(client.online is False for client in next_data.values())
    assert coordinator.health.suspect_client_list_count == 1


@pytest.mark.asyncio
async def test_first_client_list_without_baseline_is_accepted():
    api = MagicMock()
    api.async_list_clients = AsyncMock(
        return_value=[
            {"mac": f"22:33:44:55:66:{index:02X}", "name": "Phone"}
            for index in range(7)
        ]
    )
    coordinator, _master = _make_client_coordinator(api)

    data = await coordinator._async_update_data()

    assert len(data) == 7
    assert api.async_list_clients.await_count == 1
    assert coordinator.health.suspect_client_list_count == 0
    assert coordinator._suspicious_client_list_since is None
    assert coordinator._suspicious_baseline is None


@pytest.mark.asyncio
async def test_client_coordinator_empty_node_retains_online_clients(monkeypatch):
    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )
    api = MagicMock()
    api.async_list_clients = AsyncMock(return_value=[])
    old_clients = _old_online_clients(
        3,
        "AA:BB:CC:DD:EE:01",
        fixed_now - timedelta(hours=1),
    )
    coordinator, _master = _make_client_coordinator(api, old_clients)

    data = await coordinator._async_update_data()

    assert all(data[mac].online for mac in old_clients)
    assert all(data[mac].deco_mac == "AA:BB:CC:DD:EE:01" for mac in old_clients)
    assert api.async_list_clients.await_count == 1
    assert coordinator.health.suspect_client_list_count == 0


@pytest.mark.asyncio
async def test_client_coordinator_empty_nodes_retain_ambiguous_wired_clients(
    monkeypatch,
):
    current_time = [datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)]
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: current_time[0],
    )
    deco_a_mac = "AA:BB:CC:DD:EE:01"
    deco_b_mac = "AA:BB:CC:DD:EE:02"
    reported_clients = [
        {
            "mac": f"11:22:33:44:55:{index:02X}",
            "name": f"Wired client {index}",
            "connection_type": "wired",
        }
        for index in range(3)
    ]
    api = MagicMock()
    api.async_list_clients = AsyncMock(
        side_effect=[reported_clients, reported_clients, [], []]
    )
    coordinator, master = _make_client_coordinator(api)
    slave = TpLinkDeco(deco_b_mac)
    coordinator._deco_update_coordinator.data = TpLinkDecoData(
        master_deco=master,
        decos={deco_a_mac: master, deco_b_mac: slave},
    )

    clients = await coordinator._async_update_data()
    coordinator.data = clients
    assert all(client.online for client in clients.values())
    assert all(client.deco_mac is None for client in clients.values())
    assert all(
        client.ambiguous_deco_macs == {deco_a_mac, deco_b_mac}
        for client in clients.values()
    )

    current_time[0] += timedelta(hours=1)
    retained = await coordinator._async_update_data()

    assert all(client.online for client in retained.values())
    assert len(retained) == 3
    assert api.async_list_clients.await_count == 4


@pytest.mark.asyncio
async def test_client_coordinator_empty_node_under_three_uses_consider_home(
    monkeypatch,
):
    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )
    api = MagicMock()
    api.async_list_clients = AsyncMock(return_value=[])
    old_clients = _old_online_clients(
        2,
        "AA:BB:CC:DD:EE:01",
        fixed_now - timedelta(hours=1),
    )
    coordinator, _master = _make_client_coordinator(api, old_clients)

    data = await coordinator._async_update_data()

    assert all(not data[mac].online for mac in old_clients)
    assert api.async_list_clients.await_count == 1
    assert coordinator.health.suspect_client_list_count == 0


@pytest.mark.asyncio
async def test_client_coordinator_normal_departures_are_not_suspicious(
    monkeypatch,
):
    fixed_now = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "custom_components.tplink_deco.coordinator.dt_util.utcnow",
        lambda: fixed_now,
    )
    api = MagicMock()
    api.async_list_clients = AsyncMock(
        return_value=[
            {"mac": f"11:22:33:44:55:{index:02X}", "name": "Phone"}
            for index in range(10)
        ]
    )
    old_clients = _old_online_clients(
        12,
        "AA:BB:CC:DD:EE:01",
        fixed_now - timedelta(hours=1),
    )
    coordinator, _master = _make_client_coordinator(api, old_clients)

    data = await coordinator._async_update_data()

    assert all(not data[f"11:22:33:44:55:{index:02X}"].online for index in (10, 11))
    assert api.async_list_clients.await_count == 1
    assert coordinator.health.suspect_client_list_count == 0


def test_suspicious_client_list_counter_is_exposed_in_health_and_diagnostics():
    coordinator, _master = _make_client_coordinator(MagicMock())
    coordinator.health.suspect_client_list_count = 3
    descriptions = {
        description.key: description
        for description in COORDINATOR_HEALTH_SENSOR_DESCRIPTIONS
    }

    assert descriptions["client_suspect_client_list_count"].value_fn(coordinator) == 3
    assert _coordinator_diagnostics(coordinator)["suspect_client_list_count"] == 3


@pytest.mark.asyncio
async def test_coordinator_on_close():
    hass = _make_hass()
    api = MagicMock()
    coordinator = TplinkDecoUpdateCoordinator(hass, api, _make_config_entry())

    called = []

    def closer():
        called.append(True)

    coordinator.on_close(closer)
    await coordinator.async_close()
    assert called == [True]
