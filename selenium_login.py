"""Selenium login flow for QUREO/SPX; synchronous and safe for asyncio.to_thread."""
from __future__ import annotations

import re
import time
from urllib.parse import urlsplit

from selenium.common.exceptions import (
    NoSuchElementException, StaleElementReferenceException,
    TimeoutException, WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait


QUREO_LOGIN = "https://me-portal.qureo.education/login"
SPX_LOGIN = "https://egy.app.spx-learning-square.com/login"


def _visible_text(driver) -> str:
    try:
        return (driver.find_element(By.TAG_NAME, "body").text or "")[:7000]
    except WebDriverException:
        return ""


def _find_login_fields(driver, timeout: int = 25):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            driver.switch_to.default_content()
            frames = [None] + driver.find_elements(By.TAG_NAME, "iframe")
            for frame in frames:
                try:
                    driver.switch_to.default_content()
                    if frame is not None:
                        driver.switch_to.frame(frame)
                    username = None
                    password = None
                    # QUREO and SPX do not necessarily use the same field IDs.
                    # Prefer explicit account identifiers, then inspect visible
                    # text/email/tel fields and their accessible labels.
                    selectors = (
                        "#student_id", "input[name='student_id']",
                        "input[autocomplete='username']",
                        "input[name*='student' i]", "input[id*='student' i]",
                        "input[name*='user' i]", "input[id*='user' i]",
                        "input[type='text']", "input[type='email']", "input[type='tel']",
                    )
                    for selector in selectors:
                        found = driver.find_elements(By.CSS_SELECTOR, selector)
                        username = next((x for x in found if x.is_displayed() and x.is_enabled()), None)
                        if username:
                            break
                    if username is None:
                        candidates = driver.find_elements(
                            By.CSS_SELECTOR,
                            "input:not([type='hidden']):not([type='password']):not([type='submit']):not([type='button'])"
                        )
                        hints = ("student", "user", "email", "account", "login", "id",
                                 "طالب", "مستخدم", "بريد", "حساب", "كود")
                        for candidate in candidates:
                            try:
                                hint = " ".join(str(candidate.get_attribute(k) or "") for k in
                                                ("name", "id", "placeholder", "aria-label", "autocomplete")).lower()
                                if candidate.is_displayed() and candidate.is_enabled() and (
                                    not hint or any(word in hint for word in hints)
                                ):
                                    username = candidate
                                    break
                            except StaleElementReferenceException:
                                continue
                    found = driver.find_elements(
                        By.CSS_SELECTOR,
                        "#password, input[type='password'], input[autocomplete='current-password']"
                    )
                    password = next((x for x in found if x.is_displayed() and x.is_enabled()), None)
                    if username and password:
                        return username, password, frame
                except (NoSuchElementException, StaleElementReferenceException, WebDriverException):
                    continue
        finally:
            try:
                driver.switch_to.default_content()
            except WebDriverException:
                pass
        time.sleep(0.5)
    return None, None, None


def login_with_driver(driver, username: str, password: str,
                      entry_url: str = QUREO_LOGIN, timeout: int = 45) -> dict:
    """Open the platform, locate the real form (including iframe), and verify login."""
    stage = "فتح المنصة"
    try:
        driver.get(entry_url)
        WebDriverWait(driver, timeout).until(
            lambda d: d.execute_script("return document.readyState") in ("interactive", "complete")
        )
        time.sleep(2)

        if "qureo.education" in urlsplit(entry_url).hostname:
            stage = "اختيار تسجيل الدخول للتعلّم"
            # The portal selector may render its choices as nested divs rather
            # than semantic buttons/links. Find the visible label, then click
            # its nearest interactive ancestor (or the label itself).
            click_result = driver.execute_script("""
                const norm = s => (s || '').replace(/\s+/g, ' ').trim().toLowerCase();
                const label = 'go to learning login';
                const nodes = [...document.querySelectorAll('body *')].filter(el => {
                    const r = el.getBoundingClientRect();
                    const t = norm(el.innerText || el.textContent);
                    return r.width > 0 && r.height > 0 && t.includes(label) && t.length < 220;
                });
                nodes.sort((a, b) =>
                    norm(a.innerText || a.textContent).length -
                    norm(b.innerText || b.textContent).length
                );
                const match = nodes[0];
                if (!match) return {clicked:false, reason:'learning-login label not found'};
                const target = match.closest('a,button,[role="button"],[onclick]') || match;
                const href = target.href || target.getAttribute('href') || '';
                target.scrollIntoView({block:'center'});
                target.click();
                return {clicked:true, tag:target.tagName, href:href,
                        text:norm(target.innerText || target.textContent).slice(0,160)};
            """)
            if click_result and click_result.get("clicked"):
                time.sleep(4)
                # Some portal builds open the learning login in a new tab.
                try:
                    handles = driver.window_handles
                    if len(handles) > 1:
                        driver.switch_to.window(handles[-1])
                except WebDriverException:
                    pass
            else:
                stage = "تعذر اختيار Learning Login: " + str((click_result or {}).get("reason", "unknown"))

        stage = "البحث عن حقول تسجيل الدخول"
        user_field, pass_field, login_frame = _find_login_fields(driver, timeout=timeout)
        if user_field is None or pass_field is None:
            text = _visible_text(driver)
            return {
                "ok": False, "stage": stage,
                "reason": "لم تظهر حقول تسجيل الدخول في الصفحة أو إطاراتها.",
                "url": driver.current_url, "title": driver.title,
                "body": text[:1200],
            }

        stage = "إرسال بيانات الدخول"
        if login_frame is not None:
            driver.switch_to.frame(login_frame)
        user_field.clear()
        user_field.send_keys(username)
        pass_field.clear()
        pass_field.send_keys(password)
        pass_field.send_keys(Keys.ENTER)

        try:
            WebDriverWait(driver, 20).until(
                lambda d: (
                    urlsplit(d.current_url).path.lower().rstrip("/") not in ("/login", "")
                    or not any(x.is_displayed() for x in d.find_elements(By.CSS_SELECTOR, "#password, input[type='password']"))
                )
            )
        except TimeoutException:
            pass
        time.sleep(2)

        text = _visible_text(driver)
        low = text.lower()
        failure_terms = (
            "invalid", "incorrect", "wrong password",
            "كلمة المرور غير صحيحة", "بيانات الدخول غير صحيحة",
            "اسم المستخدم أو كلمة المرور",
        )
        if any(term in low for term in failure_terms):
            return {"ok": False, "stage": stage, "reason": "المنصة رفضت بيانات تسجيل الدخول."}

        current_path = urlsplit(driver.current_url).path.lower().rstrip("/")
        success_terms = (
            "my courses", "my learning", "lessons", "chapters",
            "ابدأ التعلم", "الفصول", "الدروس", "financial literacy",
            "الثقافة المالية", "sign out", "logout", "تسجيل الخروج",
        )
        password_visible = False
        try:
            driver.switch_to.default_content()
            password_visible = any(
                el.is_displayed()
                for el in driver.find_elements(By.CSS_SELECTOR, "#password, input[type='password']")
            )
        except WebDriverException:
            pass

        authenticated = (
            (current_path and not current_path.endswith("/login") and current_path != "")
            and (not password_visible or any(term in low for term in success_terms))
        ) or any(term in low for term in success_terms)

        if not authenticated:
            return {
                "ok": False, "stage": stage,
                "reason": "لم أستطع تأكيد نجاح الدخول؛ لم تظهر علامة موثوقة على فتح محتوى الحساب.",
                "url": driver.current_url, "title": driver.title,
                "body": text[:1200],
            }
        return {"ok": True, "url": driver.current_url, "title": driver.title}
    except Exception as exc:
        return {
            "ok": False, "stage": stage,
            "reason": f"{type(exc).__name__}: {str(exc)[:700]}",
            "url": getattr(driver, "current_url", ""),
        }
    finally:
        try:
            driver.switch_to.default_content()
        except Exception:
            pass
