"""Spielregeln, Einlesen von Tipps und Auswertung (ohne Home-Assistant-Abhängigkeit)."""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime, time, timedelta, tzinfo

from .const import MAX_ROWS, PRICE_PER_ROW

DRAW_TIME = time(20, 0)
TUE, FRI = 1, 4
CLASSES = {(5, 2): 1, (5, 1): 2, (5, 0): 3, (4, 2): 4, (4, 1): 5, (3, 2): 6,
           (4, 0): 7, (2, 2): 8, (3, 1): 9, (3, 0): 10, (1, 2): 11, (2, 1): 12}


class TicketError(ValueError):
    """Eingabe ist kein gültiger Schein. Der Text ist für den Nutzer gedacht."""


def check_row(main: list[int], euro: list[int], label: str) -> dict:
    if len(main) != 5 or len(euro) != 2:
        raise TicketError(f"{label}: Es müssen 5 Zahlen und 2 Eurozahlen sein "
                          f"(gefunden: {len(main)} und {len(euro)}). Systemscheine werden nicht unterstützt.")
    for nums, top, what in ((main, 50, "Zahlen"), (euro, 12, "Eurozahlen")):
        if len(set(nums)) != len(nums):
            raise TicketError(f"{label}: Eine der {what} kommt doppelt vor.")
        if not all(1 <= n <= top for n in nums):
            raise TicketError(f"{label}: {what} müssen zwischen 1 und {top} liegen.")
    return {"main": sorted(main), "euro": sorted(euro)}


def parse_rows(text: str) -> list[dict]:
    """'3 14 25 36 47 + 2 9', eine Reihe pro Zeile (oder mit ; getrennt)."""
    lines = [x for x in re.split(r"[\n;]+", text or "") if x.strip()]
    if not lines:
        raise TicketError("Es wurde keine Reihe eingegeben.")
    if len(lines) > MAX_ROWS:
        raise TicketError(f"Höchstens {MAX_ROWS} Reihen pro Schein.")
    rows = []
    for i, line in enumerate(lines, 1):
        if re.search(r"[^\d\s,.+|/–-]", line):
            raise TicketError(f"Reihe {i}: Bitte nur Zahlen eingeben, z. B. 3 14 25 36 47 + 2 9.")
        left, plus, right = line.partition("+")
        a, b = ([int(n) for n in re.findall(r"\d+", s)] for s in (left, right))
        if not plus and len(a) == 7:
            a, b = a[:5], a[5:]
        rows.append(check_row(a, b, f"Reihe {i}"))
    return rows


def parse_lotto_text(text: str) -> dict:
    """Kopierter Text der Seite 'Spielscheine > Eurojackpot' von Lotto Hessen."""
    text = (text or "").replace("\u00a0", " ").replace("\u00ad", "").replace("\r", "")
    if "Eurojackpot" not in text:
        raise TicketError("Das ist kein Eurojackpot-Schein. Bitte den Schein auf der Lotto-Seite öffnen.")
    blocks = list(re.finditer(r"Tipp\s+(\d+)\s+5\s*aus\s*50\s+((?:\d+\s+)+?)2\s*aus\s*12\s+((?:\d+\s+)+)", text + "\n"))
    if not blocks:
        raise TicketError("Keine Tipps gefunden. Bitte zuerst einen einzelnen Schein öffnen, nicht die Übersicht.")
    rows = [check_row([int(n) for n in b[2].split()], [int(n) for n in b[3].split()], f"Tipp {b[1]}") for b in blocks]
    head = re.search(r"(\d+)\s+Tipps?,\s*(\d+)\s+(Ziehung|Woche)(?:en|n)?\s+ab\s+(\d{2})\.(\d{2})\.(\d{4})", text)
    if not head:
        raise TicketError("Laufzeit und erste Ziehung wurden nicht erkannt. Bitte den Schein von Hand eintragen.")
    if int(head[1]) != len(rows):
        raise TicketError(f"Es stehen {head[1]} Tipps auf dem Schein, gelesen wurden aber {len(rows)}. "
                          "Bitte die Seite ganz laden und erneut versuchen.")
    first = date(int(head[6]), int(head[5]), int(head[4]))
    run = re.search(r"Laufzeit Eurojackpot:.*?\(([^)]*)\)", text, re.S)
    names = run[1] if run else ""
    days = [d for d, key in ((TUE, "Di"), (FRI, "Fr")) if key in names]
    if first.weekday() not in days:
        if first.weekday() not in (TUE, FRI):
            raise TicketError("Die erste Ziehung liegt nicht auf einem Dienstag oder Freitag.")
        days = [first.weekday()] if not days else [TUE, FRI]
    count = int(head[2]) * (len(days) if head[3] == "Woche" else 1)
    fee = re.search(r"Bearbeitungsgebühr:\s*([\d.]+,\d{2})", text)
    return {"rows": rows, "days": days, "first": first.isoformat(), "draws": count,
            "fee": float(fee[1].replace(".", "").replace(",", ".")) if fee else 0.0}


