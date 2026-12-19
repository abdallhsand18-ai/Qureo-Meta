"""Local Chromium + ChromeDriver manager for Android/Termux.

No stealth patches are used. Paths can be overridden with CHROMIUM_BINARY and
CHROMEDRIVER_PATH. A separate WebDriver instance must be created per user.
"""
from __future__ import annotations

import os
import shutil
import time
from pathlib import Path
from urllib.parse import urlsplit

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait


DEFAULT_CHROMIUM = "/data/data/com.termux/files/usr/bin/chromium-browser"
DEFAULT_CHROMEDRIVER = "/data/data/com.termux/files/usr/bin/chromedriver"


def _resolve_binary(env_name: str, default_path: str, command_name: str) -> str:
    configured = os.getenv(env_name, "").strip()
    candidate = configured or default_path
    if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
        return candidate
    discovered = shutil.which(command_name)
    if not discovered and command_name == "chromium-browser":
        discovered = shutil.which("chromium")
    if discovered:
        return discovered
    raise RuntimeError(
        f"لم يتم العثور على {command_name}. تحقق من تثبيت Chromium وChromeDriver "
        f"أو اضبط متغير {env_name}."
    )


def create_driver(download_dir: str | None = None, headless: bool | None = None,
                  mobile: bool = False, page_load_timeout: int = 45):
    """Start an isolated local Chromium session for one Telegram user."""
    chromium = _resolve_binary("CHROMIUM_BINARY", DEFAULT_CHROMIUM, "chromium-browser")
    chromedriver = _resolve_binary("CHROMEDRIVER_PATH", DEFAULT_CHROMEDRIVER, "chromedriver")

    options = webdriver.ChromeOptions()
    options.binary_location = chromium
    if headless is None:
        headless = os.getenv("CHROME_HEADLESS", "1").strip().lower() not in ("0", "false", "no")
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-background-networking")
    options.add_argument("--disable-features=Translate,BackForwardCache")
    options.add_argument("--window-size=1365,900")
    options.add_argument("--lang=en-US")
    options.page_load_strategy = "eager"

    if mobile:
        options.add_experimental_option("mobileEmulation", {
            "deviceMetrics": {"width": 412, "height": 915, "pixelRatio": 1},
            "userAgent": (
                "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/159.0.0.0 Mobile Safari/537.36"
            ),
        })

    if download_dir:
        path = Path(download_dir).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        options.add_experimental_option("prefs", {
            "download.default_directory": str(path),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
        })

    service = Service(executable_path=chromedriver)
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(max(10, int(page_load_timeout)))
    driver.set_script_timeout(30)
    driver.implicitly_wait(0)
    return driver


def wait_document_ready(driver, timeout: int = 20):
    WebDriverWait(driver, timeout).until(
        lambda current: current.execute_script("return document.readyState") in ("interactive", "complete")
    )


def export_browser_state(driver) -> dict:
    """Export cookies plus local/session storage for encrypted DB persistence."""
    origin = ""
    local_storage = {}
    session_storage = {}
    try:
        current = urlsplit(driver.current_url)
        if current.scheme in ("http", "https") and current.netloc:
            origin = f"{current.scheme}://{current.netloc}"
            local_storage = driver.execute_script(
                "const o={}; for(let i=0;i<localStorage.length;i++){"
                "const k=localStorage.key(i);o[k]=localStorage.getItem(k);} return o;"
            ) or {}
            session_storage = driver.execute_script(
                "const o={}; for(let i=0;i<sessionStorage.length;i++){"
                "const k=sessionStorage.key(i);o[k]=sessionStorage.getItem(k);} return o;"
            ) or {}
    except WebDriverException:
        pass
    return {
        "cookies": driver.get_cookies(),
        "origin": origin,
        "local_storage": local_storage if isinstance(local_storage, dict) else {},
        "session_storage": session_storage if isinstance(session_storage, dict) else {},
    }


def restore_browser_state(driver, state: dict, origin_url: str):
    """Restore cookies and web storage after opening the matching HTTPS origin."""
    if not isinstance(state, dict):
        return {"cookies": 0, "local_storage": 0, "session_storage": 0}
    target = urlsplit(origin_url)
    saved_origin = str(state.get("origin") or "")
    saved = urlsplit(saved_origin) if saved_origin else None
    if target.scheme != "https" or not target.hostname:
        raise ValueError("رابط استعادة الجلسة يجب أن يكون HTTPS.")
    if saved and saved.hostname and saved.hostname.lower() != target.hostname.lower():
        raise ValueError("ملف الجلسة لا يطابق نطاق الموقع المطلوب.")

    driver.get(f"{target.scheme}://{target.netloc}/")
    restored = 0
    for cookie in state.get("cookies") or []:
        if not isinstance(cookie, dict):
            continue
        item = dict(cookie)
        # Older saved browser profiles may use "expires" (float); Selenium expects
        # "expiry" (integer). Drop browser-internal fields Selenium rejects.
        expires = item.pop("expires", None)
        if expires is not None:
            try:
                expires = int(expires)
                if expires > 0:
                    item["expiry"] = expires
            except (TypeError, ValueError, OverflowError):
                pass
        for unsupported in ("partitionKey", "sourceScheme", "sourcePort", "sameParty", "priority", "hostOnly", "session"):
            item.pop(unsupported, None)
        if item.get("sameSite") not in ("Strict", "Lax", "None"):
            item.pop("sameSite", None)
        try:
            driver.add_cookie(item)
            restored += 1
        except WebDriverException:
            continue
    try:
        driver.execute_script(
            "for(const [k,v] of Object.entries(arguments[0]||{})){"
            "try{localStorage.setItem(k,String(v));}catch(e){}}",
            state.get("local_storage") or {},
        )
        driver.execute_script(
            "for(const [k,v] of Object.entries(arguments[0]||{})){"
            "try{sessionStorage.setItem(k,String(v));}catch(e){}}",
            state.get("session_storage") or {},
        )
    except WebDriverException:
        pass
    driver.get(origin_url)
    return {
        "cookies": restored,
        "local_storage": len(state.get("local_storage") or {}),
        "session_storage": len(state.get("session_storage") or {}),
    }


def close_driver(driver):
    if driver is None:
        return
    try:
        driver.quit()
    except WebDriverException:
        pass
