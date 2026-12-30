"""Sensoren."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import CURRENCY_EURO
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME
from .coordinator import EurojackpotCoordinator, numbers_text

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class Desc(SensorEntityDescription):
    value: Callable[[dict], object]
    attrs: Callable[[dict], dict | None] = lambda d: None


def _draw_attrs(d: dict) -> dict | None:
    x = d["last"]
    return x and {"date": x["date"], "numbers": x["main"], "euro_numbers": x["euro"],
                  "prizes": x["prizes"], "winners": x["winners"], "prizes_complete": x["complete"]}


def _ticket_state(d: dict) -> str:
    done = [t for t in d["tickets"] if t["result"]]
    if not done:
        return "Noch keine Auswertung"
    day = max(t["result"]["date"] for t in done)
    res = [t["result"] for t in done if t["result"]["date"] == day]
    wins = sum(r["wins"] for r in res)
    if not wins:
        return "Kein Gewinn"
    return f"{wins} Gewinnreihe{'n' if wins > 1 else ''}"


MONEY = {"device_class": SensorDeviceClass.MONETARY, "native_unit_of_measurement": CURRENCY_EURO,
         "suggested_display_precision": 2}
SENSORS = (
    Desc(key="numbers", icon="mdi:numeric", value=lambda d: d["last"] and numbers_text(d["last"]), attrs=_draw_attrs),
    Desc(key="next_draw", device_class=SensorDeviceClass.TIMESTAMP, value=lambda d: d["next"]),
    Desc(key="deadline", device_class=SensorDeviceClass.TIMESTAMP, value=lambda d: d["deadline"], attrs=lambda d: d["state"]),
    Desc(key="jackpot", icon="mdi:treasure-chest", device_class=SensorDeviceClass.MONETARY,
         native_unit_of_measurement=CURRENCY_EURO, suggested_display_precision=0, value=lambda d: d["jackpot"]),
    Desc(key="tickets", icon="mdi:ticket-confirmation", value=lambda d: sum(not t["finished"] for t in d["tickets"]),
         attrs=lambda d: {"tickets": [{k: v for k, v in t.items() if k != "results"} for t in d["tickets"]]}),
    Desc(key="result", icon="mdi:trophy-outline", value=_ticket_state),
    Desc(key="stake", icon="mdi:cash-minus", state_class=SensorStateClass.TOTAL, value=lambda d: d["stake"], **MONEY),
    Desc(key="winnings", icon="mdi:cash-plus", state_class=SensorStateClass.TOTAL, value=lambda d: d["winnings"], **MONEY),
    Desc(key="balance", icon="mdi:scale-balance", state_class=SensorStateClass.TOTAL, value=lambda d: d["balance"], **MONEY),
    Desc(key="account", icon="mdi:wallet", value=lambda d: d["account"] and d["account"]["amount"],
         attrs=lambda d: d["account"] and {"updated_at": d["account"]["at"]}, **MONEY),
)


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities(EurojackpotSensor(entry.runtime_data, d) for d in SENSORS)


class EurojackpotSensor(CoordinatorEntity[EurojackpotCoordinator], SensorEntity):
    entity_description: Desc
    _attr_has_entity_name = True
    _attr_attribution = "Daten: eurojackpot.com, Allwyn. Alle Angaben ohne Gewähr."
    _unrecorded_attributes = frozenset({"tickets", "prizes", "winners"})

    def __init__(self, coordinator: EurojackpotCoordinator, description: Desc) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_translation_key = description.key
        self._attr_unique_id = f"{DOMAIN}_{description.key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, DOMAIN)}, name=NAME, entry_type=DeviceEntryType.SERVICE,
                                            configuration_url="https://www.eurojackpot.de")

    @property
    def native_value(self):
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self):
        return self.entity_description.attrs(self.coordinator.data)
