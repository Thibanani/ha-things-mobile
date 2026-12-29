"""Shared fixtures. All API responses are simulated, with made-up values."""

import pytest
from homeassistant.const import CONF_TOKEN, CONF_USERNAME
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.things_mobile.api import BASE_URL
from custom_components.things_mobile.const import DOMAIN

CREDIT = (
    "<result><done>true</done><amount>12.5</amount><currency>EUR</currency></result>"
)
DENIED = (
    "<result><done>false</done><errorCode>30</errorCode>"
    "<errorMessage>User error</errorMessage></result>"
)
BUSY = (
    "<result><done>false</done><errorCode>60</errorCode>"
    "<errorMessage>Too many requests</errorMessage></result>"
)


def sim_xml(name: str, number: str) -> str:
    """Return one simulated SIM."""
    return (
        f"<sim><name>{name}</name><msisdn>{number}</msisdn><iccid>89{number}</iccid>"
        "<type>Standard</type><status>active</status><plan>default</plan>"
        "<lastConnectionDate>2026-01-02 03:04:05</lastConnectionDate>"
        "<balance>50000000</balance><dailyTraffic>1500000</dailyTraffic>"
        "<monthlyTraffic>20000000</monthlyTraffic></sim>"
    )


def sims_xml(*sims: str) -> str:
    """Return a simulated SIM list."""
    return f"<result><done>true</done><sims>{''.join(sims)}</sims></result>"


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    """Load the integration from this repository."""


@pytest.fixture
def api(aioclient_mock):
    """Return a function that sets the simulated API responses."""

    def respond(credit: str = CREDIT, sims: str | None = None, **kwargs) -> None:
        aioclient_mock.clear_requests()
        aioclient_mock.post(BASE_URL + "credit", text=credit, **kwargs)
        aioclient_mock.post(
            BASE_URL + "simListLite",
            text=sims or sims_xml(sim_xml("Boat", "000000000001")),
        )

    respond()
    return respond


@pytest.fixture
def entry(hass):
    """Return a configured account."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Things Mobile",
        unique_id="user@example.com",
        data={CONF_USERNAME: "user@example.com", CONF_TOKEN: "old-token"},
    )
    entry.add_to_hass(hass)
    return entry
