from dataclasses import replace
from io import BytesIO
from pathlib import Path
import unittest

from openpyxl import load_workbook
import pandas as pd

from src.capabilities import matches_model, verified_interfaces
from src.config import (
    API, CARBON, CODING, CONTENTS, DATE, ENERGY, FIRST, IFBENCH, IMPACTS, LENGTH,
    MODEL, OUTPUTS, PROVIDER, REQUIRED, SPEED, TASKS, TIME, TOKENS, WATER,
)
from src.evaluation import evaluate
from src.file_optimizer import clean_table, export_table, read_table, summarize_numeric
from src.impact_calculator import project, reduction
from src.preprocessing import AMBIGUOUS, clean_observations, load_dataset, validate_columns
from src.prompt_generator import generate
from src.recommender import recommend
from src.task_analyzer import Request, analyze
from src.training_recommender import load_catalogue, matching_courses

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def observation(name, **values):
    row = dict.fromkeys(REQUIRED, "--")
    row.update({DATE: "11/18/2026", MODEL: name, API: "shared-id", PROVIDER: "Test",
                LENGTH: "Medium", TOKENS: "1000", CODING: "85%", FIRST: "2",
                SPEED: "100", CARBON: "1", ENERGY: "2", WATER: "3", "ContextWindow": "64k"})
    row.update(values)
    return row


class Pipeline(unittest.TestCase):
    def test_schema_checks_exact_name(self):
        with self.assertRaisesRegex(ValueError, "MedianTokens/s"):
            validate_columns(["Wrong" if column == SPEED else column for column in REQUIRED])

    def test_percent_missing_invalid_and_date(self):
        rows = [
            observation("good", **{DATE: "9/10/2025", CODING: "85%"}),
            observation("bad", **{SPEED: "0", CARBON: "-1", CODING: "--", FIRST: "oops"}),
            observation("negative throughput", **{SPEED: "-2", WATER: "Infinity"}),
            observation("bad date", **{DATE: "18/11/2026"}),
        ]
        data, summary = clean_observations(pd.DataFrame(rows))
        self.assertEqual(pd.Timestamp("2025-09-10"), data.iloc[0][DATE])
        self.assertEqual(85, data.iloc[0][CODING])
        self.assertEqual(12, data.iloc[0][TIME])
        self.assertTrue(data.iloc[1][[SPEED, CARBON, CODING, TIME]].isna().all())
        self.assertTrue(data.iloc[2][[SPEED, WATER, TIME]].isna().all())
        self.assertEqual(summary["excluded_identity_date_or_length"], 1)

    def test_exact_duplicates_and_distinct_variants(self):
        row = observation("A")
        variants = [row, row.copy(), observation("A", **{"ContextWindow": "128k"}),
                    observation("B"), observation("B", **{ENERGY: "3"})]
        data, summary = clean_observations(pd.DataFrame(variants))
        self.assertEqual(summary["exact_duplicates"], 1)
        self.assertEqual(len(data), 4)
        self.assertEqual(data[AMBIGUOUS].tolist(), [False, False, True, True])
        self.assertEqual(data[API].nunique(), 1)


