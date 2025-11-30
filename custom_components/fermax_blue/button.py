"""Button platform for Fermax Blue integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import AccessDoor, FermaxBlueClient, Pairing
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Fermax Blue button entities."""
    data = hass.data[DOMAIN][entry.entry_id]
    client: FermaxBlueClient = data["client"]
    pairings: list[Pairing] = data["pairings"]

    entities: list[ButtonEntity] = []

    for pairing in pairings:
        # Create a button for each visible door
        for door_key, door in pairing.access_door_map.items():
            if door.visible:
                entities.append(
                    FermaxBlueDoorButton(
                        client=client,
                        pairing=pairing,
                        door=door,
                        door_key=door_key,
                    )
                )

        # Create F1 button for the device
        entities.append(
            FermaxBlueF1Button(
                client=client,
                pairing=pairing,
            )
        )

    async_add_entities(entities)


class FermaxBlueDoorButton(ButtonEntity):
    """Button to open a Fermax Blue door."""

    _attr_has_entity_name = True

    def __init__(
        self,
        client: FermaxBlueClient,
        pairing: Pairing,
        door: AccessDoor,
        door_key: str,
    ) -> None:
        """Initialize the button."""
        self._client = client
        self._pairing = pairing
        self._door = door
        self._door_key = door_key

        # Set unique ID based on device and door
        self._attr_unique_id = f"{pairing.device_id}_{door_key}_open"
        self._attr_name = f"Open {door.title}"
        self._attr_icon = "mdi:door-open"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._pairing.device_id)},
            name=self._pairing.tag,
            manufacturer="Fermax",
            model="Blue Intercom",
            sw_version=self._pairing.app_version,
        )

    async def async_press(self) -> None:
        """Handle button press - open the door."""
        _LOGGER.info(
            "Opening door %s on device %s",
            self._door.title,
            self._pairing.device_id,
        )
        try:
            await self._client.open_door(
                self._pairing.device_id,
                self._door.access_id,
            )
        except Exception as err:
            _LOGGER.error("Failed to open door: %s", err)
            raise


class FermaxBlueF1Button(ButtonEntity):
    """Button to call F1 on a Fermax Blue device."""

    _attr_has_entity_name = True

    def __init__(
        self,
        client: FermaxBlueClient,
        pairing: Pairing,
    ) -> None:
        """Initialize the button."""
        self._client = client
        self._pairing = pairing

        # Set unique ID based on device
        self._attr_unique_id = f"{pairing.device_id}_f1"
        self._attr_name = "F1"
        self._attr_icon = "mdi:phone"

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._pairing.device_id)},
            name=self._pairing.tag,
            manufacturer="Fermax",
            model="Blue Intercom",
            sw_version=self._pairing.app_version,
        )

    async def async_press(self) -> None:
        """Handle button press - call F1."""
        _LOGGER.info("Calling F1 on device %s", self._pairing.device_id)
        try:
            await self._client.call_f1(self._pairing.device_id)
        except Exception as err:
            _LOGGER.error("Failed to call F1: %s", err)
            raise
