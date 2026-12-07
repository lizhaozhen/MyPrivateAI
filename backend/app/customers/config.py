import os
from urllib.parse import urlsplit

from app.core import config

PUBLIC_ORIGIN = os.getenv("MYPRIVATEAI_PUBLIC_ORIGIN", "").strip().rstrip("/")
OIDC_DISCOVERY_URL = os.getenv("MYPRIVATEAI_OIDC_DISCOVERY_URL", "").strip()
OIDC_CLIENT_ID = os.getenv("MYPRIVATEAI_OIDC_CLIENT_ID", "").strip()
OIDC_CLIENT_SECRET = os.getenv("MYPRIVATEAI_OIDC_CLIENT_SECRET", "").strip()
OIDC_STATE_SECRET = os.getenv("MYPRIVATEAI_OIDC_STATE_SECRET", "").strip()
EXTENSION_ORIGIN = os.getenv("MYPRIVATEAI_EXTENSION_ORIGIN", "").strip()
LOCAL_ORIGINS = frozenset(
    f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (5173, 8000)
)
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
HOSTED = config.PDF_STORAGE == "azure" or bool(
    PUBLIC_ORIGIN and urlsplit(PUBLIC_ORIGIN).hostname not in LOCAL_HOSTS
)
SECURE_COOKIES = HOSTED or urlsplit(PUBLIC_ORIGIN).scheme == "https"


def oidc_enabled() -> bool:
    return bool(OIDC_DISCOVERY_URL and OIDC_CLIENT_ID and OIDC_CLIENT_SECRET and OIDC_STATE_SECRET)


def validate_configuration() -> None:
    origin = urlsplit(PUBLIC_ORIGIN)
    if HOSTED and (origin.scheme != "https" or not origin.hostname):
        raise ValueError("Hosted mode requires an HTTPS MYPRIVATEAI_PUBLIC_ORIGIN.")
    if PUBLIC_ORIGIN and (origin.scheme not in {"http", "https"} or not origin.hostname
                          or origin.path or origin.query or origin.fragment or origin.username or origin.password):
        raise ValueError("MYPRIVATEAI_PUBLIC_ORIGIN must be a site origin.")
    if any((OIDC_DISCOVERY_URL, OIDC_CLIENT_ID, OIDC_CLIENT_SECRET, OIDC_STATE_SECRET)):
        if not oidc_enabled() or not PUBLIC_ORIGIN or len(OIDC_STATE_SECRET) < 32:
            raise ValueError("Configure all OIDC settings, including a random state secret of at least 32 characters.")
        if urlsplit(OIDC_DISCOVERY_URL).scheme != "https":
            raise ValueError("The OIDC discovery URL must use HTTPS.")


def allowed_origins() -> frozenset[str]:
    if HOSTED:
        return frozenset({PUBLIC_ORIGIN})
    origins = LOCAL_ORIGINS | ({PUBLIC_ORIGIN} if PUBLIC_ORIGIN else set())
    if EXTENSION_ORIGIN.startswith("chrome-extension://"):
        origins |= {EXTENSION_ORIGIN}
    return origins
