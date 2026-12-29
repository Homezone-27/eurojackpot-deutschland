"""Seite in der Seitenleiste und Dashboard-Karte."""
from __future__ import annotations

from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN, NAME

FILE = "eurojackpot.js"
URL = f"/{DOMAIN}/{FILE}"
PATH = "eurojackpot"
_SERVED, _JS = f"{DOMAIN}_served", f"{DOMAIN}_js"


async def async_register(hass: HomeAssistant, sidebar: bool = True, show_form: bool = False) -> None:
    if getattr(hass, "http", None) is None or "frontend" not in hass.config.components:
        return
    from homeassistant.components import frontend, panel_custom
    from homeassistant.components.http import StaticPathConfig

    if not hass.data.get(_SERVED):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(URL, str(Path(__file__).parent / "www" / FILE), cache_headers=False)])
        hass.data[_SERVED] = True
    version = (await async_get_integration(hass, DOMAIN)).version
    url = f"{URL}?v={version}"
    frontend.add_extra_js_url(hass, url)
    hass.data[_JS] = url
    # Ohne Titel fehlt nur der Eintrag in der Seitenleiste. Die Adresse bleibt für Lesezeichen und Karte erreichbar.
    await panel_custom.async_register_panel(
        hass, webcomponent_name="eurojackpot-de-panel", frontend_url_path=PATH, module_url=url,
        sidebar_title=NAME if sidebar else None,
        sidebar_icon="mdi:ticket-confirmation" if sidebar else None, require_admin=False, config={"show_form": show_form})


def async_unregister(hass: HomeAssistant) -> None:
    if url := hass.data.pop(_JS, None):
        from homeassistant.components import frontend
        frontend.async_remove_panel(hass, PATH)
        frontend.remove_extra_js_url(hass, url)
