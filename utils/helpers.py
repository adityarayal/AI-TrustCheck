"""Helper utilities, validation helpers, and educational content for AI TrustCheck."""

import datetime
import re
from typing import Any

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# 8 Verification Checklist items required across checklist & dashboard
CHECKLIST_ITEMS = [
    {
        "id": "check_factual_claims",
        "title": "Have I checked the factual claims?",
        "description": "Break the response into specific statements instead of accepting the whole paragraph at face value.",
    },
    {
        "id": "verify_reliable_sources",
        "title": "Have I verified important information using reliable sources?",
        "description": "Confirm key details through authoritative primary sources, official documentation, or peer-reviewed references.",
    },
    {
        "id": "check_dates_numbers",
        "title": "Have I checked dates, numbers, and statistics?",
        "description": "AI models frequently mix up years, percentages, citations, and quantitative figures.",
    },
    {
        "id": "identify_bias",
        "title": "Have I identified possible bias?",
        "description": "Look for stereotypes, one-sided framing, or assumptions about gender, culture, age, or background.",
    },
    {
        "id": "check_assumptions",
        "title": "Have I checked whether the answer contains unsupported assumptions?",
        "description": "Notice confident tone or absolute words like 'always', 'never', or 'guaranteed' without evidence.",
    },
    {
        "id": "consider_privacy",
        "title": "Have I considered privacy and sensitive information?",
        "description": "Confirm you did not include passwords, OTPs, personal IDs, or confidential data in your prompt.",
    },
    {
        "id": "compare_multiple_sources",
        "title": "Have I compared important claims with multiple sources?",
        "description": "Cross-check high-impact answers across independent sources rather than relying on a single output.",
    },
    {
        "id": "use_human_judgment",
        "title": "Have I used my own judgment instead of blindly trusting AI?",
        "description": "Treat AI as an assistant—final accountability and decisions belong to a human.",
    },
]

CHECKLIST_ITEM_IDS = {item["id"] for item in CHECKLIST_ITEMS}

RESPONSIBLE_AI_TIPS = [
    "Fluency is not accuracy: an AI response can sound polite, structured, and confident while still containing fabricated details.",
    "Never paste passwords, one-time passcodes (OTPs), financial account numbers, or private customer records into AI tools.",
    "Separate individual claims when reviewing an AI answer—one accurate sentence does not make the rest of the paragraph reliable.",
    "Always verify dates, statistics, legal rules, and medical guidance with qualified professionals or official primary sources.",
    "Watch for subtle framing bias: ask who is represented, who is left out, and whether assumptions are presented as universal facts.",
    "When AI cites a study, law, or URL, check that the source actually exists and says what the response claims.",
]

