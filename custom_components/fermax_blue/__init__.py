"""Fermax Blue integration for Home Assistant.

This integration allows you to control Fermax Blue intercoms from Home Assistant.
It creates button entities for each door that can be opened.

Based on https://github.com/marcosav/fermax-blue-intercom
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .api import FermaxBlueClient, AuthError, APIError
from .const import DOMAIN, CONF_USERNAME, CONF_PASSWORD
from .coordinator import FermaxBlueDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.BUTTON, Platform.LOCK]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the Fermax Blue integration."""
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Fermax Blue from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    username = entry.data[CONF_USERNAME]
    password = entry.data[CONF_PASSWORD]

    client = FermaxBlueClient(username, password)

    try:
        await client.authenticate()
        pairings = await client.get_pairings()
        if not pairings:
            raise ConfigEntryNotReady("No devices found")
    except (AuthError, APIError) as err:
        await client.close()
        raise ConfigEntryNotReady(f"Failed to connect: {err}") from err

    coordinator = FermaxBlueDataUpdateCoordinator(hass, client, pairings)

    # Store coordinator
    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "client": client,
        "pairings": pairings,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        data = hass.data[DOMAIN].pop(entry.entry_id)
        client: FermaxBlueClient = data["client"]
        await client.close()

    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry."""
    await async_unload_entry(hass, entry)
    await async_setup_entry(hass, entry)
