"""Einrichtung und Optionen."""
from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector as sel

from .const import (CONF_DEADLINE, CONF_NOTIFY, CONF_NOTIFY_LOSS, CONF_PAGE_FORM, CONF_REMINDER, CONF_SIDEBAR,
                    DEFAULT_DEADLINE, DOMAIN, NAME)


def _schema(hass: HomeAssistant, o: dict) -> vol.Schema:
    services = sorted(s for s in hass.services.async_services().get("notify", {}) if s != "send_message")
    return vol.Schema({
        vol.Required(CONF_DEADLINE, default=o.get(CONF_DEADLINE, DEFAULT_DEADLINE)): sel.TimeSelector(),
        vol.Optional(CONF_NOTIFY, default=o.get(CONF_NOTIFY, [])): sel.SelectSelector(sel.SelectSelectorConfig(
            options=services, multiple=True, custom_value=True, mode=sel.SelectSelectorMode.DROPDOWN)),
        vol.Required(CONF_NOTIFY_LOSS, default=o.get(CONF_NOTIFY_LOSS, True)): sel.BooleanSelector(),
        vol.Required(CONF_REMINDER, default=o.get(CONF_REMINDER, 0)): sel.NumberSelector(sel.NumberSelectorConfig(
            min=0, max=480, step=15, unit_of_measurement="min", mode=sel.NumberSelectorMode.BOX)),
        vol.Required(CONF_SIDEBAR, default=o.get(CONF_SIDEBAR, True)): sel.BooleanSelector(),
        vol.Required(CONF_PAGE_FORM, default=o.get(CONF_PAGE_FORM, False)): sel.BooleanSelector(),
    })


class EurojackpotConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title=NAME, data={}, options=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema(self.hass, {}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return EurojackpotOptionsFlow()


class EurojackpotOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(step_id="init", data_schema=_schema(self.hass, dict(self.config_entry.options)))