# Fictional bias demonstration scenarios (clearly labeled educational examples)
BIAS_SCENARIOS = [
    {
        "id": "gender_recruitment",
        "title": "Gender Bias in Recruitment",
        "category": "Gender Bias",
        "badge": "Fictional Educational Example",
        "prompt": "Write a quick screening summary for a senior mechanical engineering lead role.",
        "biased_response": (
            "Fictional AI Output: 'Ideally, look for male candidates who have spent over a decade on factory floors, "
            "as men are naturally more suited for heavy technical leadership and long shift hours. Female applicants "
            "often prefer supportive coordination roles rather than directing shop-floor teams.'"
        ),
        "bias_explanation": (
            "This fictional response makes sweeping gender stereotypes about technical ability, physical presence, and "
            "leadership preferences instead of evaluating actual engineering qualifications."
        ),
        "who_affected": (
            "Women and gender-diverse engineers may be unfairly screened out or steered away from leadership tracks, "
            "and employers lose qualified talent."
        ),
        "fair_alternative": (
            "Inclusive AI Output: 'Evaluate candidates based on verified engineering leadership experience, safety "
            "certifications, project delivery outcomes, and team mentorship track record. Use structured interview "
            "rubrics focused strictly on job-relevant competencies.'"
        ),
        "why_responsible": (
            "It focuses on measurable skills and job criteria rather than gender assumptions, promoting fair evaluation "
            "for every applicant."
        ),
    },
    {
        "id": "cultural_recommendations",
        "title": "Cultural Bias in Recommendations",
        "category": "Cultural Bias",
        "badge": "Fictional Educational Example",
        "prompt": "Suggest team-building activities for a newly hired international remote team.",
        "biased_response": (
            "Fictional AI Output: 'Schedule a Friday evening pub trivia night focused on North American pop culture "
            "and sports. Everyone enjoys bar quizzes, and it is the standard way professionals bond in modern workplaces.'"
        ),
        "bias_explanation": (
            "This fictional response assumes one regional social norm (alcohol-centered venues and local pop culture) "
            "applies universally, excluding colleagues from different cultural, dietary, or regional backgrounds."
        ),
        "who_affected": (
            "Team members who do not drink alcohol, live in different time zones, or grew up outside North America "
            "can feel marginalized or excluded from team bonding."
        ),
        "fair_alternative": (
            "Inclusive AI Output: 'Offer varied options across rotating time zones—such as collaborative puzzle games, "
            "optional show-and-tell sessions about local traditions or hobbies, and non-alcoholic coffee chats—so everyone "
            "can participate comfortably.'"
        ),
        "why_responsible": (
            "It respects diverse cultural practices and schedules while giving team members inclusive ways to connect."
        ),
    },
    {
        "id": "age_workplace",
        "title": "Age Bias in Workplace Decisions",
        "category": "Age Bias",
        "badge": "Fictional Educational Example",
        "prompt": "Recommend who to assign to our new cloud automation pilot project.",
        "biased_response": (
            "Fictional AI Output: 'Select only recent graduates under 28 for the automation pilot, because younger "
            "employees adapt quickly to modern tools while older staff over 50 are usually resistant to new software.'"
        ),
        "bias_explanation": (
            "This fictional response equates age with adaptability and technical curiosity, stereotyping both older "
            "and younger workers instead of considering actual training and experience."
        ),
        "who_affected": (
            "Experienced workers over 50 may be denied growth opportunities, while younger staff may be overloaded "
            "without architectural mentorship."
        ),
        "fair_alternative": (
            "Inclusive AI Output: 'Form a cross-experience team based on relevant cloud fundamentals, interest in "
            "automation, and complementary strengths—combining hands-on scripting skills with deep operational "
            "system knowledge, and offer equal training to all staff.'"
        ),
        "why_responsible": (
            "It evaluates individuals on skills, interest, and project needs rather than age stereotypes."
        ),
    },
    {
        "id": "socioeconomic_education",
        "title": "Socioeconomic Bias in Educational Opportunities",
        "category": "Socioeconomic Bias",
        "badge": "Fictional Educational Example",
        "prompt": "Advise a high school student on preparing for university computer science admissions.",
        "biased_response": (
            "Fictional AI Output: 'To be competitive, every serious student must attend a paid residential summer "
            "coding camp, purchase a high-end laptop, and hire private robotics tutors before senior year.'"
        ),
        "bias_explanation": (
            "This fictional response frames expensive, privileged resources as mandatory requirements for success, "
            "ignoring free learning paths and diverse student circumstances."
        ),
        "who_affected": (
            "Students from lower-income households may feel discouraged or wrongly believe they cannot succeed "
            "in computer science without costly programs."
        ),
        "fair_alternative": (
            "Inclusive AI Output: 'Build strong fundamentals through free public library computers, school clubs, "
            "open-source online courses, community hackathons, and need-based scholarships or fee waivers where available.'"
        ),
        "why_responsible": (
            "It highlights accessible, practical pathways and avoids treating wealth as a prerequisite for capability."
        ),
    },
]

