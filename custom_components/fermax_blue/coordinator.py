"""Data update coordinator for Fermax Blue integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any, Dict, List

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import FermaxBlueClient, Pairing, AuthError, APIError

_LOGGER = logging.getLogger(__name__)

UPDATE_INTERVAL = timedelta(minutes=30)


class FermaxBlueDataUpdateCoordinator(DataUpdateCoordinator[Dict[str, Any]]):
    """Class to manage fetching Fermax Blue data."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: FermaxBlueClient,
        pairings: List[Pairing],
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name="Fermax Blue",
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client
        self.pairings = pairings

    async def _async_update_data(self) -> Dict[str, Any]:
        """Fetch data from API."""
        try:
            # Refresh pairings to get updated door information
            self.pairings = await self.client.get_pairings()

            # Build data structure
            data: Dict[str, Any] = {
                "pairings": self.pairings,
                "devices": {},
            }

            # Get device info for each pairing
            for pairing in self.pairings:
                try:
                    device_info = await self.client.get_device_info(pairing.device_id)
                    if device_info:
                        data["devices"][pairing.device_id] = device_info
                except (AuthError, APIError) as err:
                    _LOGGER.warning(
                        "Failed to get device info for %s: %s",
                        pairing.device_id,
                        err,
                    )

            return data

        except (AuthError, APIError) as err:
            raise UpdateFailed(f"Error communicating with API: {err}") from err
