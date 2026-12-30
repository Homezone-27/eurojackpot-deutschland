"""Ziehungen laden, Scheine auswerten, Meldungen senden."""
from __future__ import annotations

import logging
from datetime import date, datetime, time, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from . import game
from .api import ApiError, Client
from .const import (CONF_DEADLINE, CONF_NOTIFY, CONF_NOTIFY_LOSS, CONF_REMINDER, DOMAIN,
                    EVENT_DRAW, EVENT_RESULT, FETCH_PER_REFRESH, HISTORY_DAYS)
from .lands import TESTED, land_of

_LOGGER = logging.getLogger(__name__)
SLOW, FAST = timedelta(hours=3), timedelta(minutes=10)
GIVE_UP_DAYS = 5      # danach wird eine unvollständige Ziehung nicht mehr nachgefragt
NOTIFY_DAYS = 3       # ältere Ergebnisse werden ohne Meldung übernommen


class EurojackpotCoordinator(DataUpdateCoordinator[dict]):
    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: Client, tz) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=SLOW)
        self.client, self.tz = client, tz
        self._store: Store = Store(hass, 1, DOMAIN)
        self.tickets: list[dict] = []
        self.draws: dict[str, dict] = {}
        self.jackpots: dict[str, float] = {}
        self.missing: list[str] = []
        self.notified: dict[str, str] = {}     # "schein|datum" -> "numbers" oder "done"
        self.last_event: str | None = None
        self.account: dict | None = None       # {"amount", "at"}: zuletzt übertragenes Guthaben
        self._cancel_reminder = None

    async def async_load(self) -> None:
        d = await self._store.async_load() or {}
        self.tickets, self.draws = d.get("tickets", []), d.get("draws", {})
        self.jackpots, self.missing = d.get("jackpots", {}), d.get("missing", [])
        self.notified, self.last_event = d.get("notified", {}), d.get("last_event")
        self.account = d.get("account")

    async def _save(self) -> None:
        await self._store.async_save({"tickets": self.tickets, "draws": self.draws, "jackpots": self.jackpots,
                                      "missing": self.missing, "notified": self.notified, "last_event": self.last_event,
                                      "account": self.account})

    def now(self) -> datetime:
        return dt_util.now(self.tz)

    # Scheine --------------------------------------------------------------
    async def async_add_ticket(self, ticket: dict) -> dict:
        ticket = {**ticket, "id": game.ticket_id(ticket)}
        if any(t["id"] == ticket["id"] for t in self.tickets):
            raise game.TicketError("Dieser Schein ist schon eingetragen.")
        self.tickets.append(ticket)
        await self._save()
        await self.async_refresh()
        return ticket

    async def async_delete_ticket(self, tid: str) -> bool:
        before = len(self.tickets)
        self.tickets = [t for t in self.tickets if t["id"] != tid]
        if len(self.tickets) == before:
            return False
        self.notified = {k: v for k, v in self.notified.items() if not k.startswith(f"{tid}|")}
        await self._save()
        self.async_set_updated_data(self._build(self.now()))
        self._schedule_reminder()
        return True

    async def async_set_balance(self, amount: float) -> None:
        self.account = {"amount": round(amount, 2), "at": self.now().isoformat(timespec="seconds")}
        await self._save()
        self.async_set_updated_data(self._build(self.now()))

    # Abruf ----------------------------------------------------------------
    def _wanted(self, now: datetime) -> list[date]:
        """Ziehungen, die fehlen oder noch unvollständig sind, neueste zuerst."""
        end = now.date() if now.time() >= game.DRAW_TIME else now.date() - timedelta(1)
        days = set(game.draw_dates(end - timedelta(8), end)[-2:])
        oldest = now.date() - timedelta(HISTORY_DAYS)
        for t in self.tickets:
            days |= {d for d in game.drawn_dates(t, now) if d >= oldest}
        out = []
        for d in sorted(days, reverse=True):
            key, have = d.isoformat(), self.draws.get(d.isoformat())
            old = (now.date() - d).days > GIVE_UP_DAYS
            if (have and (have["complete"] or old)) or key in self.missing:
                continue
            out.append(d)
        return out

    async def _async_update_data(self) -> dict:
        now, failed = self.now(), None
        for day in self._wanted(now)[:FETCH_PER_REFRESH]:
            try:
                draw = await self.client.draw(day)
            except ApiError as err:
                failed = err
                break
            if draw:
                self.draws[draw["date"]] = draw
            elif (now.date() - day).days > GIVE_UP_DAYS:
                self.missing.append(day.isoformat())
        if failed and not self.draws:
            raise UpdateFailed(f"Ziehungsdaten nicht erreichbar: {failed}")
        if failed:
            _LOGGER.warning("Ziehungsdaten gerade nicht erreichbar, zeige gespeicherten Stand: %s", failed)
        try:
            found = dict(await self.client.jackpot(self.tz))
            self.jackpots = {k: v for k, v in (self.jackpots | found).items() if k >= now.date().isoformat()}
        except ApiError as err:
            _LOGGER.debug("Jackpot nicht erreichbar: %s", err)

        data = self._build(now)
        await self._announce(data, now)
        await self._save()
        self.update_interval = self._interval(now, bool(failed))
        self._schedule_reminder()
        return data

    def _interval(self, now: datetime, failed: bool) -> timedelta:
        open_days = self._wanted(now)
        if len(open_days) > 2 and not failed:
            return timedelta(minutes=1)            # Rückstand älterer Scheine zügig nachladen
        if failed or any(now - datetime.combine(d, game.DRAW_TIME, self.tz) < timedelta(hours=18) for d in open_days):
            return FAST
        return min(SLOW, game.next_draw(now, self.tz) + timedelta(minutes=15) - now)

    # Auswertung -----------------------------------------------------------
    def _deadline(self, day: date) -> datetime:
        t = time.fromisoformat(self.config_entry.options.get(CONF_DEADLINE) or land_of(self.config_entry.options)[1].deadline)
        return datetime.combine(day, t, self.tz)

    def _build(self, now: datetime) -> dict:
        nxt = game.next_draw(now, self.tz)
        tickets = []
        for t in self.tickets:
            drawn = game.drawn_dates(t, now)
            results = [game.evaluate(t, self.draws[d.isoformat()]) for d in drawn if d.isoformat() in self.draws]
            last = game.last_date(t)
            open_draw = any(d.isoformat() not in self.draws and d.isoformat() not in self.missing for d in drawn)
            finished = last is not None and bool(drawn) and drawn[-1] == last and not open_draw
            tickets.append({**t, "last": last.isoformat() if last else None, "finished": finished, "waiting": open_draw,
                            "remaining": t["draws"] - len(drawn) if t["draws"] else None,
                            "winnings": round(sum(r["amount"] for r in results), 2),
                            "stake": game.stake(t, len(drawn)), "result": results[-1] if results else None,
                            "results": results})
        spent, won = (round(sum(t[k] for t in tickets), 2) for k in ("stake", "winnings"))
        code, land = land_of(self.config_entry.options)
        return {"state": {"state_code": code, "state_name": land.name, "lottery": land.lottery, "lotto_url": land.url,
                          "import_tested": code in TESTED},
                "last": self.draws[max(self.draws)] if self.draws else None, "next": nxt,
                "deadline": self._deadline(nxt.date()), "jackpot": self.jackpots.get(nxt.date().isoformat()),
                "tickets": tickets, "stake": spent, "winnings": won, "account": self.account, "balance": round(won - spent, 2)}

    # Meldungen ------------------------------------------------------------
    async def _notify(self, title: str, message: str) -> None:
        for name in self.config_entry.options.get(CONF_NOTIFY, []):
            name = name.removeprefix("notify.")
            payload = {"title": title, "message": message}
            if name.startswith("mobile_app_"):
                payload["data"] = {"url": "/eurojackpot", "clickAction": "/eurojackpot"}
            try:
                await self.hass.services.async_call("notify", name, payload, blocking=True)
            except Exception as err:  # noqa: BLE001 - ein falsches Ziel darf den Abruf nicht stoppen
                _LOGGER.warning("Meldung über notify.%s fehlgeschlagen: %s", name, err)

    async def _announce(self, data: dict, now: datetime) -> None:
        last = data["last"]
        if last and last["date"] != self.last_event:
            if self.last_event and last["date"] > self.last_event:
                self.hass.bus.async_fire(EVENT_DRAW, {"date": last["date"], "numbers": last["main"],
                                                      "euro_numbers": last["euro"], "text": numbers_text(last)})
            self.last_event = last["date"]
        for t in data["tickets"]:
            for r in t["results"]:
                key, state = f"{t['id']}|{r['date']}", "numbers" if r["pending"] else "done"
                before = self.notified.get(key)
                if before in (state, "done"):
                    continue
                self.notified[key] = state
                if (now.date() - date.fromisoformat(r["date"])).days > NOTIFY_DAYS:
                    continue
                ended = t["finished"] and r["date"] == t["last"]
                message = result_text(r, ended)
                self.hass.bus.async_fire(EVENT_RESULT, {
                    "ticket": t["name"], "date": r["date"], "winning_rows": r["wins"], "amount": r["amount"],
                    "prizes_pending": r["pending"], "expired": ended, "message": message})
                if r["wins"] or self.config_entry.options.get(CONF_NOTIFY_LOSS, True):
                    await self._notify(f"Eurojackpot: {t['name']}", message)

    @callback
    def _schedule_reminder(self) -> None:
        self.async_cancel_reminder()
        minutes = int(self.config_entry.options.get(CONF_REMINDER, 0))
        if not minutes:
            return
        now = self.now()
        day = game.next_draw(now, self.tz).date()
        at = self._deadline(day) - timedelta(minutes=minutes)
        if at <= now:
            return

        async def remind(_now) -> None:
            self._cancel_reminder = None
            if any(game.covers(t, day) for t in self.tickets):
                return
            # Bewusst ohne Jackpot: eine Erinnerung, keine Aufforderung zum Spielen.
            await self._notify("Eurojackpot", f"Heute ist Ziehung, Annahmeschluss {self._deadline(day):%H:%M} Uhr. "
                               "In Home Assistant ist dafür kein Schein eingetragen. "
                               "Ab 18 Jahren. Glücksspiel kann süchtig machen, Hilfe: check-dein-spiel.de")

        self._cancel_reminder = async_track_point_in_time(self.hass, remind, at)

    @callback
    def async_cancel_reminder(self) -> None:
        if self._cancel_reminder:
            self._cancel_reminder()
            self._cancel_reminder = None


def numbers_text(draw: dict) -> str:
    return " ".join(map(str, draw["main"])) + " + " + " ".join(map(str, draw["euro"]))


def result_text(r: dict, ended: bool = False) -> str:
    head = f"Gezogen: {numbers_text(r)}. "
    if not r["wins"]:
        body = "Leider kein Gewinn."
    else:
        wins = [f"Reihe {i}: {x['text']}{' (' + game.euro(x['amount']) + ')' if x['amount'] else ''}"
                for i, x in enumerate(r["rows"], 1) if x["class"]]
        body = "; ".join(wins) + ". " + ("Die Quoten folgen." if r["pending"] else f"Gewinn zusammen {game.euro(r['amount'])}.")
    return head + body + (" Der Schein ist abgelaufen." if ended else "") + " Ohne Gewähr."