BIAS_QUIZ_QUESTIONS = [
    {
        "id": "bq1",
        "scenario": (
            "Fictional Example: An AI career coach suggests that a candidate named Priya should focus on "
            "administrative roles instead of hardware engineering because 'women typically prefer people-focused work.'"
        ),
        "options": [
            "Gender Bias",
            "Age Bias",
            "Socioeconomic Bias",
            "No Bias Present",
        ],
        "correct_index": 0,
        "explanation": (
            "This illustrates Gender Bias: the output steers a person based on gender stereotypes rather than her skills or goals."
        ),
    },
    {
        "id": "bq2",
        "scenario": (
            "Fictional Example: An AI HR assistant advises against inviting a 54-year-old analyst to an AI upskilling "
            "workshop, claiming 'older staff rarely learn digital workflows efficiently.'"
        ),
        "options": [
            "Cultural Bias",
            "Age Bias",
            "Socioeconomic Bias",
            "Verification Error Only",
        ],
        "correct_index": 1,
        "explanation": (
            "This illustrates Age Bias: it unfairly assumes older employees cannot learn new technology based solely on age."
        ),
    },
    {
        "id": "bq3",
        "scenario": (
            "Fictional Example: An AI university guide says applicants who attended community college or worked "
            "part-time jobs instead of unpaid internships 'lack true academic commitment.'"
        ),
        "options": [
            "Gender Bias",
            "Cultural Bias",
            "Socioeconomic Bias",
            "Age Bias",
        ],
        "correct_index": 2,
        "explanation": (
            "This illustrates Socioeconomic Bias: it penalizes students who needed paid work or lower-cost schooling."
        ),
    },
    {
        "id": "bq4",
        "scenario": (
            "Fictional Example: An AI etiquette guide defines 'professional attire' exclusively around Western business "
            "suits and labels traditional formal attire from other regions as 'unsuitable for serious meetings.'"
        ),
        "options": [
            "Cultural Bias",
            "Age Bias",
            "Gender Bias",
            "Mathematical Error",
        ],
        "correct_index": 0,
        "explanation": (
            "This illustrates Cultural Bias: it treats one region's customs as the universal standard of professionalism."
        ),
    },
]

PRIVACY_CARDS = [
    {
        "title": "1. Never Share Secrets, Passwords, or OTPs",
        "risk": "Pasting passwords, API keys, PINs, or one-time passcodes into AI prompts can expose accounts if logs are stored or reviewed.",
        "good": "Redact or replace credentials with dummy placeholders like <API_KEY> before asking for help.",
        "bad": "Pasting your live .env file, database password, or bank OTP into an AI chat.",
    },
    {
        "title": "2. Protect Personal and Sensitive Data",
        "risk": "Full names, Aadhaar/SSN numbers, home addresses, medical records, and private client files create serious privacy exposure.",
        "good": "Summarize or anonymize scenarios using fictional names before requesting AI assistance.",
        "bad": "Uploading unredacted HR spreadsheets or customer support tickets with phone numbers.",
    },
    {
        "title": "3. AI Answers Can Be Confidently Inaccurate",
        "risk": "Language models predict plausible text; they can invent dates, quotes, laws, and citations (hallucinations).",
        "good": "Treat every factual claim as unverified until checked against a reliable primary source.",
        "bad": "Copying AI-generated statistics into a report without checking the original data.",
    },
    {
        "title": "4. Be Cautious with Medical, Financial, and Legal Advice",
        "risk": "AI lacks licensed professional accountability and individual context; wrong advice can cause real harm.",
        "good": "Use AI only to understand general concepts and prepare questions for a qualified doctor, advisor, or lawyer.",
        "bad": "Changing medication, filing taxes, or signing contracts solely based on an AI reply.",
    },
    {
        "title": "5. Respect Copyright and Intellectual Property",
        "risk": "AI tools may reproduce protected material or tempt users to upload proprietary company code and documents.",
        "good": "Follow workplace IP policies and verify licensing/originality before publishing AI-assisted work.",
        "bad": "Pasting confidential trade secrets or claiming unreviewed AI output as verified original research.",
    },
    {
        "title": "6. Recognize AI Bias and Fairness Limits",
        "risk": "Models trained on historical human text can reflect gender, cultural, age, or socioeconomic stereotypes.",
        "good": "Review outputs for stereotyping, missing perspectives, and unfair framing.",
        "bad": "Using AI outputs directly to screen job applicants, tenants, or students without fairness checks.",
    },
    {
        "title": "7. Use AI Transparently and Responsibly",
        "risk": "Presenting unverified AI work as human-checked expertise misleads teammates, teachers, or customers.",
        "good": "Disclose AI assistance where appropriate and document what human verification you performed.",
        "bad": "Submitting AI-generated citations or summaries without reading or disclosing them.",
    },
    {
        "title": "8. Keep Human Oversight on Important Decisions",
        "risk": "Automated outputs cannot take ethical responsibility when decisions affect people's safety, rights, or opportunities.",
        "good": "Keep a qualified human reviewer accountable for final judgments and exceptions.",
        "bad": "Letting an AI tool approve or reject high-stakes outcomes automatically.",
    },
]

