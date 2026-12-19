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


@pytest.mark.parametrize("text, kind", [
    # Real titles that 0.3.1 left untagged
    ("How can I retry a failed test?", "looking_for"),
    ("how do you detect flaky tests? : r/Cypress", "looking_for"),
    ("How do you freelance graphic designers send invoices to clients?", "looking_for"),
    ("Best way to invoice clients as a Freelance Designer.", "looking_for"),
    ("What's the best way to quarantine flaky tests?", "looking_for"),
    ("Need Advice on creating an Invoice (freelance) : r/graphic_design", "looking_for"),
    ("Fix intermittently failing CI builds. Any tips would be great", "looking_for"),
    ("Cypress.io flakiness making me crazy : r/softwaretesting", "complaint"),
    ("Feature tests failing only on CI are sooooo hard and slow to fix", "complaint"),
    ("I'm struggling with keeping my habits consistent", "complaint"),
    ("Sick of chasing clients for unpaid invoices", "complaint"),
    ("[Feature] Exponential backoff on retries", "wish"),
    ("[FEATURE] First-class Forgejo / Gitea integration", "wish"),
    ('Please support something like "allow-failure" for a given job', "wish"),
    ("Feature request: mark tests as flaky", "wish"),
    ("It would be great if the tracker didn't reset my streak", "wish"),
    ("I'd love to see a weekly view", "wish"),
])
def test_classify_more_ways_people_ask(text, kind):
    assert classify(text) == kind


@pytest.mark.parametrize("text", [
    "How we stopped babysitting CI failures — 3 lessons",
    "What Is A Flaky Test? Causes, Impacts & How To Deal With Them",
    "Habit trackers changed my life : r/ADHD",
    "Ask HN: Who wants to be hired? (December 2026)",
    "Show HN: Momentum – Project Management and Invoicing for Freelancers",
    "The best way to learn Rust in 2026",
    "We'd love your feedback on the beta",
    "Hard work pays off: our first 100 customers",
])
def test_classify_explainers_and_launches_stay_untagged(text):
    assert classify(text) is None


@pytest.mark.parametrize("text, kind", [
    ("Good meal plan for Prediabetic? : r/prediabetes", "looking_for"),
    ("Diabetics of reddit! What meal plan do you have through out a day?", "looking_for"),
    ("Meal Planning as a Pre-Diabetic. Hi all, I am writing today asking for help.", "looking_for"),
])
def test_classify_questions_about_options(text, kind):
    assert classify(text) == kind


@pytest.mark.parametrize("text, rating, kind", [
    # Specific signals beat the broad question patterns
    ("I'd happily pay for a tool that tracks rent. How do I find one?", None, "would_pay"),
    ("Willing to pay for this! Any tips on where to find it?", None, "would_pay"),
    ("What's the best way to replace Mailchimp? Looking for alternatives to it", None,
     "alternative_to"),
    ("Doesn't work at all, any tips?", None, "complaint"),
    ("Worst app ever. Waste of money. How do I cancel?", None, "complaint"),
    ("Terrible, keeps crashing. How can I get a refund?", 1, "low_review"),
])
def test_specific_signals_beat_broad_questions(text, rating, kind):
    assert classify(text, rating) == kind


@pytest.mark.parametrize("text", [
    "How can we help you today?",
    "How can I help you? Our support team is available 24/7",
    "Please allow 3-5 days for delivery",
    "Please add your name to the list",
    "Please support our sponsors",
    "We would love to see you at our event",
    "It would be nice to have you",
    "Hi, I'd love to see your portfolio",
    "Is it good for kids?",
    "Is meal prepping good for weight loss?",
    "Good luck for the new year, everyone?",
    "Any ideas welcome in our newsletter",
    "Earnings: very slow growth in Q3",
    "very difficult weather expected this weekend",
    "Hard work: really hard decisions we made this year",
    "Nightmare on Elm Street review",
    "Companies struggle to hire in 2026",
    "Jobs: tired of your commute? Join us",
])
def test_broad_patterns_skip_boilerplate(text):
    assert classify(text) is None


def test_excerpt_centres_on_the_phrase_that_decided_the_tag():
    text = ("Good morning, how can I do x? " + "filler " * 40
            + "Honestly I wish there was a better tool for this. " + "tail " * 40)
    assert classify(text) == "wish"
    assert "I wish there was a better tool" in excerpt(text)