class RecommendationTests(unittest.TestCase):
    def setUp(self):
        rows = [
            observation("Best carbon", **{CODING: "86%", CARBON: "1"}),
            observation("Best quality", **{CODING: "94%", CARBON: "3"}),
            observation("Slow", **{SPEED: "1", CARBON: "0.1"}),
            observation("Low quality", **{CODING: "84%", CARBON: "0.1"}),
            observation("Missing water", **{WATER: "--", CARBON: "0.1"}),
            observation("Earlier", **{DATE: "11/17/2026", CARBON: "0.1"}),
            observation("Short", **{LENGTH: "Short", TOKENS: "300", CARBON: "0.1"}),
            observation("Extra", **{DATE: "11/17/2026", LENGTH: "Extra Long", TOKENS: "2000"}),
        ]
        self.data, _ = clean_observations(pd.DataFrame(rows))
        self.rule = TASKS["Write or debug code"]

    def test_eligibility_and_baseline(self):
        result = recommend(self.data, self.rule)
        self.assertEqual(result.eligible[MODEL].tolist(), ["Best carbon", "Best quality"])
        self.assertEqual(result.baseline[MODEL], "Best quality")
        self.assertEqual(result.recommended[MODEL], "Best carbon")
        self.assertEqual(set(result.eligible[TOKENS]), {1000})
        self.assertEqual(set(result.eligible[DATE]), {pd.Timestamp("2026-11-18")})
        self.assertEqual(result.counts["Missing essential metrics"], 1)
        self.assertEqual(result.counts["Above response time limit"], 1)
        self.assertEqual(result.counts["Below minimum quality"], 1)

    def test_missing_and_unavailable_candidates(self):
        self.assertIsNone(recommend(self.data, replace(self.rule, minimum=100)).recommended)
        self.assertIsNone(recommend(self.data, replace(self.rule, seconds=1)).recommended)
        self.assertIsNone(recommend(self.data, replace(self.rule, tokens=1500)).date)
        extra_long = recommend(self.data, replace(self.rule, tokens=2000))
        self.assertEqual(extra_long.date, pd.Timestamp("2026-11-17"))
        self.assertIsNone(recommend(self.data, replace(self.rule, tokens=2000), "2026-11-18").recommended)

    def test_verified_input_constraint(self):
        result = recommend(self.data, self.rule, accepts=lambda row: row[MODEL] == "Best quality")
        self.assertEqual(result.recommended[MODEL], "Best quality")
        self.assertEqual(result.counts["Outside verified compatibility"], 1)


