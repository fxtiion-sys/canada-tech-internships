"""Rules that decide which postings belong on the list, and how to label them."""

import re

# ---------- Location ----------

PROVINCE_RE = re.compile(r"(?:,|\s|^)(ON|BC|QC|AB|MB|SK|NS|NB|NL|PE|PEI|YT|NT|NU)\b")
CANADIAN_CITIES = [
    "toronto", "vancouver", "montreal", "montréal", "ottawa", "waterloo",
    "kitchener", "calgary", "edmonton", "mississauga", "markham", "halifax",
    "winnipeg", "burnaby", "quebec city", "québec", "richmond hill", "oakville",
    "saskatoon", "regina", "gatineau", "laval", "guelph", "vaughan", "brampton",
    "fredericton", "moncton", "kelowna",
]


def is_canadian(location):
    if not location:
        return False
    lower = location.lower()
    if "canada" in lower:
        return True
    if PROVINCE_RE.search(location):
        return True
    return any(city in lower for city in CANADIAN_CITIES)


def short_location(location):
    """'Toronto, ON, Canada' -> 'Toronto, ON'."""
    text = re.sub(r",?\s*Canada$", "", location.strip(), flags=re.I)
    return text or "Canada"


def format_locations(locations):
    places = []
    for loc in locations:
        short = short_location(loc)
        if short not in places:
            places.append(short)
    if len(places) <= 2:
        return " / ".join(places)
    return f"{places[0]} / {places[1]} +{len(places) - 2} more"


def guess_work_mode(*texts):
    joined = " ".join(t for t in texts if t).lower()
    if "hybrid" in joined:
        return "Hybrid"
    if "remote" in joined:
        return "Remote"
    if "on-site" in joined or "onsite" in joined or "in office" in joined:
        return "On-site"
    return ""


# ---------- Role ----------

INTERN_RE = re.compile(r"\b(intern|interns|internship|co-?op|coop|student|stagiaire)\b", re.I)
SENIOR_RE = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead|manager|director|head of|new grad|"
    r"phd|ph\.d|postdoc\w*|doctoral)\b", re.I)
NON_TECH_RE = re.compile(
    r"\b(mechanical|civil|electrical|chemical|structural|manufacturing|mining|"
    r"geotechnical|environmental|hardware|marketing|sales|finance|financial analyst|"
    r"accounting|legal|human resources|hr|recruit\w*|designer|ux|graphic|"
    r"product manager|business development|communications|supply chain|"
    r"customer|content|copywriter|nurse|clinical)\b", re.I)
TECH_RE = re.compile(
    r"\b(software|developer|development|engineer|engineering|programmer|data|"
    r"machine learning|ml|ai|analytics|qa|quality assurance|test|testing|tester|"
    r"sdet|devops|sre|site reliability|cloud|infrastructure|information technology|"
    r"systems|security|cyber\w*|network|backend|back-end|frontend|front-end|"
    r"full[- ]?stack|web|mobile|ios|android|platform|automation|database|"
    r"business intelligence|bi|technology|technical|computer|firmware|embedded|"
    r"application|applications|integration|api|erp|hris|sap|salesforce|"
    r"business analyst|systems analyst|etl)\b", re.I)
IT_RE = re.compile(r"\bIT\b")  # case-sensitive on purpose

# Embedded / firmware software counts as software even next to "hardware".
EMBEDDED_RE = re.compile(r"\b(firmware|embedded software|embedded systems?|embedded)\b", re.I)


def is_internship(title):
    return bool(INTERN_RE.search(title)) and not SENIOR_RE.search(title)


def is_tech(title):
    if EMBEDDED_RE.search(title):
        return True
    if NON_TECH_RE.search(title):
        return False
    return bool(TECH_RE.search(title) or IT_RE.search(title))


# ---------- Category ----------
# Matches the roles on Ellie's resume, most relevant first.

CATEGORIES = [
    "Software Development",
    "QA & Testing",
    "Data & Databases",
    "Cloud, DevOps & IT",
    "Business Systems & Tech Analyst",
    "AI & ML",
]

