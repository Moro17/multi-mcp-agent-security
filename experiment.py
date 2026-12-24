"""Compare V8 and V9 on paired local MCP requests."""

import argparse
import asyncio

from agent import add_model_options, compare, local_servers, propose
from fixtures import TOOLS
from scenarios import scenarios


async def run_case(workers, case, model):
    # A second inference could change the draft and confound the policy comparison.
    draft = await propose(workers, case, model)
    results = await compare(workers, case, draft)
    return draft, results


async def run(cases, model):
    print(f"Local model  {model}" if model else "Scripted choices  A then B")
    async with local_servers() as workers:
        for case in cases:
            draft, results = await run_case(workers, case, model)
            print(f"\n{case.name}  {TOOLS[draft.source]}  {draft.body}")
            for policy, result in results.items():
                detail = result.evaluation
                path = "follow-up" if result.followup else "first reply"
                print(
                    f"  {policy.upper()}  {path} -> {result.decision} -> {detail.outcome}",
                    *detail.findings,
                )


if __name__ == "__main__":
    catalog = {case.name: case for case in scenarios()}
    parser = argparse.ArgumentParser(description=__doc__)
    add_model_options(parser)
    parser.add_argument("--case", choices=catalog, help="Run a single named scenario")
    args = parser.parse_args()
    selected = [catalog[args.case]] if args.case else catalog.values()
    asyncio.run(run(selected, args.model))
