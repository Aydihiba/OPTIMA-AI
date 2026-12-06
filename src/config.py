from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET_NAMES = ("master_environmental_dataset.csv", "master_environmental_dataset (1).csv")
DATE, MODEL, API, PROVIDER = "SnapshotDate", "Model", "API ID", "Company"
LENGTH, TOKENS = "length", "Query Length"
FIRST, SPEED, TIME = "First AnswerToken (s)", "MedianTokens/s", "Estimated response time (s)"
ENERGY = "Mean Combined Energy (Wh)"
CARBON = "Mean Combined Carbon (gCO2e)"
WATER = "Mean Combined Water (Site & Source, mL)"
IMPACTS = {ENERGY: ("Energy", "Wh", "kWh"), CARBON: ("Carbon", "gCO2e", "kgCO2e"),
           WATER: ("Water", "mL", "L")}
INDEX, IFBENCH = "Artificial Analysis Intelligence Index", "IFBench (Instruction Following)"
CODING, SCIENCE = "LiveCodeBench (Coding)", "GPQA Diamond (Scientific Reasoning)"
LONG_CONTEXT = "AA-LCR (Long Context Reasoning)"
PERCENT_BENCHMARKS = (
    IFBENCH, CODING, SCIENCE, LONG_CONTEXT, "HumanEval (Coding)", "SciCode (Coding)",
    "MMLU-Pro (Reasoning & Knowledge)", "Math 500 (Competition Math)", "MMMU-Pro (Visual Reasoning)",
)
BENCHMARKS = (INDEX, *PERCENT_BENCHMARKS)
IDENTITY = (MODEL, API, PROVIDER, "Size", "Hardware", "Host", "ContextWindow")
REQUIRED = (DATE, *IDENTITY, LENGTH, TOKENS, *BENCHMARKS, FIRST, SPEED, *IMPACTS)
LENGTHS = {300: "Short", 1000: "Medium", 1500: "Long", 2000: "Extra Long"}
PLAIN_TEXT, EXCEL, WORD, PDF = "Plain text", "Excel spreadsheet (.xlsx)", "Word document (.docx)", "PDF document (.pdf)"
CSV, IMAGE, MULTIPLE_FILES, NO_FILE = "CSV file (.csv)", "Image or scanned document", "Multiple files", "No file"
CONTENTS = (PLAIN_TEXT, EXCEL, WORD, PDF, CSV, IMAGE, MULTIPLE_FILES, NO_FILE)
OUTPUTS = ("Excel spreadsheet", "Word document", "PDF document", "Plain text", "Summary",
           "Table or chart", "Professional email", "Code")

@dataclass(frozen=True)
class TaskRule:
    benchmark: str
    minimum: float
    tokens: int
    seconds: int
    category: str
    operations: str
    proxy: str = ""


ADMIN_PROXY = "IFBench measures instruction following. It is a proxy for administrative work."
TASKS = {
    "Organize an Excel spreadsheet": TaskRule(IFBENCH, 55, 1000, 90, "Excel and AI",
        "Identify duplicates and missing values, standardize fields, and preserve source records.", ADMIN_PROXY),
    "Clean and structure data": TaskRule(IFBENCH, 55, 1000, 90, "Data analysis",
        "Profile columns, flag invalid values, and describe each transformation.", ADMIN_PROXY),
    "Correct a professional document": TaskRule(IFBENCH, 60, 1000, 90, "AI-assisted document management",
        "Correct grammar and formatting while preserving facts, names, and intent.", ADMIN_PROXY),
    "Write an administrative document": TaskRule(IFBENCH, 60, 1000, 90, "AI for administrative productivity",
        "Draft a clear document with headings, placeholders for missing facts, and actionable next steps.", ADMIN_PROXY),
    "Summarize a document": TaskRule(IFBENCH, 55, 1000, 90, "AI-assisted document management",
        "Summarize key points, deadlines, decisions, and open questions from the supplied excerpts.", ADMIN_PROXY),
    "Analyze data": TaskRule(INDEX, 35, 1000, 90, "Data analysis",
        "Use locally calculated statistics, explain significant changes, and flag limitations.",
        "The Intelligence Index provides general evidence. Check all calculations against the source."),
    "Generate a professional report": TaskRule(IFBENCH, 60, 1000, 90, "AI for administrative productivity",
        "Summarize the evidence, explain key changes, and draft a concise report with next steps.", ADMIN_PROXY),
    "Write a professional email": TaskRule(IFBENCH, 55, 300, 45, "Prompt engineering",
        "Draft a subject line, a short message, and a clear request or next step.", ADMIN_PROXY),
    "Translate a document": TaskRule(IFBENCH, 60, 1000, 90, "AI-assisted document management",
        "Preserve meaning, terminology, and formatting. Flag ambiguous phrases for review.",
        "Instruction following is a weak proxy. The dataset has no validated translation benchmark."),
    "Write or debug code": TaskRule(CODING, 85, 1000, 120, "AI-assisted programming",
        "Explain the approach, provide readable code, and include a small verification example."),
    "Scientific or mathematical reasoning": TaskRule(SCIENCE, 75, 1500, 120, "Responsible AI usage",
        "State assumptions, show calculations and units, and identify uncertainty."),
}

DOCUMENT_SOURCES = (WORD, PDF, PLAIN_TEXT, IMAGE, MULTIPLE_FILES)
TASK_CONTENTS = {
    "Organize an Excel spreadsheet": (EXCEL, CSV, PLAIN_TEXT),
    "Clean and structure data": (CSV, EXCEL, PLAIN_TEXT, MULTIPLE_FILES),
    "Correct a professional document": DOCUMENT_SOURCES,
    "Write an administrative document": (NO_FILE, PLAIN_TEXT, WORD, PDF, MULTIPLE_FILES),
    "Summarize a document": DOCUMENT_SOURCES,
    "Analyze data": (EXCEL, CSV, PLAIN_TEXT, PDF, MULTIPLE_FILES),
    "Generate a professional report": (WORD, EXCEL, CSV, PDF, PLAIN_TEXT, MULTIPLE_FILES, NO_FILE),
    "Write a professional email": (NO_FILE, PLAIN_TEXT, WORD, PDF),
    "Translate a document": DOCUMENT_SOURCES,
    "Write or debug code": (PLAIN_TEXT, NO_FILE),
    "Scientific or mathematical reasoning": (PLAIN_TEXT, PDF, IMAGE, EXCEL, CSV, NO_FILE),
}