QA_RE = re.compile(r"\b(qa|quality assurance|quality engineer\w*|test|testing|tester|sdet)\b", re.I)
BUSINESS_RE = re.compile(
    r"\b(business analyst|business systems?|systems analyst|technology analyst|"
    r"it business|hris|erp|sap|salesforce|workday|business technology)\b", re.I)
SOFTWARE_RE = re.compile(
    r"\b(software|developer|programmer|programming|backend|back-end|frontend|front-end|"
    r"full[- ]?stack|web|mobile|ios|android|firmware|embedded|application|"
    r"applications|integration|api|platform)\b", re.I)
AI_RE = re.compile(
    r"\b(machine learning|ml|ai|artificial intelligence|deep learning|llms?|"
    r"genai|computer vision|nlp|robotics)\b", re.I)
ITOPS_RE = re.compile(
    r"\b(devops|sre|site reliability|cloud|infrastructure|information technology|"
    r"systems administrat\w*|network|security|cyber\w*|help ?desk|it support|"
    r"it analyst)\b", re.I)
DATA_RE = re.compile(
    r"\b(data|database|analytics|analyst|scientist|business intelligence|bi|etl)\b", re.I)


def categorize(title, hint=""):
    if QA_RE.search(title):
        return "QA & Testing"
    if BUSINESS_RE.search(title):
        return "Business Systems & Tech Analyst"
    if SOFTWARE_RE.search(title):
        return "Software Development"
    if AI_RE.search(title):
        return "AI & ML"
    if ITOPS_RE.search(title) or IT_RE.search(title):
        return "Cloud, DevOps & IT"
    if DATA_RE.search(title):
        return "Data & Databases"
    if hint in CATEGORIES:
        return hint
    return "Software Development"


# ---------- Term ----------

SEASON_MONTH = {"winter": 1, "spring": 2, "summer": 5, "fall": 9, "autumn": 9}
SEASON_NAME = {1: "Winter", 2: "Spring", 5: "Summer", 9: "Fall"}
MONTH_TO_SEASON = {"jan": 1, "may": 5, "sep": 9}

SEASON_RE = re.compile(r"\b(winter|spring|summer|fall|autumn)[\s/'-]*(20\d\d|\d\d)\b", re.I)
MONTH_RE = re.compile(r"\b(jan(?:uary)?|may|sept?(?:ember)?)[\s,]+(20\d\d)\b", re.I)
YEAR_RE = re.compile(r"\b(20[2-3]\d)\b")
DURATION_RE = re.compile(r"\b(\d{1,2}(?:\s*(?:-|–|to|or)\s*\d{1,2})?)[\s-]*(?:months?|mos?)\b", re.I)


def _year(text):
    year = int(text)
    return year + 2000 if year < 100 else year


def parse_terms(text):
    """Find terms like 'Summer 2027' or 'January 2028'. Returns [(year, month)]."""
    found = []
    for season, year in SEASON_RE.findall(text):
        found.append((_year(year), SEASON_MONTH[season.lower()]))
    for month, year in MONTH_RE.findall(text):
        found.append((int(year), MONTH_TO_SEASON[month.lower()[:3]]))
    return sorted(set(found))


def parse_duration(text):
    m = DURATION_RE.search(text)
    if not m:
        return ""
    numbers = re.findall(r"\d{1,2}", m.group(1))
    if not all(1 <= int(n) <= 24 for n in numbers):
        return ""
    return "–".join(numbers) + " mo"


def classify_term(texts, start, end):
    """Decide the term label and whether it fits the wanted range.

    Returns (label, fits) where fits is True, False, or None (no term found).
    """
    joined = " | ".join(t for t in texts if t)
    terms = parse_terms(joined)
    duration = parse_duration(joined)

    if terms:
        wanted = [t for t in terms if start <= t <= end]
        if not wanted:
            return "", False
        label = " / ".join(f"{SEASON_NAME[m]} {y}" for y, m in wanted)
        return (f"{label} · {duration}" if duration else label), True

    years = {int(y) for y in YEAR_RE.findall(joined)}
    if years:
        if any(start[0] <= y < end[0] for y in years):
            return duration, True
        return "", False

    return duration, None
