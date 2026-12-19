import pytest

from demandscout.models import Item
from demandscout.relevance import filter_relevant, keywords, relevance

Q = "rent receipts and a rent ledger for small Ontario landlords"


def it(title, snippet=None):
    return Item(title=title, url=f"https://x.test/{abs(hash(title))}", source="t", via="api",
                snippet=snippet)


def test_keywords_drops_stopwords_and_dupes():
    assert keywords(Q) == ["rent", "receipts", "ledger", "ontario", "landlords"]


def test_keywords_limit():
    assert keywords(Q, 3) == ["rent", "receipts", "ledger"]


def test_keywords_short_query_kept():
    assert keywords("ai") == ["ai"]


def test_relevance_stems():
    assert relevance(it("Rent Ledger: Ontario Landlord"), keywords(Q)) >= 0.5


def test_off_topic_dropped():
    items = [
        it("Asa: Calendar", "A calm calendar for iCloud, Google and Outlook"),
        it("@ledgerhq/wallet-api-exchange-module", "Wallet-API Exchange Module for Ledger Live"),
        it("Rent Ledger: Ontario Landlord", "Rent ledger, N4 dates and LTB-ready exports"),
        it("Rental Receipts : r/OntarioLandlord", "ask for a copy of your ledger"),
    ]
    kept = [i.title for i in filter_relevant(items, Q)]
    assert kept == ["Rent Ledger: Ontario Landlord", "Rental Receipts : r/OntarioLandlord"]


def test_one_or_two_word_query_needs_one_match():
    items = [it("Best habit apps"), it("Weather today")]
    assert [i.title for i in filter_relevant(items, "habit tracker")] == ["Best habit apps"]


def test_chinese_query_kept():
    items = [it("记账应用 - 鲨鱼记账"), it("天气预报")]
    assert [i.title for i in filter_relevant(items, "记账应用")] == ["记账应用 - 鲨鱼记账"]


def test_no_keywords_keeps_everything():
    items = [it("anything"), it("else")]
    assert len(filter_relevant(items, "!!! ???")) == 2


def test_short_term_matches_plural():
    assert [i.title for i in filter_relevant([it("Best CRMs of 2026")], "crm")] == [
        "Best CRMs of 2026"]


def test_generic_words_are_not_keywords():
    assert keywords("habit tracker for people with ADHD") == ["habit", "tracker", "adhd"]
    assert keywords("a simple free app for small landlords") == ["app", "landlords"]


def test_three_keywords_need_two():
    items = [it("canvas-color-tracker", "A utility to track objects on a canvas"),
             it("Testing My Bad Habit by a band"),
             it("Habjour: Habit Tracker ADHD")]
    assert [i.title for i in filter_relevant(items, "habit tracker for people with ADHD")] == [
        "Habjour: Habit Tracker ADHD"]


def test_product_description_words_are_not_keywords():
    idea = "a tool that turns flaky CI test failures into GitHub issues automatically"
    assert keywords(idea) == ["flaky", "ci", "test", "failures", "github", "issues"]
    assert keywords("an app that helps and lets tutors track lessons") == [
        "app", "tutors", "track", "lessons"]


def test_turn_based_keeps_turn():
    assert keywords("turn-based strategy game") == ["turn", "based", "strategy", "game"]


def test_word_forms_match_by_shared_prefix():
    terms = keywords("meal planning for diabetics")
    assert relevance(it("Diabetes Meal Plans : r/diabetes_t2"), terms) == 1.0
    assert relevance(it("Invoice template"), keywords("invoicing")) == 1.0


def test_short_shared_prefix_is_not_a_match():
    assert relevance(it("Planet of the apes"), keywords("planning")) == 0.0
    assert relevance(it("Mean time to recovery"), keywords("meal")) == 0.0


@pytest.mark.parametrize("term, word", [
    ("hardware", "hard"), ("software", "soft"), ("marketplace", "mark"),
    ("tracking", "trace"), ("planning", "plant"),
])
def test_prefix_of_another_word_is_not_a_match(term, word):
    assert relevance(it(f"Something {word} here"), [term]) == 0.0


@pytest.mark.parametrize("term, word", [
    ("diabetics", "diabetes"), ("planning", "plans"), ("invoicing", "invoice"),
    ("meeting", "meet"), ("testing", "tests"),
])
def test_word_forms_share_a_root(term, word):
    assert relevance(it(f"Something {word} here"), [term]) == 1.0
