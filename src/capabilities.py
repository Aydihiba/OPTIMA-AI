import csv
from datetime import date

from src.config import API, CONTENTS, MODEL, ROOT
from src.training_recommender import official_link

FORMATS = dict(zip(CONTENTS[1:6], ("xlsx", "docx", "pdf", "csv", "image")))


def verified_interfaces(content, path=ROOT / "data" / "model_capabilities.csv"):
    format_name = FORMATS.get(content)
    if format_name is None or not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    matches = []
    for row in rows:
        if (row["supported_format"].casefold().lstrip(".") != format_name
                or row["capability"].casefold() != "input"
                or row["verification_status"].casefold() != "verified"
                or not row["platform"].strip() or not official_link(row["official_source_url"])):
            continue
        try:
            date.fromisoformat(row["verification_date"])
        except (ValueError, TypeError):
            continue
        matches.append(row)
    return matches


def matches_model(interfaces, observation):
    return [row for row in interfaces if row["model_or_api_identifier"] in {observation[MODEL], observation[API]}]

