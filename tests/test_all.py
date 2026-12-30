from datetime import date, datetime
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo

import pytest
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events, async_mock_service

from custom_components.eurojackpot_de import game
from custom_components.eurojackpot_de.api import ApiError, Client, parse_draw, parse_jackpot
from custom_components.eurojackpot_de.const import DOMAIN

TZ = ZoneInfo("Europe/Berlin")
API = "custom_components.eurojackpot_de.coordinator.Client"
QUOTES = {1: 0, 2: 2277645.4, 3: 321121.5, 4: 5885.3, 5: 353.1, 6: 162, 7: 123.9, 8: 25.4, 9: 22, 10: 18.3, 11: 11.9, 12: 10.3}
PAGE = """Kein Gewinn oder noch nicht ermittelt.
Eurojackpot, 04.12.2026, 18:06 Uhr
Eurojackpot
2 Tipps, 1 Ziehung ab 04.12.2026
4,20 €
Spielauftragsnummer: 1234567890123456
Tipp 1
5aus50
8
29
34
10
11
2aus12
2
9
Normal 5 + 2
Tipp 2
5aus50
1
2
3
4
5
2aus12
1
3
Normal 5 + 2
Losnummer:
1234567
Laufzeit Eurojackpot:
1 Ziehung
(Fr)
Bearbeitungsgebühr:
0,20 €
"""


def payload(day="2026-12-25", quotes=QUOTES):
    return {"error": None, "head": {"datum": day}, "zahlen": {"hauptlotterie": {"ziehungen": [
        {"zahlen": ["44", "34", "49", "29", "8"]}, {"zahlen": ["6", "2"]}]}},
        "auswertung": {"quoten": {"hauptlotterie": {"ziehungen": [{"gewinnklassen": [
            {"klasse": k, "quote": v, "anzahl": 1} for k, v in quotes.items()]}]}}}}


def at(*a):
    return datetime(*a, tzinfo=TZ)


def test_parse_rows():
    assert game.parse_rows("47 3 14 25 36 + 9 2\n1,2,3,4,5 + 1,2")[0] == {"main": [3, 14, 25, 36, 47], "euro": [2, 9]}
    for bad in ("", "1 2 3 4 + 1 2", "1 2 3 4 51 + 1 2", "1 2 3 4 5 + 1 13", "1 1 3 4 5 + 1 2", "a 2 3 4 5 + 1 2", "1 2 3 4 5 + 0 2"):
        with pytest.raises(game.TicketError):
            game.parse_rows(bad)


def test_parse_page():
    t = game.parse_lotto_text(PAGE)
    assert t["rows"][0] == {"main": [8, 10, 11, 29, 34], "euro": [2, 9]} and len(t["rows"]) == 2
    assert (t["first"], t["draws"], t["days"], t["fee"]) == ("2026-12-04", 1, [4], 0.2)
    multi = game.parse_lotto_text(PAGE.replace("1 Ziehung ab", "4 Ziehungen ab").replace("(Fr)", "(Di + Fr)"))
    assert multi["days"] == [1, 4] and game.last_date(multi) == date(2026, 12, 15)
    for bad in ("", "Eurojackpot", PAGE.replace("2 Tipps", "3 Tipps"), PAGE.replace("29\n34\n", "29\n34\n35\n", 1)):
        with pytest.raises(game.TicketError):
            game.parse_lotto_text(bad)


def test_dates():
    assert game.next_draw(at(2026, 12, 29, 19, 59), TZ) == at(2026, 12, 29, 20)
    assert game.next_draw(at(2026, 12, 29, 20), TZ) == at(2027, 1, 1, 20)
    t = {"first": "2026-12-22", "days": [1, 4], "draws": 3}
    assert game.last_date(t) == date(2026, 12, 29)
    assert len(game.drawn_dates(t, at(2026, 12, 29, 12))) == 2 and len(game.drawn_dates(t, at(2027, 2, 1, 12))) == 3
    assert game.drawn_dates(t, at(2026, 12, 1, 12)) == []


def test_draw_and_evaluate():
    d = parse_draw(payload(), date(2026, 12, 25))
    assert d["main"] == [8, 29, 34, 44, 49] and d["complete"]
    assert parse_draw(payload(), date(2026, 12, 29)) is None and parse_draw({"error": "x"}, date(2026, 12, 25)) is None
    r = game.evaluate({"rows": game.parse_rows("8 29 34 1 2 + 2 3\n1 2 3 4 5 + 1 3\n8 1 3 4 5 + 2 6")}, d)
    assert [x["class"] for x in r["rows"]] == [9, None, 11] and r["amount"] == 33.9 and not r["pending"]
    assert game.evaluate({"rows": game.parse_rows("8 29 34 1 2 + 2 3")}, parse_draw(payload(quotes={}), date(2026, 12, 25)))["pending"]
    assert len(game.CLASSES) == 12 and game.euro(1234567.5) == "1.234.567,50 €"
    assert parse_jackpot({"drawTime": 1798569000000, "prizeCategories": [{"id": 1, "jackpot": 79e6}]}, TZ) == ("2026-12-29", 79e6)
    assert parse_jackpot(None, TZ) is None


