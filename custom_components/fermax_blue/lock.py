"""Lock platform for Fermax Blue integration."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.components.lock import LockEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import AccessDoor, FermaxBlueClient, Pairing
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

# Time in seconds to wait before reporting the lock as locked again
LOCK_RESET_DELAY = 5


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Fermax Blue lock entities."""
    data = hass.data[DOMAIN][entry.entry_id]
    client: FermaxBlueClient = data["client"]
    pairings: list[Pairing] = data["pairings"]

    entities: list[LockEntity] = []

    for pairing in pairings:
        # Create a lock for each visible door
        for door_key, door in pairing.access_door_map.items():
            if door.visible:
                entities.append(
                    FermaxBlueLock(
                        client=client,
                        pairing=pairing,
                        door=door,
                        door_key=door_key,
                    )
                )

    async_add_entities(entities)


class FermaxBlueLock(LockEntity):
    """Lock entity for a Fermax Blue door."""

    _attr_has_entity_name = True

    def __init__(
        self,
        client: FermaxBlueClient,
        pairing: Pairing,
        door: AccessDoor,
        door_key: str,
    ) -> None:
        """Initialize the lock."""
        self._client = client
        self._pairing = pairing
        self._door = door
        self._door_key = door_key

        # Lock is always "locked" since we can only open it
        self._is_locked = True
        self._is_unlocking = False

        # Set unique ID based on device and door
        self._attr_unique_id = f"{pairing.device_id}_{door_key}_lock"
        self._attr_name = door.title
        self._attr_icon = "mdi:door"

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

    @property
    def is_locked(self) -> bool:
        """Return true if the lock is locked."""
        return self._is_locked

    @property
    def is_locking(self) -> bool:
        """Return true if the lock is locking."""
        return False

    @property
    def is_unlocking(self) -> bool:
        """Return true if the lock is unlocking."""
        return self._is_unlocking

    async def async_lock(self, **kwargs: Any) -> None:
        """Lock the door (no-op as we can't actually lock)."""
        _LOGGER.debug("Lock operation called on %s (no-op)", self._door.title)
        self._is_locked = True
        self.async_write_ha_state()

    async def async_unlock(self, **kwargs: Any) -> None:
        """Unlock (open) the door."""
        _LOGGER.info(
            "Unlocking door %s on device %s",
            self._door.title,
            self._pairing.device_id,
        )

        self._is_unlocking = True
        self.async_write_ha_state()

        try:
            await self._client.open_door(
                self._pairing.device_id,
                self._door.access_id,
            )

            # Door is now unlocked (open)
            self._is_locked = False
            self._is_unlocking = False
            self.async_write_ha_state()

            # Schedule re-locking after delay
            async def reset_lock():
                await asyncio.sleep(LOCK_RESET_DELAY)
                self._is_locked = True
                self.async_write_ha_state()

            self.hass.async_create_task(reset_lock())

        except Exception as err:
            _LOGGER.error("Failed to unlock door: %s", err)
            self._is_unlocking = False
            self._is_locked = True
            self.async_write_ha_state()
            raise

    async def async_open(self, **kwargs: Any) -> None:
        """Open the door (same as unlock)."""
        await self.async_unlock(**kwargs)
