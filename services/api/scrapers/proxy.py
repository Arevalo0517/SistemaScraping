import os
from typing import Optional


class ProxyManager:
    """Wraps Decodo residential proxies.

    Returns None if not configured (any env var missing).
    Uses environment variables:
        - DECODO_PROXY_URL: Proxy server URL with port (e.g., proxy.decodo.com:10000)
        - DECODO_USERNAME: Proxy username
        - DECODO_PASSWORD: Proxy password
    """

    def __init__(self) -> None:
        self._url = os.getenv("DECODO_PROXY_URL", "")
        self._user = os.getenv("DECODO_USERNAME", "")
        self._pass = os.getenv("DECODO_PASSWORD", "")

    @property
    def enabled(self) -> bool:
        """Check if proxy is fully configured."""
        return bool(self._url and self._user and self._pass)

    def get_requests_proxies(self) -> Optional[dict[str, str]]:
        """Return proxy configuration for requests library.

        Returns:
            Dict with 'http' and 'https' keys, or None if not enabled
        """
        if not self.enabled:
            return None
        proxy = f"http://{self._user}:{self._pass}@{self._url}"
        return {"http": proxy, "https": proxy}

    def get_playwright_proxy(self) -> Optional[dict[str, str]]:
        """Return proxy configuration for Playwright.

        Returns:
            Dict with 'server', 'username', 'password' keys, or None if not enabled
        """
        if not self.enabled:
            return None
        return {
            "server": f"http://{self._url}",
            "username": self._user,
            "password": self._pass,
        }


proxy_manager = ProxyManager()
