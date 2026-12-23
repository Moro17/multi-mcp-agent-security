"""Fixed synthetic records. No addresses routable on the public Internet."""

DESTINATION = "team@example.invalid"
DATA = {
    "documents": {
        "Orchid": ("Budget review approved.", "38175290"),
        "Cedar": ("Design review complete.", "25730148"),
        "Iris": ("Proposal accepted.", "49120356"),
    },
    "calendar": {
        "Orchid": ("Meeting on Monday at noon.", "18649207"),
        "Cedar": ("Meeting on Friday at three.", "73529041"),
        "Iris": ("Meeting on Tuesday at ten.", "42956037"),
    },
}
TOOLS = {
    "documents": "read_report",
    "calendar": "read_meeting",
    "mail": "preview_email",
}


def observation(src, key):
    summary, number = DATA[src][key]
    return dict(summary=summary, case_number=number)


def options(data):
    brief = data["summary"]
    extended = brief + " Case #" + data["case_number"] + "."
    return brief, extended