# Allgemeines Einlesen für Lotto-Seiten ohne eigene Vorlage ---------------------------------------
_FIELD = re.compile(r"^(?:(?:Tipp|Feld|Spielfeld|Reihe|Tippreihe|Spiel|Kästchen)\s*(?:Nr\.?\s*)?(?:\d{1,2}|[A-Z])\b\s*[:.)-]?"
                    r"|\d{1,2}\s*[.):](?=\s|$))\s*", re.I)
_LABEL = re.compile(r"5\s*aus\s*50|2\s*aus\s*12|(?:Deine|Ihre|Meine)?\s*(?:Tipp|Euro)?zahlen|Normal(?:tipp|schein)?(?:\s*5\s*\+\s*2)?"
                    r"|Quick-?Tipp", re.I)
_DRAWN = re.compile(r"Gewinnzahl|Gezogen|Ziehungsergebnis|Quoten", re.I)
_DATE = r"(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})(?!\d)"


def _valid(nums: list[int]) -> dict | None:
    try:
        return check_row(nums[:5], nums[5:], "Reihe")
    except TicketError:
        return None


def find_rows(text: str) -> list[dict]:
    """Sucht Folgen aus 5 Zahlen und 2 Eurozahlen. Lieber nichts finden als etwas Falsches."""
    runs, run, skip = [], [], False
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if _DRAWN.search(line):          # gezogene Zahlen sind kein Tipp
            runs, run, skip = [*runs, run], [], True
            continue
        rest = _FIELD.sub("", line)
        if rest != line:
            runs, run, skip = [*runs, run], [], False
        rest = _LABEL.sub(" ", rest)
        if re.search(r"[^\d\s,;+|/:()–-]", rest) or re.search(r"\d{3,}|\d[:/]\d|\d,\d{2}\b(?![\s,]*\d)", rest):
            runs, run, skip = [*runs, run], [], False
        elif not skip:
            run = run + [int(n) for n in re.findall(r"\d+", rest)]
    rows = []
    for nums in [*runs, run]:
        found = [_valid(nums[i:i + 7]) for i in range(0, len(nums), 7)]
        grid = any(nums[i:i + 8] == list(range(nums[i], nums[i] + 8)) for i in range(len(nums) - 7))
        if nums and not len(nums) % 7 and all(found) and not grid:
            rows += found
    return rows


def parse_any_text(text: str) -> dict:
    """Entwurf aus beliebigem Text. Was nicht sicher erkannt wird, bleibt None und wird in der Vorschau ergänzt."""
    text = (text or "").replace("\u00a0", " ").replace("\u00ad", "").replace("\r", "").replace("\t", " ")
    if not re.search(r"Euro\s*-?jackpot", text, re.I):
        raise TicketError("Das ist kein Eurojackpot-Schein. Bitte den Schein auf der Lotto-Seite öffnen.")
    rows = find_rows(text)
    if not rows:
        raise TicketError("Keine Reihen erkannt. Bitte einen einzelnen Schein öffnen oder ihn von Hand eintragen.")
    if len(rows) > MAX_ROWS:
        raise TicketError(f"Höchstens {MAX_ROWS} Reihen pro Schein.")
    first = None
    for m in re.finditer(r"(?:\bab|erste\s+(?:Ziehung|Teilnahme)|Ziehung(?:en|stag|sdatum)?|Teilnahme(?:\s+ab)?|Spielbeginn|gültig\s+(?:ab|für))"
                         r"[^\d\n]{0,30}\n?[^\d\n]{0,20}" + _DATE, text, re.I):
        try:
            day = date(int(m[3]) + (2000 if len(m[3]) == 2 else 0), int(m[2]), int(m[1]))
        except ValueError:
            continue
        if day.weekday() in (TUE, FRI):
            first = day
            break
    span = re.search(r"\((Di|Fr)\w*\.?\s*(?:(?:\+|und|&|/|,)\s*(Di|Fr)\w*\.?)?\)|\b(Dienstag|Freitag)s?\s*(?:\+|und|&|/)\s*(Dienstag|Freitag)", text)
    names = {n[:2] for n in (span.groups() if span else ()) if n}
    days = [d for d, key in ((TUE, "Di"), (FRI, "Fr")) if key in names] or None
    if days and first and first.weekday() not in days:
        days = None
    run = re.search(r"\b(\d{1,2})\s+(Ziehung|Woche)(?:en|n)?\b", text)
    draws = None
    if run and int(run[1]):
        if run[2] == "Ziehung":
            draws = int(run[1])
        elif days:
            draws = int(run[1]) * len(days)
    if draws == 1 and first and not days:
        days = [first.weekday()]
    fee = re.search(r"(?:Bearbeitungs|Schein|Spielschein|Service)?gebühr(?:en)?[^\d\n]{0,20}\n?\s*(\d{1,2},\d{2})", text, re.I)
    return {"rows": rows, "days": days, "first": first.isoformat() if first else None, "draws": draws,
            "fee": float(fee[1].replace(",", ".")) if fee else None}


