"""Konstanten."""
DOMAIN = "eurojackpot_de"
NAME = "Eurojackpot"

CONF_DEADLINE = "deadline"
CONF_NOTIFY = "notify_services"
CONF_NOTIFY_LOSS = "notify_no_win"
CONF_PAGE_FORM = "page_form"
CONF_SIDEBAR = "sidebar"
CONF_REMINDER = "reminder_minutes"
CONF_CONFIRM = "confirm"
CONF_STATE = "state"

PRICE_PER_ROW = 2.0
MAX_ROWS = 30
HISTORY_DAYS = 365      # so weit zurück werden Ziehungen für Scheine nachgeladen
FETCH_PER_REFRESH = 12  # höchstens so viele Ziehungen je Abruf

EVENT_DRAW = f"{DOMAIN}_draw"
EVENT_RESULT = f"{DOMAIN}_ticket_result"