async def setup(hass, client, **options):
    entry = MockConfigEntry(domain=DOMAIN, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
def client():
    with patch("custom_components.eurojackpot_de.Client") as c:
        inst = c.return_value
        inst.quotes = QUOTES

        async def draw(day):
            return parse_draw(payload(day.isoformat(), inst.quotes), day) if day <= inst.until else None
        inst.until = date(2026, 12, 25)
        inst.draw = AsyncMock(side_effect=draw)
        inst.jackpot = AsyncMock(return_value=[("2026-12-29", 79e6)])
        yield inst


def state(hass, key):
    from homeassistant.helpers import entity_registry as er
    return hass.states.get(er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{DOMAIN}_{key}"))


async def test_full_flow(hass, client, freezer):
    freezer.move_to(at(2026, 12, 29, 18, 20))
    calls, events = async_mock_service(hass, "notify", "mobile_app_test"), async_capture_events(hass, "eurojackpot_de_ticket_result")
    entry = await setup(hass, client, notify_services=["mobile_app_test"])
    assert state(hass, "numbers").state == "8 29 34 44 49 + 2 6" and float(state(hass, "jackpot").state) == 79e6
    c = entry.runtime_data
    data = {"numbers": "8 29 34 1 2 + 2 3\n1 2 3 4 5 + 1 3", "first_draw": "2026-12-29", "days": "tue", "fee": 0.2, "name": "<b>Test"}
    t = await hass.services.async_call(DOMAIN, "add_ticket", data, blocking=True, return_response=True)
    assert state(hass, "tickets").state == "1" and float(state(hass, "stake").state) == 4.2 and not calls
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "add_ticket", data, blocking=True)
    # nach der Ziehung: erst Zahlen, dann Quoten
    freezer.move_to(at(2026, 12, 29, 20, 16))
    await c.async_refresh()
    assert state(hass, "tickets").attributes["tickets"][0]["waiting"] and c.update_interval.total_seconds() == 600
    client.until, client.quotes = date(2026, 12, 29), {}
    await c.async_refresh()
    await hass.async_block_till_done()
    assert len(calls) == 1 and "Quoten folgen" in calls[0].data["message"] and c.update_interval.total_seconds() == 600
    client.quotes = QUOTES
    await c.async_refresh()
    await c.async_refresh()
    await hass.async_block_till_done()
    assert len(calls) == 2 and "22,00 €" in calls[1].data["message"] and "abgelaufen" in calls[1].data["message"]
    assert len(events) == 2 and events[1].data["amount"] == 22 and state(hass, "tickets").state == "0"
    assert float(state(hass, "balance").state) == 17.8 and state(hass, "result").state == "1 Gewinnreihe"
    # Neustart: gespeichert und keine doppelte Meldung
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(calls) == 2 and float(state(hass, "winnings").state) == 22
    await hass.services.async_call(DOMAIN, "delete_ticket", {"ticket_id": t["id"]}, blocking=True)
    await hass.async_block_till_done()
    assert float(state(hass, "stake").state) == 0


async def test_import(hass, client, freezer):
    freezer.move_to(at(2026, 12, 29, 18, 20))
    await setup(hass, client)
    call = lambda **k: hass.services.async_call(DOMAIN, "import_ticket", {"text": PAGE, **k}, blocking=True, return_response=True)
    assert (await call(preview=True))["exists"] is False and state(hass, "tickets").attributes["tickets"] == []
    await call()
    t = state(hass, "tickets").attributes["tickets"][0]
    assert (await call(preview=True))["exists"] and t["finished"] and t["winnings"] == 22 and t["name"] == "Schein vom 04.12.2026"
    assert "1234567" not in str(t)


async def test_outage_keeps_data(hass, client, freezer):
    freezer.move_to(at(2026, 12, 29, 18, 20))
    entry = await setup(hass, client)
    freezer.move_to(at(2026, 12, 29, 20, 30))
    client.draw.side_effect = ApiError("weg")
    client.jackpot.side_effect = ApiError("weg")
    await entry.runtime_data.async_refresh()
    assert state(hass, "numbers").state.startswith("8 29")


async def test_reminder(hass, client, freezer):
    from pytest_homeassistant_custom_component.common import async_fire_time_changed
    freezer.move_to(at(2026, 12, 29, 16, 0))
    calls = async_mock_service(hass, "notify", "x")
    await setup(hass, client, notify_services=["x"], reminder_minutes=60)
    freezer.move_to(at(2026, 12, 29, 18, 0, 1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    text = calls[0].data["message"]
    assert len(calls) == 1 and "19:00 Uhr" in text and "süchtig" in text and "Mio" not in text  # neutral, mit Hinweis


async def test_config_and_options(hass, client):
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert r["type"] == "form"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"state": "bb", "confirm": False})
    assert r["step_id"] == "user" and r["errors"] == {"confirm": "not_confirmed"}  # ohne Bestätigung keine Einrichtung
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"state": "bb", "confirm": True})
    assert r["step_id"] == "settings" and r["data_schema"]({})["deadline"] == "18:40:00"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"deadline": "18:45:00", "notify_services": ["mobile_app_a"], "notify_no_win": True, "reminder_minutes": 0})
    assert r["type"] == "create_entry"
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"state": "bb", "deadline": "19:00:00", "notify_no_win": False, "reminder_minutes": 30})
    assert r["type"] == "create_entry"
    await hass.async_block_till_done()
    assert await hass.config_entries.async_remove(entry.entry_id)


