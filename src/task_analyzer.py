import re
from dataclasses import dataclass, replace

from src.config import CONTENTS, LONG_CONTEXT, OUTPUTS, TASKS, TaskRule

TABULAR = {CONTENTS[1], CONTENTS[4]}
OFFICE_FILES = {*TABULAR, CONTENTS[2], CONTENTS[3], CONTENTS[6]}
LOCAL_TASKS = {"Organize an Excel spreadsheet", "Clean and structure data", "Analyze data"}
GENERATIVE = re.compile(r"\b(interpret|explain|draft|narrative|report|recommend|insight|summar\w*|write|why|trend\w*|generat\w*)\b", re.I)
LONG_DOCUMENT = re.compile(r"\b(long|lengthy|entire|full document|whole document|multi.chapter)\b", re.I)
FILE_WARNING = "File compatibility requires verification. Consider extracting relevant text or tabular data first."


@dataclass(frozen=True)
class Request:
    task: str
    content: str
    description: str
    output: str
    urgency: str = "Normal"
    sensitive: bool = False


@dataclass(frozen=True)
class Plan:
    rule: TaskRule
    route: str
    workflow: tuple[str, ...]
    warnings: tuple[str, ...]


PREPARATION = {
    CONTENTS[0]: "Select the relevant text and keep the headings that give it context.",
    CONTENTS[1]: "Keep Excel for formulas and workbook edits. Select the relevant sheet and columns, then calculate totals locally. Use CSV for simple table exchange.",
    CONTENTS[2]: "Extract relevant paragraphs and preserve their headings.",
    CONTENTS[3]: "Extract only the relevant text. PDFs without selectable text may need an approved OCR tool.",
    CONTENTS[4]: "Check column names, missing values and duplicate rows. Calculate summaries locally.",
    CONTENTS[5]: "Use a verified image interface or extract text with an approved OCR tool.",
    CONTENTS[6]: "Extract relevant sections and keep each source clearly labeled.",
    CONTENTS[7]: "List the facts and constraints needed to complete the task.",
}


def analyze(request: Request) -> Plan:
    task = request.task
    rule = TASKS[task]
    if task == "Summarize a document" and LONG_DOCUMENT.search(request.description):
        rule = replace(rule, benchmark=LONG_CONTEXT, minimum=55, tokens=1500,
                       proxy="AA-LCR measures long-context reasoning. Check document coverage and context limits.")
    if request.output == OUTPUTS[6] and rule.tokens == 1000 and task != "Write or debug code":
        rule = replace(rule, tokens=300)
    if request.urgency == "Urgent":
        rule = replace(rule, seconds=rule.seconds // 2)

    local = (task in LOCAL_TASKS and request.content in TABULAR
             and request.output in {OUTPUTS[0], OUTPUTS[3], OUTPUTS[5]}
             and not GENERATIVE.search(request.description))
    prep = PREPARATION[request.content]
    privacy_note = ("A hosted app processes uploads on its server. Keep sensitive source files in an approved environment.",)
    if local:
        return Plan(rule, "local", (prep, "Open File & Prompt Optimizer to inspect, sort and export a copy."),
                    privacy_note if request.sensitive else ())
    if request.sensitive:
        return Plan(rule, "private", (prep, "Use an approved internal workflow before any AI use."),
                    privacy_note)
    if request.content == CONTENTS[5]:
        return Plan(rule, "visual", (prep, "Review any extracted text before submitting a new plain-text request."),
                    (FILE_WARNING,))
    warnings = (FILE_WARNING,) if request.content in OFFICE_FILES else ()
    return Plan(rule, "model", (prep, "Use the prepared context with the optimized prompt.",
                                "Check the response against the source before sharing it."), warnings)

