"""Polling coordinator for Things Mobile."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TOKEN, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    AccountData,
    ThingsMobileAuthError,
    ThingsMobileClient,
    ThingsMobileError,
)
from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

type ThingsMobileConfigEntry = ConfigEntry[ThingsMobileCoordinator]


class ThingsMobileCoordinator(DataUpdateCoordinator[AccountData]):
    """Fetch credit and SIM data."""

    config_entry: ThingsMobileConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ThingsMobileConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                minutes=entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
            ),
        )
        self._client = ThingsMobileClient(
            async_get_clientsession(hass),
            entry.data[CONF_USERNAME],
            entry.data[CONF_TOKEN],
        )

    async def _async_update_data(self) -> AccountData:
        try:
            return await self._client.async_get_data()
        except ThingsMobileAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ThingsMobileError as err:
            raise UpdateFailed(str(err)) from err
