"""Unit tests for the internship classifier and scam/spam quality gate."""

from src.extractors.quality_filter import vet_internship


def test_accepts_legitimate_software_intern():
    res = vet_internship(
        title="Software Engineering Intern (Summer 2026)",
        company="Stripe",
        description="Join our payments team as an intern building APIs in Python and Go.",
        application_url="https://boards.greenhouse.io/stripe/jobs/12345",
        employment_type="Internship",
    )
    assert res.keep is True
    assert res.quality_status == "Verified"


def test_accepts_product_manager_intern():
    res = vet_internship(
        title="Product Manager Intern",
        company="Notion",
        description="Work closely with engineering and design teams.",
        application_url="https://jobs.ashbyhq.com/notion/abc",
    )
    assert res.keep is True


def test_rejects_senior_full_time_role_mentioning_interns():
    res = vet_internship(
        title="Senior Backend Engineer",
        company="Acme Corp",
        description="You will mentor interns and lead architecture decisions.",
        application_url="https://example.com/jobs/999",
    )
    assert res.keep is False
    assert res.reject_category == "non_intern"


def test_rejects_plain_manager_role():
    res = vet_internship(
        title="Engineering Manager",
        company="Acme Corp",
        description="Manage a team of 8 engineers and 2 interns.",
        application_url="https://example.com/jobs/888",
    )
    assert res.keep is False
    assert res.reject_category == "non_intern"


def test_rejects_registration_fee_scam():
    res = vet_internship(
        title="Web Developer Intern",
        company="QuickTech Solutions",
        description="Guaranteed placement! A refundable registration fee of Rs. 999 is required to start.",
        application_url="https://example.com/apply",
    )
    assert res.keep is False
    assert res.reject_category == "scam"


def test_rejects_whatsapp_only_scam_url():
    res = vet_internship(
        title="Python Intern",
        company="FastHire",
        description="Apply immediately",
        application_url="https://wa.me/919876543210",
    )
    assert res.keep is False
    assert res.reject_category == "scam"


def test_rejects_mlm_or_daily_earn_scam():
    res = vet_internship(
        title="Digital Marketing Intern",
        company="EasyMoney",
        description="Earn ₹5,000 daily with network marketing and zero interview!",
        application_url="https://example.com/apply",
    )
    assert res.keep is False
    assert res.reject_category == "scam"


def test_flags_google_form_for_review():
    res = vet_internship(
        title="AI/ML Intern",
        company="Campus Lab",
        description="Research internship on NLP and PyTorch.",
        application_url="https://forms.gle/abcdef123",
    )
    assert res.keep is True
    assert res.quality_status == "Review"
    assert "forms.gle" in res.quality_notes


def test_rejects_multi_year_exp_when_title_ambiguous():
    res = vet_internship(
        title="Software Trainee",
        company="BigCorp",
        description="Minimum 5+ years of professional experience required.",
        application_url="https://example.com/jobs/55",
    )
    assert res.keep is False
    assert res.reject_category == "non_intern"
