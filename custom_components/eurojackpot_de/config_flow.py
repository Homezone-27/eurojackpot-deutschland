"""Einrichtung und Optionen."""
from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector as sel

from .const import (CONF_CONFIRM, CONF_DEADLINE, CONF_NOTIFY, CONF_NOTIFY_LOSS, CONF_PAGE_FORM, CONF_REMINDER, CONF_SIDEBAR,
                    CONF_STATE, DOMAIN, NAME)
from .lands import LANDS, land_of

STATE = sel.SelectSelector(sel.SelectSelectorConfig(
    options=[sel.SelectOptionDict(value=k, label=v.name) for k, v in LANDS.items()], mode=sel.SelectSelectorMode.DROPDOWN))


def _fields(hass: HomeAssistant, o: dict) -> dict:
    services = sorted(s for s in hass.services.async_services().get("notify", {}) if s != "send_message")
    return {
        vol.Required(CONF_DEADLINE, default=o.get(CONF_DEADLINE) or land_of(o)[1].deadline): sel.TimeSelector(),
        vol.Optional(CONF_NOTIFY, default=o.get(CONF_NOTIFY, [])): sel.SelectSelector(sel.SelectSelectorConfig(
            options=services, multiple=True, custom_value=True, mode=sel.SelectSelectorMode.DROPDOWN)),
        vol.Required(CONF_NOTIFY_LOSS, default=o.get(CONF_NOTIFY_LOSS, True)): sel.BooleanSelector(),
        vol.Required(CONF_REMINDER, default=o.get(CONF_REMINDER, 0)): sel.NumberSelector(sel.NumberSelectorConfig(
            min=0, max=480, step=15, unit_of_measurement="min", mode=sel.NumberSelectorMode.BOX)),
        vol.Required(CONF_SIDEBAR, default=o.get(CONF_SIDEBAR, True)): sel.BooleanSelector(),
        vol.Required(CONF_PAGE_FORM, default=o.get(CONF_PAGE_FORM, False)): sel.BooleanSelector(),
    }


class EurojackpotConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._state: dict = {}

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            if user_input[CONF_CONFIRM]:
                self._state = {CONF_STATE: user_input[CONF_STATE]}
                return await self.async_step_settings()
            errors[CONF_CONFIRM] = "not_confirmed"
        schema = vol.Schema({vol.Required(CONF_STATE): STATE, vol.Required(CONF_CONFIRM, default=False): sel.BooleanSelector()})
        return self.async_show_form(step_id="user", errors=errors, data_schema=self.add_suggested_values_to_schema(schema, user_input))

    async def async_step_settings(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title=NAME, data={}, options={**self._state, **user_input})
        return self.async_show_form(step_id="settings", data_schema=vol.Schema(_fields(self.hass, self._state)))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return EurojackpotOptionsFlow()


class EurojackpotOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input=None):
        old = dict(self.config_entry.options)
        code, land = land_of(old)
        if user_input is not None:
            new = LANDS[user_input[CONF_STATE]]
            # Neues Bundesland, Uhrzeit nicht angefasst: den Annahmeschluss des neuen Landes übernehmen.
            if user_input[CONF_STATE] != code and user_input[CONF_DEADLINE] == (old.get(CONF_DEADLINE) or land.deadline):
                user_input = {**user_input, CONF_DEADLINE: new.deadline}
            return self.async_create_entry(data=user_input)
        return self.async_show_form(step_id="init", data_schema=vol.Schema(
            {vol.Required(CONF_STATE, default=code): STATE, **_fields(self.hass, old)}))