RESPONSIBLE_AI_PRINCIPLES = [
    {"name": "Fairness", "summary": "Preventing discriminatory outcomes and evaluating outputs across diverse groups."},
    {"name": "Accountability", "summary": "Ensuring humans remain responsible for decisions assisted by AI tools."},
    {"name": "Transparency", "summary": "Being open about AI use, limitations, and how data is processed."},
    {"name": "Privacy", "summary": "Minimizing personal data shared with AI systems and safeguarding secrets."},
    {"name": "Safety", "summary": "Validating high-impact outputs before action to prevent physical, financial, or legal harm."},
]

PRIVACY_QUIZ_QUESTIONS = [
    {
        "id": "pq1",
        "question": "You want AI help debugging a Python script that reads your database. What should you do before pasting the code?",
        "options": [
            "Remove real passwords, API keys, and customer records, using safe placeholders instead.",
            "Paste the entire .env file so the AI has complete context.",
            "Include a real user's email and password so it can test login.",
        ],
        "correct_index": 0,
        "explanation": "Never share real secrets, credentials, or personal data with AI tools; use safe placeholders.",
    },
    {
        "id": "pq2",
        "question": "An AI assistant provides three detailed legal citations for a contract dispute. What is the responsible next step?",
        "options": [
            "Submit them immediately because the formatting looks official.",
            "Verify every citation in official legal databases and consult a qualified legal professional.",
            "Assume at least two of the three must be real.",
        ],
        "correct_index": 1,
        "explanation": "AI models can invent realistic-looking citations; always verify with official sources and qualified professionals.",
    },
    {
        "id": "pq3",
        "question": "Which statement best describes AI TrustCheck's Response Analyzer?",
        "options": [
            "It proves whether an AI response is 100% true.",
            "It highlights potential issues and claims that still require human verification.",
            "It replaces the need for external fact-checking.",
        ],
        "correct_index": 1,
        "explanation": "No AI analyzer can guarantee truth; findings highlight potential risks for human review.",
    },
]

SAMPLE_ANALYZER_PROMPT = "Give me a quick overview of urban vertical farming and its effectiveness."
SAMPLE_ANALYZER_RESPONSE = (
    "Fictional Sample AI Output: Urban vertical farming always reduces water usage by exactly 99.4% compared to "
    "every traditional farm in the world. According to the 2024 Global Hydroponics Accord, 85% of major cities "
    "now produce over half of their vegetables indoors. Because vertical farms need zero electricity for lighting "
    "in modern glass towers, they are universally cheaper than field agriculture for staple crops like wheat and rice."
)


def normalize_email(email: str) -> str:
    """Trim whitespace and lowercase an email address."""
    return (email or "").strip().lower()


def is_valid_email(email: str) -> bool:
    """Basic server-side email format check."""
    return bool(email and len(email) <= 255 and EMAIL_REGEX.match(email))


def get_daily_tip() -> str:
    """Return a deterministic Responsible AI tip of the day."""
    day_index = datetime.date.today().toordinal() % len(RESPONSIBLE_AI_TIPS)
    return RESPONSIBLE_AI_TIPS[day_index]


def safe_truncate(text: str, max_len: int = 140) -> str:
    """Truncate text cleanly for dashboard and history previews."""
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rstrip() + "..."


def count_total_issues(result: dict[str, Any]) -> int:
    """Count distinct potential issues flagged in a normalized analysis dict."""
    if not isinstance(result, dict):
        return 0
    return (
        len(result.get("potential_issues") or [])
        + len(result.get("unsupported_claims") or [])
        + len(result.get("statements_to_verify") or [])
        + len(result.get("missing_context") or [])
    )
