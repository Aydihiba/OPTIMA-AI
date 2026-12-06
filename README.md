# EcoWork AI

**Smart & Sustainable Administration**  
MindShift 3.0 AI & Environmental Sustainability Hackathon

Administrative employees often have to choose between a manual process and a model without comparable evidence on quality, speed or impact. EcoWork AI helps Tunisian public-service teams, office workers and small businesses choose a workflow, prepare the input and review the estimated trade-offs.

The MindShift 3.0 challenge asks teams to address a real problem, use the supplied data and compare with a defined reference. EcoWork AI screens models against task-specific benchmark and latency requirements, then minimizes estimated carbon for comparable observations. Routine spreadsheet work can use the built-in optimizer.

## Run on Windows

Run these commands from the project directory in PowerShell. The pinned dependencies were tested with Python 3.14.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
```

Open `http://127.0.0.1:8501`. If the packages are already installed, use `python -m streamlit run app.py --server.address=127.0.0.1`.

Keep the official CSV next to `app.py`. The loader accepts `master_environmental_dataset.csv` or the supplied `master_environmental_dataset (1).csv`. Both names are covered by the repository ignore rules. The challenge brief supplied in this workspace is the French edition.

## Demo walkthrough

1. In **Smart AI Assistant**, select **Generate a professional report** and choose Excel as the content and Word as the output. Submit the request.
2. Review the recommended model, IFBench score, approximate latency and five baseline comparisons.
3. Open **How to use this model** to find linked training. For a reusable prompt, use **Prompt builder** in **File & Prompt Optimizer**.
4. Open **File & Prompt Optimizer** and select **Synthetic sample**. Inspect the duplicate and missing cell, then explicitly enable duplicate removal and export a cleaned copy. The sample workbook is fictional.
5. Open **Green Performance Dashboard** and filter a date and output length. The comparison charts and full observation table use the same filters.
6. To reproduce the coding reference in the app, select **Write or debug code**, use plain text, select **Code**, submit with **Normal** urgency, and choose the `GPT-5 (high)` configuration from the baseline list.

## Architecture

| Path | Purpose |
| --- | --- |
| `app.py`, `views/` | Streamlit entry point and five pages |
| `src/config.py`, `src/task_analyzer.py` | Task rules, content preparation, urgency and confidentiality routing |
| `src/preprocessing.py`, `src/recommender.py` | CSV schema checks, comparable snapshots, eligibility and baseline selection |
| `src/impact_calculator.py`, `src/evaluation.py` | Signed impact changes, projections and reproducible evaluation |
| `src/file_optimizer.py`, `src/prompt_generator.py` | In-memory Excel/CSV processing and deterministic prompt templates |
| `src/capabilities.py`, `src/training_recommender.py`, `data/` | Separate external evidence catalogues and matching |
| `assets/`, `.streamlit/`, `tests/` | Brand assets, fictional demo workbook, theme and automated checks |

Python, Pandas, NumPy, OpenPyXL and Plotly handle the data and charts. Streamlit caches the public dataset based on source path, modification time and size. Per-user inputs and results live in session state. The prototype needs no API key, paid service or database.

## Dataset

The supplied file contains 59,926 rows, 109 columns, 82 model names, eight providers and 402 snapshot dates from September 10, 2025 through November 18, 2026. Dates are parsed as month/day/year. `Query Length` is generated output length at 300, 1,000, 1,500 or 2,000 tokens. The latest snapshot contains 58, 55 and 52 observations for 300, 1,000 and 1,500 tokens respectively. July 7, 2026 is the most recent 2,000-token snapshot.

The source contained zero exact duplicate rows and zero invalid core identity/date/length rows. There are 1,020 rows sharing model name, date and output length. The repeats include DeepSeek observations with different context windows and records whose documented configuration is identical but reported metrics differ. The dashboard preserves the 1,020 rows for exploration. Ranking excludes 912 unresolved configuration rows and preserves distinguishable variants, even when they share an API ID. Five rows lack each combined environmental metric after cleaning. One lacks valid throughput. IFBench is unavailable on 15,591 rows and LiveCodeBench on 9,869 rows. Percent strings are read on a 0–100 scale, placeholders remain missing, and the Intelligence Index retains its native points.

## Methodology

