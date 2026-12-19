"""Per-user Selenium runtime with encrypted-state payload compatibility.

The caller owns encryption/database persistence. This module only converts the
existing Playwright storage_state shape to/from Selenium cookies and web storage.
"""
from __future__ import annotations

from selenium_browser import create_driver, close_driver, export_browser_state, restore_browser_state
from selenium_login import login_with_driver, QUREO_LOGIN, SPX_LOGIN


def _selenium_state_from_legacy(payload: dict | None) -> dict:
    payload = payload if isinstance(payload, dict) else {}
    legacy = payload.get("storage_state") or {}
    cookies = legacy.get("cookies") or []
    origins = legacy.get("origins") or []
    local_storage = {}
    for origin in origins:
        if isinstance(origin, dict) and origin.get("origin"):
            # Only restore storage for the origin being opened. Most QUREO profiles
            # have a single application origin; never merge unrelated origins.
            local_storage = {
                str(item.get("name")): str(item.get("value"))
                for item in (origin.get("localStorage") or [])
                if isinstance(item, dict) and item.get("name") is not None
            }
            saved_origin = str(origin.get("origin"))
            break
    else:
        saved_origin = ""
    session = payload.get("session_storage") or {}
    return {
        "cookies": cookies,
        "origin": saved_origin or str(session.get("origin") or ""),
        "local_storage": local_storage,
        "session_storage": session.get("values") or {},
    }


def _legacy_payload_from_selenium(state: dict) -> dict:
    origin = str(state.get("origin") or "")
    origins = []
    if origin:
        origins.append({
            "origin": origin,
            "localStorage": [
                {"name": str(k), "value": str(v)}
                for k, v in (state.get("local_storage") or {}).items()
            ],
        })
    return {
        "storage_state": {"cookies": state.get("cookies") or [], "origins": origins},
        "session_storage": {
            "origin": origin,
            "values": state.get("session_storage") or {},
        },
    }


def open_selenium_session(entry_url: str, saved_payload: dict | None = None,
                          download_dir: str | None = None) -> tuple:
    driver = create_driver(download_dir=download_dir)
    try:
        if saved_payload:
            state = _selenium_state_from_legacy(saved_payload)
            if state.get("cookies") or state.get("local_storage") or state.get("session_storage"):
                try:
                    restore_browser_state(driver, state, entry_url)
                except Exception:
                    # A stale/foreign profile must not prevent a fresh login page.
                    driver.get(entry_url)
            else:
                driver.get(entry_url)
        else:
            driver.get(entry_url)
        return driver
    except Exception:
        close_driver(driver)
        raise


def perform_selenium_login(driver, username: str, password: str, entry_url: str) -> dict:
    return login_with_driver(driver, username, password, entry_url=entry_url)


def save_selenium_state(driver) -> dict:
    return _legacy_payload_from_selenium(export_browser_state(driver))


def close_selenium_session(driver):
    close_driver(driver)
