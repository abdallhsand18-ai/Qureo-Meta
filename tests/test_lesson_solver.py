import unittest

from lesson_solver import (
    LessonSolverError,
    _apply,
    discover_lessons,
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


class LessonSolverTests(unittest.IsolatedAsyncioTestCase):
    def test_parse_plain_json(self):
        parsed = parse_json('{"answers":[{"question":0,"item":0,"action":"choose","confidence":0.9}]}')
        self.assertEqual(len(parsed["answers"]), 1)

    def test_parse_fenced_json(self):
        parsed = parse_json('\\x60\\x60\\x60json\\n{"answers":[]}\\n\\x60\\x60\\x60')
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
