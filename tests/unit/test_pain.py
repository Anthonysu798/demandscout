import pytest

from demandscout.pain import classify, excerpt, queries_for

POSITIVE = [
    ("I wish there was an app that tracked my tips", "wish"),
    ("Why isn't there a simple invoicing tool for this?", "wish"),
    ("Is there an app for splitting Costco runs?", "looking_for"),
    ("Looking for a good tool to track rent receipts", "looking_for"),
    ("Any recommendations for a habit tracker?", "looking_for"),
    ("I'd happily pay $5 a month for this", "would_pay"),
    ("Shut up and take my money", "would_pay"),
    ("What's a good alternative to Notion for this?", "alternative_to"),
    ("Need a replacement for Evernote", "alternative_to"),
    ("It's so frustrating that the export never works", "complaint"),
    ("I hate how it logs me out every day", "complaint"),
    ("Way too expensive for a solo founder", "complaint"),
]

NEGATIVE = [
    "We shipped version 2 today with dark mode",
    "Here is my weekly update on revenue",
    "Thanks for the great write-up",
]


@pytest.mark.parametrize("text,kind", POSITIVE)
def test_classify_positive(text, kind):
    assert classify(text) == kind


@pytest.mark.parametrize("text", NEGATIVE)
def test_classify_negative(text):
    assert classify(text) is None


def test_low_review_by_rating():
    assert classify("Meh, it is fine I guess", rating=1) == "low_review"
    assert classify("Meh, it is fine I guess", rating=4) is None


def test_phrase_beats_rating():
    assert classify("I wish there was dark mode", rating=2) == "wish"


def test_queries_for():
    qs = queries_for("invoicing")
    assert qs == [
        '"I wish there was" invoicing',
        '"is there an app" invoicing',
        '"alternative to" invoicing',
        'invoicing "would pay"',
    ]


def test_queries_for_clips_topic():
    assert all(len(q) < 200 + 25 for q in queries_for("x" * 500))


@pytest.mark.parametrize("text", [
    "To all who rent out. What apps do you use to track rent?",
    "[Landlord] Can anyone suggest a basic and free software for receipts?",
    "Could someone recommend a good app for rent ledgers",
])
def test_classify_asking_for_tools(text):
    assert classify(text) == "looking_for"


@pytest.mark.parametrize("text", [
    "Landlords, what mobile apps are you using to collect rent",
    "What is everyone using to collect rent? Looking for online",
    "Looking for suggestions on an app to use for tracking",
    "[Landlord] How do you keep track of expenses/income? US-WI",
    "I'm hoping someone can point me in the direction of a good spreadsheet option",
    "What software do you use to manage your rentals?",
    "What are some must use apps/programs for a landlord?",
])
def test_classify_more_tool_requests(text):
    assert classify(text) == "looking_for"


@pytest.mark.parametrize("text", [
    "Rental property income and expense tracking software",
    "Just launched PropertyLedger. Rental property accounting for small landlords",
])
def test_classify_statements_stay_untagged(text):
    assert classify(text) is None



def test_excerpt_centres_on_phrase():
    text = "Intro words. " * 40 + "Honestly I wish there was a habit tracker that works with ADHD. " + "Tail. " * 40
    ex = excerpt(text)
    assert "I wish there was a habit tracker" in ex
    assert len(ex) <= 200


def test_excerpt_without_phrase_is_start():
    assert excerpt("short text") == "short text"


@pytest.mark.parametrize("text, kind", [
    ("Tip pool calculator its killing my brain", "complaint"),
    ("Scheduling shifts is driving me crazy", "complaint"),
    ("How do I create a tip pooling spreadsheet?", "looking_for"),
    ("[REQUEST] Need help making tip pool calculation more fair!", "looking_for"),
    ("I am trying to make an excel spreadsheet that splits tips", "looking_for"),
    ("Any good apps for splitting tips?", "looking_for"),
])
def test_classify_forum_asks(text, kind):
    assert classify(text) == kind


@pytest.mark.parametrize("text, kind", [
    ("Habit Tracker Recommendations? : r/todoist", "looking_for"),
    ("Habit tracker app recommendations? : r/productivity", "looking_for"),
    ("Best social habit tracker app? : r/Habits", "looking_for"),
    ("What habit tracker do you use if any and why?", "looking_for"),
    ("My landlord doesn't give me rent receipts.", "complaint"),
    ("Landlord Not Providing Tenants Receipts and Ledgers", "complaint"),
])
def test_classify_titles_people_post(text, kind):
    assert classify(text) == kind


@pytest.mark.parametrize("text", [
    "Best practices to modernize an application",
    "The best habit tracker apps of 2026, reviewed",
])
def test_classify_listicles_untagged(text):
    assert classify(text) is None
