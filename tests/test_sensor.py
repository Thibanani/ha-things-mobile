"""Tests for setup, sensors and updates."""

from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE

from custom_components.things_mobile.api import BASE_URL, ThingsMobileClient

from .conftest import BUSY, CREDIT, DENIED, sim_xml, sims_xml


async def _setup(hass, entry):
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_sensors(hass, api, entry):
    await _setup(hass, entry)
    credit = hass.states.get("sensor.things_mobile_credit")
    assert credit.state == "12.5"
    assert credit.attributes["unit_of_measurement"] == "EUR"
    for name, value in {
        "remaining_data": "50.0",
        "usage_today": "1.5",
        "usage_this_month": "20.0",
        "status": "active",
        "last_connection": "2026-01-02 03:04:05",
        "plan": "default",
    }.items():
        assert hass.states.get(f"sensor.boat_{name}").state == value


async def test_french_names(hass, api, entry):
    hass.config.language = "fr"
    await _setup(hass, entry)
    assert hass.states.get("sensor.boat_donnees_restantes").state == "50.0"


async def test_sim_added_then_removed(hass, api, entry):
    await _setup(hass, entry)
    api(sims=sims_xml(sim_xml("Car", "000000000002")))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.car_status").state == "active"
    assert hass.states.get("sensor.boat_status").state == STATE_UNAVAILABLE


async def test_rejected_token_asks_for_a_new_one(hass, api, entry):
    api(credit=DENIED)
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert [f["context"]["source"] for f in hass.config_entries.flow.async_progress()] == [
        "reauth"
    ]


async def test_server_error_is_retried(hass, api, entry):
    api(status=500)
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload(hass, api, entry):
    await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_too_many_requests_retries_once(hass, aioclient_mock):
    from homeassistant.helpers.aiohttp_client import async_get_clientsession
    from pytest_homeassistant_custom_component.test_util.aiohttp import (
        AiohttpClientMockResponse,
    )

    answers = [BUSY, CREDIT]

    async def answer(method, url, data):
        return AiohttpClientMockResponse(method, url, text=answers.pop(0))

    aioclient_mock.post(BASE_URL + "credit", side_effect=answer)
    client = ThingsMobileClient(async_get_clientsession(hass), "user", "token")
    with patch("custom_components.things_mobile.api.asyncio.sleep") as sleep:
        assert await client.async_get_credit() == (12.5, "EUR")
    sleep.assert_awaited_once()
