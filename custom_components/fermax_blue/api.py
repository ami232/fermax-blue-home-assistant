"""Fermax Blue API client for Home Assistant.

Based on https://github.com/marcosav/fermax-blue-intercom
"""

from __future__ import annotations

import datetime
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import aiohttp

from .const import AUTH_HEADERS, AUTH_URL, BASE_URL, COMMON_HEADERS

_LOGGER = logging.getLogger(__name__)


class AuthError(Exception):
    """Authentication error."""


class APIError(Exception):
    """API error."""


@dataclass
class TokenData:
    """Token data from OAuth."""

    access_token: str
    refresh_token: str
    expires_at: datetime.datetime


@dataclass
class AccessId:
    """Access ID for a door."""

    block: int
    subblock: int
    number: int

    def to_dict(self) -> Dict[str, int]:
        """Convert to dictionary."""
        return {
            "block": self.block,
            "subblock": self.subblock,
            "number": self.number,
        }


@dataclass
class AccessDoor:
    """Door access information."""

    title: str
    access_id: AccessId
    visible: bool


@dataclass
class Pairing:
    """Device pairing information."""

    id: str
    device_id: str
    tag: str
    status: str
    updated_at: datetime.datetime
    created_at: datetime.datetime
    app_build: str
    app_version: str
    phone_model: str
    phone_os: str
    home: Optional[str]
    address: Optional[str]
    access_door_map: Dict[str, AccessDoor] = field(default_factory=dict)
    master: bool = False


@dataclass
class DeviceInfo:
    """Device information."""

    device_id: str
    connection_state: str
    status: str
    installation_id: str
    family: str
    type: str
    subtype: str
    num_block: int
    num_subblock: int
    unit_number: int
    connectable: bool
    iccid: str
    divert_service: str
    photocaller: bool
    wireless_signal: int
    blue_stream: bool
    phone: bool
    monitor: bool
    monitor_or_guard_unit: bool
    terminal: bool
    panel_or_edibox: bool
    panel: bool
    streaming_mode: str


@dataclass
class User:
    """User information."""

    email: str
    locale: str
    accept_sharing: bool
    accept_privacy: bool
    enabled: bool
    created_at: datetime.datetime
    country: str
    city: str
    area: str
    zone: str
    subzone: str
    pin: Optional[str]
    pin_date: Optional[str]
    unique_session: bool
    provider: Optional[str]
    name: Optional[str]


