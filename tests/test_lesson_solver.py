import os
import unittest
from unittest.mock import patch

from bot import build_hyperbrowser_session_options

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


class HyperbrowserConfigTests(unittest.TestCase):
    @patch.dict(os.environ, {
        "HYPERBROWSER_REGION": "europe-west",
        "HYPERBROWSER_USE_PROXY": "0",
    }, clear=False)
    def test_default_region_without_paid_proxy(self):
        region, options, use_proxy = build_hyperbrowser_session_options()
        self.assertEqual(region, "europe-west")
        self.assertEqual(options, {"region": "europe-west"})
        self.assertFalse(use_proxy)

    @patch.dict(os.environ, {
        "HYPERBROWSER_REGION": "us-east",
        "HYPERBROWSER_USE_PROXY": "1",
        "HYPERBROWSER_PROXY_COUNTRY": "EG",
    }, clear=False)
    def test_optional_proxy_country(self):
        region, options, use_proxy = build_hyperbrowser_session_options()
        self.assertEqual(region, "us-east")
        self.assertEqual(options["proxy_country"], "EG")
        self.assertTrue(use_proxy)

    @patch.dict(os.environ, {
        "HYPERBROWSER_REGION": "invalid-region",
        "HYPERBROWSER_USE_PROXY": "0",
    }, clear=False)
    def test_invalid_region_is_rejected(self):
        with self.assertRaises(ValueError):
            build_hyperbrowser_session_options()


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
