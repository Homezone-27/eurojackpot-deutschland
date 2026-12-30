"""Bundesländer: Lotto-Seite und Annahmeschluss.

Annahmeschluss online laut lotto.de (gleich für Dienstag und Freitag), Seiten laut Whitelist der
Glücksspielbehörde. Beides kann sich ändern, der Annahmeschluss lässt sich in den Optionen anpassen.
"""
from __future__ import annotations

from typing import NamedTuple


class Land(NamedTuple):
    name: str
    lottery: str
    url: str
    deadline: str


LANDS: dict[str, Land] = {
    "bw": Land("Baden-Württemberg", "Lotto Baden-Württemberg", "https://www.lotto-bw.de/", "19:00:00"),
    "by": Land("Bayern", "Lotto Bayern", "https://www.lotto-bayern.de/", "19:00:00"),
    "be": Land("Berlin", "Lotto Berlin", "https://www.lotto-berlin.de/", "18:45:00"),
    "bb": Land("Brandenburg", "Lotto Brandenburg", "https://www.lotto-brandenburg.de/", "18:40:00"),
    "hb": Land("Bremen", "Lotto Bremen", "https://www.lotto-bremen.de/", "18:45:00"),
    "hh": Land("Hamburg", "Lotto Hamburg", "https://www.lotto-hh.de/", "18:45:00"),
    "he": Land("Hessen", "Lotto Hessen", "https://www.lotto-hessen.de/mein-lotto/spielscheine/spielscheine", "19:00:00"),
    "mv": Land("Mecklenburg-Vorpommern", "Lotto Mecklenburg-Vorpommern", "https://www.lottomv.de/", "18:45:00"),
    "ni": Land("Niedersachsen", "Lotto Niedersachsen", "https://www.lotto-niedersachsen.de/", "18:50:00"),
    "nw": Land("Nordrhein-Westfalen", "WestLotto", "https://www.westlotto.de/", "18:59:00"),
    "rp": Land("Rheinland-Pfalz", "Lotto Rheinland-Pfalz", "https://www.lotto-rlp.de/", "18:45:00"),
    "sl": Land("Saarland", "Saartoto", "https://www.saartoto.de/", "18:45:00"),
    "sn": Land("Sachsen", "Sachsenlotto", "https://www.sachsenlotto.de/", "18:45:00"),
    "st": Land("Sachsen-Anhalt", "Lotto Sachsen-Anhalt", "https://www.lottosachsenanhalt.de/", "18:45:00"),
    "sh": Land("Schleswig-Holstein", "Lotto Schleswig-Holstein", "https://www.lotto-sh.de/", "18:45:00"),
    "th": Land("Thüringen", "Lotto Thüringen", "https://www.lotto-thueringen.de/", "19:00:00"),
}
DEFAULT_LAND = "he"         # Einträge aus Versionen vor 1.5.0 kennen kein Bundesland und stammen aus der Hessen-Fassung
TESTED = frozenset({"he"})  # mit einem echten Schein geprüft


def land_of(options) -> tuple[str, Land]:
    code = options.get("state", DEFAULT_LAND)
    return (code, LANDS[code]) if code in LANDS else (DEFAULT_LAND, LANDS[DEFAULT_LAND])
