"""Constants for the Fermax Blue integration."""

DOMAIN = "fermax_blue"

# Configuration keys
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_DEVICE_ID = "device_id"

# API endpoints
AUTH_URL = "https://oauth-pro-duoxme.fermax.io/oauth/token"
BASE_URL = "https://pro-duoxme.fermax.io"

# Fake client app and iOS device headers
COMMON_HEADERS = {
    "app-version": "3.2.1",
    "accept-language": "en-ES;q=1.0, es-ES;q=0.9, ru-ES;q=0.8",
    "phone-os": "16.4",
    "user-agent": "Blue/3.2.1 (com.fermax.bluefermax; build:3; iOS 16.4.0) Alamofire/3.2.1",
    "phone-model": "iPad14,5",
    "app-build": "3",
}

AUTH_HEADERS = {
    **COMMON_HEADERS,
    "Authorization": "Basic ZHB2N2lxejZlZTVtYXptMWlxOWR3MWQ0MnNseXV0NDhrajBtcDVmdm81OGo1aWg6Yzd5bGtxcHVqd2FoODV5aG5wcnYwd2R2eXp1dGxjbmt3NHN6OTBidWxkYnVsazE=",
    "Content-Type": "application/x-www-form-urlencoded",
}
