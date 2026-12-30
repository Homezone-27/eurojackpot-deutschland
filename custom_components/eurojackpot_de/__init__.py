"""Eurojackpot Deutschland: Ziehungen, eigene Scheine und Gewinnvergleich."""
from __future__ import annotations

from datetime import date

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from . import game, panel
from .api import Client
from .const import CONF_PAGE_FORM, CONF_SIDEBAR, DOMAIN
from .coordinator import EurojackpotCoordinator
from .lands import land_of

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
DAYS = {"tue": [game.TUE], "fri": [game.FRI], "both": [game.TUE, game.FRI]}

ADD_SCHEMA = vol.Schema({
    vol.Optional("name", default=""): cv.string,
    vol.Required("numbers"): cv.string,
    vol.Required("first_draw"): cv.date,
    vol.Optional("draws", default=1): vol.All(vol.Coerce(int), vol.Range(min=0, max=520)),
    vol.Optional("days", default="both"): vol.In(DAYS),
    vol.Optional("fee", default=0): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
})
IMPORT_SCHEMA = vol.Schema({
    vol.Required("text"): vol.All(cv.string, vol.Length(max=50000)),
    vol.Optional("name", default=""): cv.string,
    vol.Optional("preview", default=False): cv.boolean,
})


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    def coordinator() -> EurojackpotCoordinator:
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            raise ServiceValidationError("Eurojackpot ist noch nicht eingerichtet.")
        return entries[0].runtime_data

    async def save(ticket: dict, name: str) -> dict:
        ticket["name"] = name.strip()[:60] or f"Schein vom {date.fromisoformat(ticket['first']):%d.%m.%Y}"
        try:
            return await coordinator().async_add_ticket(ticket)
        except game.TicketError as err:
            raise ServiceValidationError(str(err)) from err

    async def add(call: ServiceCall) -> dict:
        d = call.data
        try:
            rows = game.parse_rows(d["numbers"])
        except game.TicketError as err:
            raise ServiceValidationError(str(err)) from err
        if d["first_draw"].weekday() not in DAYS[d["days"]]:
            raise ServiceValidationError("Die erste Ziehung passt nicht zu den gewählten Spieltagen (Dienstag/Freitag).")
        return await save({"rows": rows, "days": DAYS[d["days"]], "first": d["first_draw"].isoformat(),
                           "draws": d["draws"] or None, "fee": d["fee"]}, d["name"])

    async def import_text(call: ServiceCall) -> dict:
        code, _land = land_of(coordinator().config_entry.options)
        try:
            ticket = game.read_ticket(call.data["text"], code)
        except game.TicketError as err:
            raise ServiceValidationError(str(err)) from err
        if ticket.pop("draft", False):
            if call.data["preview"]:
                return {**ticket, "draft": True}
            raise ServiceValidationError("Dieser Text lässt sich nicht sicher lesen. Bitte in der Vorschau prüfen oder von Hand eintragen.")
        if call.data["preview"]:
            exists = any(t["id"] == game.ticket_id(ticket) for t in coordinator().tickets)
            return {**ticket, "last": game.last_date(ticket).isoformat(), "exists": exists}
        return await save(ticket, call.data["name"])

    async def delete(call: ServiceCall) -> None:
        if not await coordinator().async_delete_ticket(call.data["ticket_id"]):
            raise ServiceValidationError("Diesen Schein gibt es nicht.")

    async def set_balance(call: ServiceCall) -> None:
        await coordinator().async_set_balance(call.data["amount"])

    hass.services.async_register(DOMAIN, "set_balance", set_balance, vol.Schema({
        vol.Required("amount"): vol.All(vol.Coerce(float), vol.Range(min=0, max=200_000_000))}))
    hass.services.async_register(DOMAIN, "add_ticket", add, ADD_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "import_ticket", import_text, IMPORT_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "delete_ticket", delete, vol.Schema({vol.Required("ticket_id"): cv.string}))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    tz = await dt_util.async_get_time_zone("Europe/Berlin")
    coordinator = EurojackpotCoordinator(hass, entry, Client(async_get_clientsession(hass)), tz)
    await coordinator.async_load()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(coordinator.async_cancel_reminder)
    entry.async_on_unload(entry.add_update_listener(_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await panel.async_register(hass, entry.options.get(CONF_SIDEBAR, True), entry.options.get(CONF_PAGE_FORM, False))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        panel.async_unregister(hass)
    return ok