class FermaxBlueClient:
    """Fermax Blue API client."""

    def __init__(self, username: str, password: str) -> None:
        """Initialize the client."""
        self._username = username
        self._password = password
        self._token_data: Optional[TokenData] = None
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def close(self) -> None:
        """Close the session."""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None

    def needs_auth(self) -> bool:
        """Check if authentication is needed."""
        return self._token_data is None

    def needs_refresh(self) -> bool:
        """Check if token refresh is needed."""
        if not self._token_data:
            return True
        return (
            datetime.datetime.now(tz=datetime.timezone.utc)
            >= self._token_data.expires_at
        )

    def _parse_token(self, data: Dict[str, Any]) -> TokenData:
        """Parse OAuth token response."""
        now = datetime.datetime.now(tz=datetime.timezone.utc)
        return TokenData(
            access_token=data["access_token"],
            refresh_token=data["refresh_token"],
            expires_at=now + datetime.timedelta(seconds=data["expires_in"]),
        )

    async def _handle_error_response(self, response: aiohttp.ClientResponse) -> None:
        """Handle error response."""
        if response.status >= 400 and response.status < 500:
            try:
                parsed_response = await response.json()
                raise AuthError(
                    f'{parsed_response.get("error", "Unknown error")} - '
                    f'{parsed_response.get("error_description", "")}'
                )
            except (json.JSONDecodeError, KeyError):
                content = await response.text()
                raise AuthError(f"Client error - {response.status} - {content}")
        else:
            content = await response.text()
            raise APIError(f"Server error - {response.status} - {content}")

    async def authenticate(self) -> None:
        """Authenticate with Fermax Blue API."""
        _LOGGER.debug("Authenticating with Fermax Blue API")
        session = await self._get_session()

        async with session.post(
            AUTH_URL,
            headers=AUTH_HEADERS,
            data={
                "grant_type": "password",
                "username": self._username,
                "password": self._password,
            },
        ) as response:
            if response.status == 200:
                data = await response.json()
                self._token_data = self._parse_token(data)
                _LOGGER.debug("Authentication successful")
            else:
                await self._handle_error_response(response)

    async def refresh_token(self) -> None:
        """Refresh the authentication token."""
        if not self._token_data:
            raise AuthError("No token to refresh")

        _LOGGER.debug("Refreshing token")
        session = await self._get_session()

        async with session.post(
            AUTH_URL,
            headers=AUTH_HEADERS,
            data={
                "grant_type": "refresh_token",
                "refresh_token": self._token_data.refresh_token,
            },
        ) as response:
            if response.status == 200:
                data = await response.json()
                self._token_data = self._parse_token(data)
                _LOGGER.debug("Token refresh successful")
            else:
                await self._handle_error_response(response)

    async def _ensure_authenticated(self) -> None:
        """Ensure we have a valid token."""
        if self.needs_auth():
            await self.authenticate()
        elif self.needs_refresh():
            try:
                await self.refresh_token()
            except AuthError:
                _LOGGER.warning("Token refresh failed, re-authenticating")
                await self.authenticate()

    def _get_json_headers(self) -> Dict[str, str]:
        """Get headers with authorization token."""
        if not self._token_data:
            raise AuthError("Not authenticated")

        return {
            "Authorization": f"Bearer {self._token_data.access_token}",
            "Content-Type": "application/json",
            **COMMON_HEADERS,
        }

    @staticmethod
    def _parse_pairings(data: List[Dict[str, Any]]) -> List[Pairing]:
        """Parse pairings response."""
        pairings: List[Pairing] = []

        for p in data:
            access_door_map: Dict[str, AccessDoor] = {}

            for k, v in p.get("accessDoorMap", {}).items():
                access_id_json = v["accessId"]
                access_id = AccessId(
                    block=access_id_json["block"],
                    subblock=access_id_json["subblock"],
                    number=access_id_json["number"],
                )
                access_door_map[k] = AccessDoor(
                    title=v["title"],
                    access_id=access_id,
                    visible=v["visible"],
                )

            pairing = Pairing(
                id=p["id"],
                device_id=p["deviceId"],
                tag=p["tag"],
                status=p["status"],
                updated_at=datetime.datetime.fromtimestamp(
                    p["updatedAt"] / 1000, tz=datetime.timezone.utc
                ),
                created_at=datetime.datetime.fromtimestamp(
                    p["createdAt"] / 1000, tz=datetime.timezone.utc
                ),
                app_build=p["appBuild"],
                app_version=p["appVersion"],
                phone_model=p["phoneModel"],
                phone_os=p["phoneOS"],
                home=p.get("home"),
                address=p.get("address"),
                access_door_map=access_door_map,
                master=p.get("master", False),
            )
            pairings.append(pairing)

        return pairings

    async def get_pairings(self) -> List[Pairing]:
        """Get all pairings (devices)."""
        await self._ensure_authenticated()
        session = await self._get_session()

        async with session.get(
            f"{BASE_URL}/pairing/api/v3/pairings/me",
            headers=self._get_json_headers(),
        ) as response:
            if response.status == 200:
                data = await response.json()
                return self._parse_pairings(data)
            else:
                await self._handle_error_response(response)
                return []

    async def open_door(self, device_id: str, access_id: AccessId) -> str:
        """Open a door."""
        await self._ensure_authenticated()
        session = await self._get_session()

        _LOGGER.info(
            "Opening door: device_id=%s, access_id=%s",
            device_id,
            access_id.to_dict(),
        )

        async with session.post(
            f"{BASE_URL}/deviceaction/api/v1/device/{device_id}/directed-opendoor",
            headers=self._get_json_headers(),
            json=access_id.to_dict(),
        ) as response:
            if response.status == 200:
                result = await response.text()
                _LOGGER.info("Door opened successfully: %s", result)
                return result
            else:
                await self._handle_error_response(response)
                return ""

    async def call_f1(self, device_id: str) -> str:
        """Call F1 function."""
        await self._ensure_authenticated()
        session = await self._get_session()

        _LOGGER.info("Calling F1 for device: %s", device_id)

        async with session.post(
            f"{BASE_URL}/deviceaction/api/v1/device/{device_id}/f1",
            headers=self._get_json_headers(),
            json={"deviceID": device_id},
        ) as response:
            if response.status == 200:
                result = await response.text()
                _LOGGER.info("F1 called successfully: %s", result)
                return result
            else:
                await self._handle_error_response(response)
                return ""

    async def get_user_info(self) -> Optional[User]:
        """Get user information."""
        await self._ensure_authenticated()
        session = await self._get_session()

        async with session.get(
            f"{BASE_URL}/user/api/v1/users/me",
            headers=self._get_json_headers(),
        ) as response:
            if response.status == 200:
                data = await response.json()
                return User(
                    email=data["email"],
                    locale=data["locale"],
                    accept_sharing=data["acceptSharing"],
                    accept_privacy=data["acceptPrivacy"],
                    enabled=data["enabled"],
                    created_at=datetime.datetime.fromisoformat(data["createdAt"]),
                    country=data["country"],
                    city=data["city"],
                    area=data["area"],
                    zone=data["zone"],
                    subzone=data["subzone"],
                    pin=data.get("pin"),
                    pin_date=data.get("pinDate"),
                    unique_session=data["uniqueSession"],
                    provider=data.get("provider"),
                    name=data.get("name"),
                )
            else:
                await self._handle_error_response(response)
                return None

    async def get_device_info(self, device_id: str) -> Optional[DeviceInfo]:
        """Get device information."""
        await self._ensure_authenticated()
        session = await self._get_session()

        async with session.get(
            f"{BASE_URL}/deviceaction/api/v1/device/{device_id}",
            headers=self._get_json_headers(),
        ) as response:
            if response.status == 200:
                data = await response.json()
                return DeviceInfo(
                    device_id=data["deviceId"],
                    connection_state=data["connectionState"],
                    status=data["status"],
                    installation_id=data["installationId"],
                    family=data["family"],
                    type=data["type"],
                    subtype=data["subtype"],
                    num_block=data["numBlock"],
                    num_subblock=data["numSubblock"],
                    unit_number=data["unitNumber"],
                    connectable=data["connectable"],
                    iccid=data["iccid"],
                    divert_service=data["divertService"],
                    photocaller=data["photocaller"],
                    wireless_signal=data["wirelessSignal"],
                    blue_stream=data["blueStream"],
                    phone=data["phone"],
                    monitor=data["monitor"],
                    monitor_or_guard_unit=data["monitorOrGuardUnit"],
                    terminal=data["terminal"],
                    panel_or_edibox=data["panelOrEdibox"],
                    panel=data["panel"],
                    streaming_mode=data["streamingMode"],
                )
            else:
                await self._handle_error_response(response)
                return None

    async def test_connection(self) -> bool:
        """Test the connection to the API."""
        try:
            await self.authenticate()
            pairings = await self.get_pairings()
            return len(pairings) > 0
        except (AuthError, APIError) as err:
            _LOGGER.error("Connection test failed: %s", err)
            return False
