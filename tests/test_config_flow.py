"""Tests for the configuration screens."""

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_TOKEN, CONF_USERNAME
from homeassistant.data_entry_flow import FlowResultType

from custom_components.things_mobile.const import CONF_INTERVAL, DOMAIN

from .conftest import DENIED

USER = {CONF_USERNAME: " user@example.com ", CONF_TOKEN: " token "}


async def _submit(hass):
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    return await hass.config_entries.flow.async_configure(flow["flow_id"], USER)


async def test_user(hass, api):
    result = await _submit(hass)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_USERNAME: "user@example.com",
        CONF_TOKEN: "token",
    }


@pytest.mark.parametrize(
    ("response", "error"),
    [
        ({"credit": DENIED}, "invalid_auth"),
        ({"credit": "not xml"}, "cannot_connect"),
        ({"status": 500}, "cannot_connect"),
    ],
)
async def test_errors_then_success(hass, api, response, error):
    api(**response)
    result = await _submit(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    api()
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_already_configured(hass, api, entry):
    result = await _submit(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize("source", ["reauth", "reconfigure"])
async def test_change_token(hass, api, entry, source):
    if source == "reauth":
        flow = await entry.start_reauth_flow(hass)
    else:
        flow = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {CONF_TOKEN: "new-token"}
    )
    await hass.async_block_till_done()
    assert result["reason"] == f"{source}_successful"
    assert entry.data[CONF_TOKEN] == "new-token"


async def test_interval_applies_immediately(hass, api, entry):
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.update_interval.total_seconds() == 3600

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {CONF_INTERVAL: 30}
    )
    await hass.async_block_till_done()
    assert entry.runtime_data.update_interval.total_seconds() == 1800