class WorkflowTests(unittest.TestCase):
    def test_impact_units_and_signs(self):
        self.assertEqual(reduction(10, 5), 50)
        self.assertEqual(reduction(10, 15), -50)
        self.assertIsNone(reduction(0, 7))
        self.assertIsNone(reduction(float("nan"), 7))
        count, rows = project(dict.fromkeys(IMPACTS, 10), dict.fromkeys(IMPACTS, 5), 10, 20, 5)
        self.assertEqual(count, 1000)
        self.assertEqual([row["Unit"] for row in rows], ["kWh", "kgCO2e", "L"])
        self.assertEqual([row["Baseline minus recommended"] for row in rows], [5, 5, 5])

    def test_task_routes_and_prompt(self):
        request = Request("Organize an Excel spreadsheet", CONTENTS[1], "Find duplicate IDs.", OUTPUTS[0])
        self.assertEqual(analyze(request).route, "local")
        interpretation = replace(request, description="Interpret changes and generate a report.")
        self.assertEqual(analyze(interpretation).route, "model")
        self.assertEqual(analyze(replace(interpretation, urgency="Urgent")).rule.seconds, 45)
        self.assertEqual(analyze(replace(interpretation, content=CONTENTS[5])).route, "visual")
        sensitive = replace(interpretation, sensitive=True)
        plan = analyze(sensitive)
        self.assertEqual(plan.route, "private")
        text = generate(sensitive, plan)
        self.assertIn("Do not invent", text)
        self.assertIn("Privacy:", text)
        self.assertNotIn(sensitive.description, text)
        self.assertIn(CONTENTS[1], text)
        self.assertIn(interpretation.description, generate(interpretation, analyze(interpretation)))

    def test_spreadsheet_round_trip(self):
        table = read_table(b"id,amount,note\n0010,10,NA\n0002,2,\n0002,2,\n0015,15,=2+2\n", ".csv")
        self.assertEqual(table.id.tolist(), ["0010", "0002", "0002", "0015"])
        self.assertEqual(table.note.isna().sum(), 2)
        cleaned = clean_table(table, remove_duplicates=True, sort_by="amount")
        self.assertEqual(cleaned.amount.tolist(), ["2", "10", "15"])
        self.assertEqual(len(table), 4)
        summary, skipped = summarize_numeric(cleaned, "amount")
        self.assertEqual(summary["Total"].iloc[0], 27)
        self.assertEqual(skipped, 0)
        self.assertIn("'=2+2", export_table(cleaned, ".csv").decode("utf-8-sig"))
        xlsx = export_table(cleaned, ".xlsx")
        workbook = load_workbook(BytesIO(xlsx))
        self.assertEqual(workbook.active["C4"].data_type, "s")
        self.assertEqual(read_table(xlsx, ".xlsx").id.tolist(), ["0002", "0010", "0015"])
        with self.assertRaises(ValueError):
            read_table(b"id,id\n1,2\n", ".csv")

    def test_csv_export_preserves_signed_numbers(self):
        amounts = ["-12.50", "+4.5", "-1e-3", "+2+3"]
        table = pd.DataFrame({"Amount": amounts})
        restored = read_table(export_table(table, ".csv"), ".csv")
        self.assertEqual(restored["Amount"].tolist(), [*amounts[:3], "'+2+3"])

    def test_excel_export_refuses_unrepresentable_cells_without_truncation(self):
        for text, message in [("Hello\x01world", "character"), ("x" * 32768, "length")]:
            with self.subTest(message=message):
                table = pd.DataFrame({"Note": [text]})
                with self.assertRaisesRegex(ValueError, message):
                    export_table(table, ".xlsx")
                restored = read_table(export_table(table, ".csv"), ".csv")
                self.assertEqual(restored["Note"].tolist(), [text])

    def test_training_catalogue_matching(self):
        path = FIXTURES / "training.csv"
        self.assertEqual(len(matching_courses("data analysis", path)), 1)
        self.assertEqual(len(matching_courses("Excel and AI", path)), 1)
        self.assertEqual(matching_courses("Other", path), [])

    def test_imported_training_resources_match_models_and_deduplicate(self):
        catalogue = load_catalogue()
        self.assertEqual(len({row["ai_tool"] for row in catalogue}), 82)
        self.assertEqual(len(matching_courses()), 10)
        self.assertEqual(len(matching_courses("Prompt engineering")), 3)
        self.assertEqual(matching_courses("Prompt engineering", model="Unknown model"), [])
        courses = matching_courses("AI-assisted programming", model="o4-mini (high)")
        self.assertEqual([course["center_name"] for course in courses], ["OpenAI Academy"])
        self.assertEqual(courses[0]["partnership_status"], "Unknown")

    def test_interface_evidence_requires_platform_and_verified_format(self):
        path = FIXTURES / "capabilities.csv"
        self.assertEqual(len(matches_model(verified_interfaces(CONTENTS[5], path), observation("Example"))), 1)
        self.assertEqual(verified_interfaces(CONTENTS[1], path), [])


class OfficialDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.data, cls.summary = load_dataset()
        except FileNotFoundError as error:
            raise unittest.SkipTest("The supplied dataset is required for reference checks.") from error

    def test_dataset_and_reference(self):
        self.assertEqual([self.summary[field] for field in ("raw_rows", "columns", "models", "providers", "dates")],
                         [59926, 109, 82, 8, 402])
        rule = TASKS["Write or debug code"]
        result = recommend(self.data, rule, "2026-11-18")
        model = result.recommended
        self.assertEqual(model[MODEL], "o4-mini (high)")
        self.assertEqual(model[CODING], 86)
        self.assertAlmostEqual(model[TIME], 23.31, delta=0.01)
        baseline = result.eligible.loc[result.eligible[MODEL].eq("GPT-5 (high)")].iloc[0]
        self.assertEqual(baseline[CODING], 85)
        self.assertAlmostEqual(baseline[TIME], 108.07, delta=0.01)
        for metric in IMPACTS:
            self.assertAlmostEqual(reduction(baseline[metric], model[metric]), 84.34, delta=0.01)

    def test_administrative_proxy_and_evaluation_size(self):
        rule = TASKS["Generate a professional report"]
        self.assertEqual(rule.benchmark, IFBENCH)
        result = recommend(self.data, rule)
        self.assertGreaterEqual(result.recommended[IFBENCH], rule.minimum)
        self.assertGreaterEqual(len(evaluate(self.data)), 30)