1. Map the employee’s task to a benchmark, a minimum score, an approximate output category and a maximum estimated response time. These are product assumptions. Urgent requests halve the time limit. For basic tabular operations, the assistant offers an optional AI model alongside spreadsheet tools. Sensitive tasks use approved internal workflows.
2. Use the most recent snapshot with the chosen output category and show its date. Reject missing essentials and unresolved observations from model screening. Image-input recommendations require verified platform-specific input evidence.
3. Estimate response time as `First AnswerToken (s) + Query Length / MedianTokens/s`. This covers model response time. File preparation, review and total employee time fall outside the estimate.
4. Filter by minimum quality and maximum time, then sort by ascending carbon, energy and water, descending benchmark score, ascending response time and stable identity fields. The default baseline is the highest-quality observation among the same eligible candidates. Ties follow the recommendation order. An explicitly chosen usual model can be displayed for the same date and length, with a warning if it fails eligibility.
5. For each comparable metric independently, calculate `100 × (baseline − recommended) / baseline` when the baseline is positive. A negative reduction indicates an increase. Score differences use percentage points for percentage benchmarks and native points for the Intelligence Index.

IFBench is an instruction-following proxy for administrative tasks and a weak proxy for translation. AA-LCR supports the lengthy-document scenario. The Intelligence Index gives broad evidence for data interpretation. Expected output categories are based on the selected workflow and simple explicit cues. The form does not estimate input token count or model context fit. Review source excerpts and verify platform limits before use.

Impact estimates use the dataset’s combined mean fields. The reference snapshots and workload assumptions constrain interpretation of the results. This evaluation does not measure real office output quality, prompt shortening, avoided requests or savings from changing file format. Real deployments can differ by platform, workload and infrastructure.

## Tests and evaluation

```powershell
python -m unittest discover -s tests -v
python -m src.evaluation
```

The 40-scenario evaluation crosses five task types, four reproducible snapshot checkpoints and two urgency settings. It prints failed scenarios and secondary impact increases. On the supplied file, 30 scenarios were feasible and met both requirements. The ten scenarios at the August 10 checkpoint lacked 1,000-token observations. Relative to highest eligible quality, estimated carbon reductions averaged 28.62% with a 12.30% median. Energy reductions averaged 25.88% with a 0.60% median, and water reductions averaged 26.78% with a 0.00% median. Carbon and energy improved in 17 of 30 feasible cases. Water improved in 14 and increased in three.

The reference on November 18, 2026 at 1,000 tokens uses LiveCodeBench ≥85% and response time ≤120 s. Three observations qualify.

| Measure | GPT-5 (high), explicit baseline | o4-mini (high), recommendation |
| --- | ---: | ---: |
| LiveCodeBench | 85% | 86% |
| Estimated response time | 108.07 s | 23.31 s |
| Energy | 21.72475 Wh | 3.40164 Wh |
| Carbon | 7.38642 gCO2e | 1.15656 gCO2e |
| Water | 100.32179 mL | 15.70829 mL |

The three estimated impact reductions are each 84.34% against the explicit baseline. The default highest-quality baseline is o4-mini (high) itself. The administrative report scenario, with IFBench ≥60% and response time ≤90 s, recommends GPT-5 mini (medium) at 71% and 23.61 s. The highest-quality eligible baseline is GPT-5 mini (high) at 75% and 88.41 s. Its three estimated impact reductions are each 72.37%.

## Privacy, external data and licensing

The assistant needs only task selections and a general description. The app never sends prompts or documents to model providers. Spreadsheet uploads live in Streamlit server memory and the app makes copies for download. With a localhost deployment the server runs on your machine. A hosted deployment processes files on its host, so follow your organization’s approved handling procedures. Excel export creates a simplified single-sheet copy. Upload text and workbook cells can contain confidential material, and the app does not provide anonymization or a compliance guarantee.

The training catalogue reads `data/ai_model_training_dataset.csv` alongside `data/formations.csv`. The supplied dataset maps 82 model names to 10 distinct resources. The assistant shows training linked to the recommended model. The training page lets users choose one model and shows the source’s coverage notes. `data/model_capabilities.csv` stores exact model name or API ID, documented platform, `input` capability, format, `verified` status, official HTTPS evidence and ISO verification date. Office formats can be prepared as excerpts or tables. The environmental dataset alone provides no evidence of direct file support.

MIT covers the team’s original code. The supplied CSV and challenge brief are third-party materials. Confirm redistribution rights before sharing either file publicly.

## Future work

Validate thresholds with representative administrative tasks, add verified Tunisian training and platform records, and evaluate French-language workflows. Word/PDF extraction, OCR, Word report export, uncertainty views and historical charts can extend the prototype.

## Team

- [Name] — Product and user research
- [Name] — Data science and validation
- [Name] — Engineering and demo

