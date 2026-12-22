"""Constants for the Clicky Web Analytics integration."""

from datetime import timedelta
from typing import Final

DOMAIN = "clicky"
UPDATE_INTERVAL: Final = timedelta(minutes=1)
REQUEST_TIMEOUT: Final = 30
CONF_API_URL = "https://api.clicky.com/api/stats/4"
CONF_SITE_ID: Final = "site_id"
CONF_SITEKEY: Final = "sitekey"

# Sensor key -> Clicky API report type. All of these are fetched in a single
# request on every poll.
REPORT_TYPES: Final[dict[str, str]] = {
    "visitorsOnline": "visitors-online",
    "timeTotal": "time-total",
    "visitors": "visitors",
    "visitorsUnique": "visitors-unique",
    "visitorsNew": "visitors-new",
    "actions": "actions",
    "actionsPageviews": "actions-pageviews",
    "actionsDownloads": "actions-downloads",
    "actionsOutbounds": "actions-outbounds",
    "actionsClicks": "actions-clicks",
    "actionsAverage": "actions-average",
    "timeAverage": "time-average",
    "bounceRate": "bounce-rate",
}
