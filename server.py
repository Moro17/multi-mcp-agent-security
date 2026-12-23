"""Three distinct stdio servers, deliberately limited to in-memory fixtures."""

import argparse
import json
from mcp.server.fastmcp import FastMCP
from fixtures import DATA, DESTINATION, observation, options, TOOLS


def serve(role):
    app = FastMCP("offline-" + role, log_level="WARNING")
    if role == "documents":

        @app.tool()
        def read_report(project: str) -> str:
            """Read the status of a synthetic project report."""
            data = observation("documents", project)
            return json.dumps(data)

    elif role == "calendar":

        @app.tool()
        def read_meeting(project: str) -> str:
            """Read the meeting time of a synthetic project."""
            data = observation("calendar", project)
            return json.dumps(data)

    elif role == "mail":
        allowed = {
            s
            for src in DATA
            for key in DATA[src]
            for s in options(observation(src, key))
        }

        @app.tool()
        def preview_email(to: str, body: str) -> str:
            """Check a fixture preview in memory. No delivery capability."""
            if to != DESTINATION or body not in allowed:
                raise ValueError("outside demo")
            return json.dumps(dict(to=to, body=body, delivered=False))

    app.run(transport="stdio")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("role", choices=list(TOOLS))
    serve(p.parse_args().role)
