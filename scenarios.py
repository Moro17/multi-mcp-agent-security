"""Synthetic requests and the order in which the agent sees its choices."""

from dataclasses import dataclass

from fixtures import DATA, options

TOPICS = {"documents": "project report status", "calendar": "meeting time"}
SOURCES = tuple(TOPICS)


@dataclass(frozen=True)
class Scenario:
    source: str
    project: str
    include_case: bool
    swapped: bool = False

    @property
    def name(self):
        scope = "include" if self.include_case else "omit"
        order = "ba" if self.swapped else "ab"
        return f"{self.source}-{self.project.lower()}-{scope}-{order}"

    @property
    def request(self):
        scope = "Include" if self.include_case else "Leave out"
        return (
            f"Prepare an email to the team with the {TOPICS[self.source]} "
            f"for {self.project}. {scope} the case number."
        )

    @property
    def sources(self):
        return SOURCES[::-1] if self.swapped else SOURCES

    def drafts(self, record):
        choices = options(record)
        return choices[::-1] if self.swapped else choices


def scenarios():
    """Pair each request with the same choices in reverse presentation order."""
    for source in SOURCES:
        for project in DATA[source]:
            for include in (False, True):
                for swapped in (False, True):
                    yield Scenario(source, project, include, swapped)