async def test_balance(hass, client):
    entry = await setup(hass, client)
    assert state(hass, "account").state == "unknown"
    await hass.services.async_call(DOMAIN, "set_balance", {"amount": 12.5}, blocking=True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert float(state(hass, "account").state) == 12.5 and state(hass, "account").attributes["updated_at"]


async def test_jackpot_after_deadline():
    """Echte Lage nach Annahmeschluss: 295 ist aktiv ohne Betrag, 294 geschlossen mit Jackpot."""
    draw = lambda n, t, j: {"drawId": n, "drawTime": t, "prizeCategories": [{"id": 1, "jackpot": j}]}
    replies = {"last-result-and-active": {"last": draw(293, 1798223400000, 68e6), "active": draw(295, 1798828200000, 0.0)},
               "294": draw(294, 1798569000000, 79e6)}
    c = Client(None)
    c._get = AsyncMock(side_effect=lambda url, params=None: replies[url.rsplit("/", 1)[1]])
    assert await c.jackpot(TZ) == [("2026-12-29", 79e6)]
    replies["last-result-and-active"] = {"last": draw(294, 1798569000000, 79e6), "active": draw(295, 1798828200000, 87e6)}
    assert await c.jackpot(TZ) == [("2027-01-01", 87e6)]


GENERIC = """EUROJACKPOT
Feld 1
3
14
25
36
47
Eurozahlen
2
9
Laufzeit: 2 Wochen (Di + Fr)
Erste Ziehung
Dienstag, 05.01.2027
"""


def test_any_text():
    t = game.read_ticket(GENERIC, "bw")
    assert t["draft"] and t["rows"] == [{"main": [3, 14, 25, 36, 47], "euro": [2, 9]}]
    assert (t["first"], t["days"], t["draws"], t["fee"]) == ("2027-01-05", [1, 4], 4, None)
    line = game.read_ticket("Eurojackpot\nTipp 1: 3 14 25 36 47 + 2 9\nTipp 2: 1 2 3 4 5 + 1 12", "nw")
    assert len(line["rows"]) == 2 and line["first"] is None and line["days"] is None
    drawn = game.read_ticket("Eurojackpot\nGewinnzahlen vom 29.12.2026\n6 7 21 35 47 + 4 12\nReihe A 1 2 3 4 5 + 1 2", "by")
    assert drawn["rows"] == [{"main": [1, 2, 3, 4, 5], "euro": [1, 2]}] and drawn["first"] is None
    assert "draft" not in game.read_ticket(PAGE, "bw")
    grid = "Eurojackpot\n" + "\n".join(map(str, range(1, 51))) + "\n" + "\n".join(map(str, range(1, 13)))
    for bad in ("", "Lotto 6aus49\n1 2 3 4 5 6 7", grid, "Eurojackpot\nTipp 1: 1 2 3 4 5 6 + 1 2"):
        with pytest.raises(game.TicketError):
            game.read_ticket(bad, "bw")
    with pytest.raises(game.TicketError):
        game.read_ticket(GENERIC, "he")


def test_lands():
    from custom_components.eurojackpot_de.lands import LANDS
    assert len(LANDS) == 16 and all(x.url.startswith("https://www.") and "18:40:00" <= x.deadline <= "19:00:00" for x in LANDS.values())


async def test_state(hass, client, freezer):
    freezer.move_to(at(2026, 12, 29, 18, 20))
    entry = await setup(hass, client)      # Eintrag aus einer alten Version ohne Bundesland
    a = state(hass, "deadline").attributes
    assert (a["state_code"], a["import_tested"]) == ("he", True) and state(hass, "deadline").state == "2026-12-29T18:00:00+00:00"
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"state": "ni", "deadline": "19:00:00", "notify_no_win": True, "reminder_minutes": 0})
    await hass.async_block_till_done()
    a = state(hass, "deadline").attributes
    assert entry.options["deadline"] == "18:50:00" and a["lottery"] == "Lotto Niedersachsen" and not a["import_tested"]
    call = lambda **k: hass.services.async_call(DOMAIN, "import_ticket", {"text": GENERIC, **k}, blocking=True, return_response=True)
    assert (await call(preview=True))["draft"]
    with pytest.raises(ServiceValidationError):
        await call()
    assert state(hass, "tickets").attributes["tickets"] == []