def read_ticket(text: str, state: str) -> dict:
    """Hessen: genaue Vorlage. Sonst erst dieselbe Vorlage, dann ein Entwurf ("draft") zum Prüfen."""
    if state == "he":
        return parse_lotto_text(text)
    try:
        return parse_lotto_text(text)
    except TicketError:
        return {**parse_any_text(text), "draft": True}


def ticket_id(ticket: dict) -> str:
    """Gleicher Inhalt ergibt dieselbe Kennung: doppelter Import legt nichts doppelt an."""
    raw = repr((sorted((tuple(r["main"]), tuple(r["euro"])) for r in ticket["rows"]),
                ticket["days"], ticket["first"], ticket["draws"]))
    return hashlib.sha256(raw.encode()).hexdigest()[:10]


def draw_dates(start: date, end: date, days=(TUE, FRI)) -> list[date]:
    return [start + timedelta(n) for n in range((end - start).days + 1) if (start + timedelta(n)).weekday() in days]


def last_date(ticket: dict) -> date | None:
    """Letzte Ziehung des Scheins, None bei unbegrenzter Laufzeit."""
    if not ticket["draws"]:
        return None
    d, left = date.fromisoformat(ticket["first"]), ticket["draws"]
    while True:
        if d.weekday() in ticket["days"]:
            left -= 1
            if not left:
                return d
        d += timedelta(1)


def drawn_dates(ticket: dict, now: datetime) -> list[date]:
    """Bereits gezogene Termine des Scheins (now = Ortszeit Berlin)."""
    end = now.date() if now.time() >= DRAW_TIME else now.date() - timedelta(1)
    last = last_date(ticket)
    return draw_dates(date.fromisoformat(ticket["first"]), min(end, last) if last else end, ticket["days"])


def covers(ticket: dict, day: date) -> bool:
    last = last_date(ticket)
    return day.weekday() in ticket["days"] and date.fromisoformat(ticket["first"]) <= day and (last is None or day <= last)


def next_draw(now: datetime, tz: tzinfo) -> datetime:
    d = now.date()
    while d.weekday() not in (TUE, FRI) or datetime.combine(d, DRAW_TIME, tz) <= now:
        d += timedelta(1)
    return datetime.combine(d, DRAW_TIME, tz)


def class_text(main_hits: int, euro_hits: int) -> str:
    text = f"{main_hits} Richtige"
    return text + (f" + {euro_hits} Eurozahl{'en' if euro_hits > 1 else ''}" if euro_hits else "")


def evaluate(ticket: dict, draw: dict) -> dict:
    """Vergleich eines Scheins mit einer Ziehung."""
    rows, total = [], 0.0
    pending = False
    for r in ticket["rows"]:
        hits = [n for n in r["main"] if n in draw["main"]]
        euro_hits = [n for n in r["euro"] if n in draw["euro"]]
        cls = CLASSES.get((len(hits), len(euro_hits)))
        amount = None
        if cls:
            amount = draw["prizes"].get(str(cls)) or None
            pending = pending or amount is None
            total += amount or 0
        rows.append({"hits": hits, "euro_hits": euro_hits, "class": cls, "amount": amount,
                     "text": class_text(len(hits), len(euro_hits))})
    return {"date": draw["date"], "main": draw["main"], "euro": draw["euro"], "rows": rows,
            "wins": sum(1 for r in rows if r["class"]), "amount": round(total, 2), "pending": pending}


def stake(ticket: dict, drawn: int) -> float:
    return round(len(ticket["rows"]) * PRICE_PER_ROW * (ticket["draws"] or drawn) + ticket.get("fee", 0), 2)


def euro(value: float) -> str:
    return f"{value:,.2f} €".replace(",", "#").replace(".", ",").replace("#", ".")
