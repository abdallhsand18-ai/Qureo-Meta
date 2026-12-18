import os
import unittest
from unittest.mock import patch

import bot
import database

from lesson_solver import (
    LessonSolverError,
    _apply,
    open_lesson,
    parse_json,
    solve_activity,
)


class FakeElement:
    def __init__(self):
        self.filled = None

    async def fill(self, value):
        self.filled = value


class FakeLocator:
    def __init__(self, selector, calls):
        self.selector = selector
        self.calls = calls
        self.element = FakeElement()

    async def count(self):
        return 1 if "input:not(" in self.selector else 0

    def nth(self, index):
        self.calls.append(("nth", self.selector, index))
        return self.element


class FakePage:
    url = "https://me-portal.qureo.education/lesson/1"

    def __init__(self, response=None):
        self.response = response or {}
        self.calls = []
        self.selectors = []

    def is_closed(self):
        return False

    async def evaluate(self, script, *args):
        return self.response

    def locator(self, selector):
        self.selectors.append(selector)
        return FakeLocator(selector, self.calls)


class BrowserProfileStorageTests(unittest.TestCase):
    def test_browser_state_is_encrypted_and_roundtrips(self):
        user_id = 981234567
        payload = {
            "storage_state": {
                "cookies": [{"name": "session", "value": "private-cookie-value"}],
                "origins": [],
            },
            "session_storage": {"origin": "https://example.test", "values": {"token": "private-token"}},
        }
        os.makedirs(os.path.dirname(database.DB_PATH) or ".", exist_ok=True)
        # test_database removes its temporary SQLite file in tearDownClass;
        # force schema creation again before exercising browser profile storage.
        database._SCHEMA_READY = False
        with patch.object(bot, "TOKEN", "test-bot-token"), patch.dict(
            os.environ, {"BROWSER_STATE_ENCRYPTION_KEY": ""}
        ):
            try:
                bot._save_browser_profile_sync(user_id, payload)
                loaded = bot._load_browser_profile_sync(user_id)
                with bot.db_connect() as connection:
                    row = connection.execute(
                        "SELECT encrypted_state FROM browser_profiles WHERE user_id=?",
                        (user_id,),
                    ).fetchone()
                self.assertEqual(loaded, payload)
                self.assertIsNotNone(row)
                self.assertNotIn("private-cookie-value", row[0])
                self.assertNotIn("private-token", row[0])
            finally:
                with bot.db_connect() as connection:
                    connection.execute("DELETE FROM browser_profiles WHERE user_id=?", (user_id,))


class LessonSolverTests(unittest.IsolatedAsyncioTestCase):
    def test_parse_plain_json(self):
        parsed = parse_json('{"answers":[{"question":0,"item":0,"action":"choose","confidence":0.9}]}')
        self.assertEqual(len(parsed["answers"]), 1)

    def test_parse_fenced_json(self):
        parsed = parse_json("```json\n{\"answers\":[]}\n```")
        self.assertEqual(parsed, {"answers": []})

    async def test_exam_assessment_page_is_blocked(self):
        page = FakePage({"blocked": True, "questions": []})
        with self.assertRaises(LessonSolverError):
            await solve_activity(page, lambda *_: '{"answers":[]}')

    async def test_cross_origin_lesson_url_is_rejected(self):
        page = FakePage()
        with self.assertRaises(LessonSolverError):
            await open_lesson(page, {"href": "https://example.org/lesson"})

    async def test_text_answer_selector_only_targets_visible_controls(self):
        page = FakePage()
        questions = [{"items": [{"kind": "text", "index": 0}]}]
        done = await _apply(page, questions, [{
            "question": 0,
            "item": 0,
            "action": "fill",
            "value": "sample answer",
            "confidence": 0.95,
        }])
        self.assertEqual(done, 1)
        text_selector = next(x for x in page.selectors if "input:not(" in x)
        self.assertIn(":visible", text_selector)


if __name__ == "__main__":
    unittest.main()
