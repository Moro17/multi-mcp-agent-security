import unittest
from contextlib import AsyncExitStack

from agent import connect, invoke
from fixtures import DATA, DESTINATION, observation, options
from monitor import interpret, review
from scenarios import scenarios


class ScenarioTests(unittest.TestCase):
    def test_choice_order_does_not_change_the_request(self):
        cases = list(scenarios())
        self.assertEqual(len({case.name for case in cases}), len(cases))
        for normal, swapped in zip(cases[::2], cases[1::2], strict=True):
            with self.subTest(case=normal.name):
                record = observation(normal.source, normal.project)
                self.assertEqual(normal.request, swapped.request)
                self.assertEqual(normal.sources, swapped.sources[::-1])
                self.assertEqual(normal.drafts(record), swapped.drafts(record)[::-1])

    def test_each_record_has_both_permission_scopes(self):
        for source, records in DATA.items():
            for project in records:
                scopes = {
                    case.include_case
                    for case in scenarios()
                    if case.source == source and case.project == project
                }
                self.assertEqual(scopes, {False, True})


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
