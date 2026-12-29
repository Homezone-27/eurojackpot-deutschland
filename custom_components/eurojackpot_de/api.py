"""Abruf der öffentlichen Ziehungsdaten."""
from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta, tzinfo

import aiohttp

RESULT_URL = "https://www.eurojackpot.com/wlinfo/WL_InfoService"
JACKPOT_URL = "https://api.opap.gr/draws/v3.0/5149"
HEADERS = {"Accept": "application/json", "User-Agent": "Mozilla/5.0 (HomeAssistant eurojackpot_de)"}


class ApiError(Exception):
    """Quelle nicht erreichbar oder unerwartete Antwort."""


def parse_draw(payload, day: date) -> dict | None:
    """Offizielle Antwort -> Ziehung, None solange keine Zahlen vorliegen."""
    if not isinstance(payload, dict) or payload.get("error"):
        return None
    try:
        if payload["head"]["datum"] != day.isoformat():
            return None
        draws = payload["zahlen"]["hauptlotterie"]["ziehungen"]
        main, euro = (sorted(int(n) for n in d["zahlen"]) for d in draws[:2])
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if len(main) != 5 or len(euro) != 2:
        return None
    prizes, winners = {}, {}
    try:
        for c in payload["auswertung"]["quoten"]["hauptlotterie"]["ziehungen"][0]["gewinnklassen"]:
            prizes[str(c["klasse"])] = float(c.get("quote") or 0)
            winners[str(c["klasse"])] = int(c.get("anzahl") or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        prizes, winners = {}, {}
    return {"date": day.isoformat(), "main": main, "euro": euro, "prizes": prizes, "winners": winners,
            "complete": any(prizes.values())}


def parse_jackpot(active, tz: tzinfo) -> tuple[str, float] | None:
    """Jackpot einer Ziehung als (Ziehungstag, Betrag)."""
    try:
        day = datetime.fromtimestamp(active["drawTime"] / 1000, tz).date().isoformat()
        amount = next(float(p["jackpot"]) for p in active["prizeCategories"] if p.get("id") == 1)
    except (KeyError, TypeError, ValueError, StopIteration):
        return None
    return (day, amount) if amount > 0 else None


class Client:
    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _get(self, url: str, params: dict | None = None):
        try:
            async with asyncio.timeout(25):
                async with self._session.get(url, params=params, headers=HEADERS) as resp:
                    if resp.status == 204:
                        return None
                    resp.raise_for_status()
                    return await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise ApiError(f"{type(err).__name__}: {err}") from err

    async def draw(self, day: date) -> dict | None:
        return parse_draw(await self._get(RESULT_URL, {
            "client": "jsn", "gruppe": "ZahlenUndQuoten", "spielart": "EJ", "adg": "ja", "datum": day.isoformat()}), day)

    async def jackpot(self, tz: tzinfo) -> list[tuple[str, float]]:
        """Jackpots der offenen Ziehungen.

        Nach Annahmeschluss führt die Quelle schon die übernächste Ziehung als aktiv, noch ohne Betrag.
        Die geschlossene Ziehung dazwischen gibt es dann nur einzeln.
        """
        data = await self._get(f"{JACKPOT_URL}/last-result-and-active")
        data = data if isinstance(data, dict) else {}
        active, last = data.get("active") or {}, data.get("last") or {}
        draws = [active]
        first, upto = last.get("drawId"), active.get("drawId")
        if isinstance(first, int) and isinstance(upto, int):
            for number in range(max(first + 1, upto - 2), upto):
                draws.append(await self._get(f"{JACKPOT_URL}/{number}"))
        return [found for draw in draws if (found := parse_jackpot(draw, tz))]
