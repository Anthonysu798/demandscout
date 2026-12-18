"""Fake sources for tool/server/CLI tests."""

from demandscout.models import Capability
from demandscout.registry import Source

ALL = frozenset(Capability)


class FakeForum(Source):
    name = "fakeforum"
    title = "Fake forum"
    homepage = "https://forum.test"
    capabilities = ALL

    def _it(self, title, n, snippet=None, **kw):
        return self.item(title=title, url=f"https://forum.test/{self.name}/{n}", snippet=snippet, **kw)

    async def trending(self, topic, window, limit):
        return [self._it(f"Hot thing {i}", i) for i in range(limit)]

    async def search(self, query, limit):
        return [self._it(f"{query} discussion {i}", f"s{query}{i}") for i in range(min(limit, 3))]

    async def pain(self, topic, limit):
        return [
            self._it("Invoices", "p1", "I wish there was a simple invoicing app"),
            self._it("Release notes", "p2", "We shipped dark mode today"),
            self._it("Help", "p3", "Is there an app that sends rent receipts and invoicing reminders?"),
        ]

    async def competitors(self, idea, limit):
        return [self._it(f"Rival {i}", f"c{i}", f"An app for {idea}", extra={"price": "$5"})
                for i in range(2)]

    async def communities(self, idea, limit):
        return [self._it("r/landlord", "r1", engagement={"votes": 5})]


class FakeDown(Source):
    name = "fakedown"
    title = "Fake down"
    homepage = "https://down.test"
    capabilities = ALL

    async def trending(self, topic, window, limit):
        raise ConnectionError("no network")

    search = pain = competitors = communities = trending

    async def health(self):
        raise ConnectionError("no network")


class FakeKeyed(Source):
    name = "fakekeyed"
    title = "Fake keyed"
    homepage = "https://keyed.test"
    capabilities = frozenset({Capability.SEARCH})
    setup_hint = "Set FAKE_KEY"

    def configured(self):
        return False
