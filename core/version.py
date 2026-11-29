# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors.
"""The single source of truth for the MobTrazo product identity and version.

MobTrazo is a derived product built on IngeTrazo's engine. Upstream names are
kept in copyright notices and contributor credits; everything the user sees as
the application's identity comes from here.
"""

__version__ = "0.1"

APP_NAME = "MobTrazo"
APP_PUBLISHER = "Ing. Marco Sumari Tellez"
APP_URL = "https://github.com/tuxiasumari/ingetrazo"

#: What this program calls itself when it asks a server for something.
#: Not decoration: Cloudflare answers 403 to Python's default
#: ``Python-urllib/3.x``, so a download that does not say who it is comes
#: back Forbidden — which is how the online component library reached the
#: live site and found nothing.
USER_AGENT = f"{APP_NAME}/{__version__} ({APP_URL})"
