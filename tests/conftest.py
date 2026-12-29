import habluetooth.util

if not hasattr(habluetooth.util, "recover_adapter"):
    habluetooth.util.recover_adapter = None  # nur fuer aeltere Testumgebungen

import pytest


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    yield
