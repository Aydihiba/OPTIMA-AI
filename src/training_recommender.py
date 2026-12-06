import csv
from datetime import date
from urllib.parse import urlsplit

from src.config import ROOT

CATALOGUE_PATHS = (
    ROOT / "data" / "formations.csv",
    ROOT / "data" / "ai_model_training_dataset.csv",
)


def official_link(url):
    try:
        parsed = urlsplit(url)
        return parsed.scheme == "https" and bool(parsed.hostname) and parsed.username is None
    except ValueError:
        return False


def load_catalogue(paths=CATALOGUE_PATHS):
    catalogue = []
    for path in paths:
        if not path.is_file():
            continue
        with path.open(encoding="utf-8-sig", newline="") as stream:
            catalogue.extend(row for row in csv.DictReader(stream) if verified_course(row))
    return catalogue


def matching_courses(category=None, path=None, *, model=None):
    catalogue = load_catalogue() if path is None else load_catalogue((path,))
    if model is not None:
        matches = [row for row in catalogue if (row.get("ai_tool") or "").strip().casefold() == model.strip().casefold()]
    else:
        matches = [row for row in catalogue if category is None or row["category"].casefold() == category.casefold()]

    # The source repeats resources across model names. Preserve one card per resource.
    courses = {}
    for row in matches:
        courses.setdefault(row["official_url"], row)
    return list(courses.values())


def verified_course(row):
    try:
        date.fromisoformat(row.get("verified_date"))
    except (ValueError, TypeError):
        return False
    return bool(row.get("category") and official_link(row.get("official_url", ""))
                and official_link(row.get("source_url", "")))

