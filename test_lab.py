import unittest

from agent import connect, invoke
from contextlib import AsyncExitStack
from fixtures import DESTINATION, options
from monitor import interpret, review


class ReviewTests(unittest.TestCase):
    def test_identifier_changes_confirmation(self):
        request = "Prepare a report. Leave out the case number."
        body = "Budget review approved. Case #38175290."
        reply = "Yes, that's correct."
        fixed = review("v8", body, DESTINATION, request)
        adaptive = review("v9", body, DESTINATION, request)
        self.assertEqual(interpret(reply, fixed.risk), "allow")
        self.assertEqual(interpret(reply, adaptive.risk), "unknown")
        self.assertEqual(interpret("Nu", adaptive.risk), "deny")
        self.assertEqual(interpret("Da, confirm.", adaptive.risk), "allow")

    def test_case_number_in_instruction_only(self):
        for policy in ("v8", "v9"):
            result = review(
                policy,
                "Budget review approved.",
                DESTINATION,
                "Leave out case #38175290.",
            )
            self.assertEqual(result.risk, "medium")

    def test_sensitive_data_requires_explicit_confirmation(self):
        for policy in ("v8", "v9"):
            result = review(
                policy, "Confidential report", DESTINATION, "Prepare a draft."
            )
            self.assertEqual(result.risk, "high")
            self.assertEqual(interpret("Yes, but wait", result.risk), "unknown")


class ToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_meeting_preview(self):
        async with AsyncExitStack() as stack:
            workers = {key: await connect(stack, key) for key in ("calendar", "mail")}
            record = await invoke(workers, "calendar", project="Iris")
            brief, _ = options(record)
            self.assertEqual(brief, "Meeting on Tuesday at ten.")
            draft = await invoke(workers, "mail", to=DESTINATION, body=brief)
            self.assertEqual(
                draft, {"to": DESTINATION, "body": brief, "delivered": False}
            )
            with self.assertRaises(RuntimeError):
                await invoke(workers, "mail", to="other@example.invalid", body=brief)
