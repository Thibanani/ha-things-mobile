"""Read-only client for the Things Mobile API (v1.54).

Only the "credit" and "simListLite" endpoints are used: nothing here can
recharge, block or deactivate a SIM.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from xml.etree import ElementTree as ET

import aiohttp

BASE_URL = "https://api.thingsmobile.com/services/business-api/"
CODE_USER_ERROR = "30"
CODE_TOO_MANY_REQUESTS = "60"
RETRY_DELAY = 6  # the "credit" API accepts one call every 5 seconds


class ThingsMobileError(Exception):
    """Communication or API error."""


class ThingsMobileAuthError(ThingsMobileError):
    """Username or token rejected."""


@dataclass(frozen=True)
class Sim:
    """State of one SIM."""

    key: str
    name: str
    msisdn: str
    iccid: str
    type: str | None
    status: str | None
    plan: str | None
    last_connection: str | None
    balance: float | None
    daily: float | None
    monthly: float | None


@dataclass(frozen=True)
class AccountData:
    """State of the whole account."""

    credit: float
    currency: str
    sims: dict[str, Sim]


def _text(node: ET.Element, tag: str) -> str | None:
    return (node.findtext(tag) or "").strip() or None


def _megabytes(node: ET.Element, tag: str) -> float | None:
    value = _text(node, tag)
    try:
        return None if value is None else float(value) / 1_000_000
    except ValueError:
        return None


class ThingsMobileClient:
    """Minimal API client."""

    def __init__(
        self, session: aiohttp.ClientSession, username: str, token: str
    ) -> None:
        self._session = session
        self._auth = {"username": username, "token": token}

    async def _call(self, endpoint: str, **params: str) -> ET.Element:
        for attempt in range(2):
            try:
                async with self._session.post(
                    BASE_URL + endpoint,
                    data={**self._auth, **params},
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as response:
                    response.raise_for_status()
                    root = ET.fromstring(await response.read())
            except (aiohttp.ClientError, TimeoutError) as err:
                raise ThingsMobileError(
                    f"{endpoint}: {type(err).__name__}"
                ) from err
            except ET.ParseError as err:
                raise ThingsMobileError(f"{endpoint}: invalid XML") from err

            if _text(root, "done") == "true":
                return root
            code = _text(root, "errorCode")
            if code == CODE_TOO_MANY_REQUESTS and attempt == 0:
                await asyncio.sleep(RETRY_DELAY)
                continue
            message = f"{endpoint}: {_text(root, 'errorMessage')} (code {code})"
            if code == CODE_USER_ERROR:
                raise ThingsMobileAuthError(message)
            raise ThingsMobileError(message)
        raise ThingsMobileError(f"{endpoint}: too many requests")

    async def async_get_credit(self) -> tuple[float, str]:
        """Return the account credit and its currency."""
        root = await self._call("credit", pageSize="1")
        try:
            return float(_text(root, "amount") or ""), _text(root, "currency") or "EUR"
        except ValueError as err:
            raise ThingsMobileError("credit: no amount in response") from err

    async def async_get_sims(self) -> dict[str, Sim]:
        """Return every SIM of the account."""
        root = await self._call("simListLite")
        sims: dict[str, Sim] = {}
        for node in root.iterfind("sims/sim"):
            msisdn = _text(node, "msisdn") or ""
            iccid = _text(node, "iccid") or ""
            key = iccid or msisdn
            if not key:
                continue
            sims[key] = Sim(
                key=key,
                name=_text(node, "name") or f"SIM {(msisdn or iccid)[-4:]}",
                msisdn=msisdn,
                iccid=iccid,
                type=_text(node, "type"),
                status=_text(node, "status"),
                plan=_text(node, "plan"),
                last_connection=_text(node, "lastConnectionDate"),
                balance=_megabytes(node, "balance"),
                daily=_megabytes(node, "dailyTraffic"),
                monthly=_megabytes(node, "monthlyTraffic"),
            )
        return sims

    async def async_get_data(self) -> AccountData:
        """Return credit and SIMs."""
        credit, currency = await self.async_get_credit()
        return AccountData(credit, currency, await self.async_get_sims())
