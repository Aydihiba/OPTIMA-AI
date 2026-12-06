from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest

from src.config import CONTENTS, EXCEL, NO_FILE, PLAIN_TEXT, TASK_CONTENTS, TASKS, WORD

ROOT = Path(__file__).resolve().parents[1]


class StreamlitWorkflow(unittest.TestCase):
    def test_report_recommendation_and_main_pages(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
        self.assertFalse(app.exception)
        app.switch_page("views/assistant.py").run()
        self.assertNotIn("Use a sample scenario", [button.label for button in app.button])
        app.selectbox(key="assistant_task").select("Generate a professional report").run()
        app.selectbox(key="assistant_content").select(EXCEL).run()
        app.selectbox(key="assistant_output").select("Word document")
        next(button for button in app.button if button.label == "Find My Best Solution").click().run()
        self.assertFalse(app.exception)
        headings = [element.value for element in app.subheader]
        self.assertIn("Why this recommendation?", headings)
        self.assertLess(headings.index("How to use this model"), headings.index("Model performance"))
        self.assertEqual(len(app.get("plotly_chart")), 5)
        self.assertFalse(set(headings) & {"Suggested workflow", "Optimized prompt", "Environmental impact simulator"})
        self.assertFalse(app.get("code"))
        self.assertFalse(app.number_input)
        app.switch_page("views/dashboard.py").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("plotly_chart")), 6)
        app.switch_page("views/optimizer.py").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("file_uploader")), 1)
        app.segmented_control(key="optimizer_source").set_value("Synthetic sample").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("10 rows" in element.value for element in app.markdown))
        app.checkbox(key="optimizer_dedup").check().run()
        self.assertTrue(any("9 rows" in element.value for element in app.markdown))
        app.switch_page("views/training.py").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox[0].value, "GPT-5 mini (medium)")
        self.assertEqual(len(app.link_button), 1)
        self.assertIn("**API Builder Bootcamp**", [element.value for element in app.markdown])
        app.selectbox[0].select("Claude 3 Haiku").run()
        self.assertEqual(len(app.link_button), 1)
        self.assertIn("**Building with the Claude API**", [element.value for element in app.markdown])
        self.assertNotIn("**API Builder Bootcamp**", [element.value for element in app.markdown])

    def test_excel_task_shows_ai_and_training_with_local_option(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
        app.switch_page("views/assistant.py").run()
        self.assertEqual(app.selectbox(key="assistant_content").value, EXCEL)
        submit = next(button for button in app.button if button.label == "Find My Best Solution")
        submit.click().run()
        self.assertFalse(app.exception)
        self.assertIn("How to use this model", [element.value for element in app.subheader])
        self.assertTrue(app.link_button)
        self.assertIn("Model series / family; exact version coverage not verified",
                      [element.value for element in app.caption])
        self.assertEqual(len(app.get("plotly_chart")), 5)
        self.assertIn("Open the spreadsheet optimizer", [element.value for element in app.page_link])

        app.checkbox(key="assistant_sensitive").check()
        next(button for button in app.button if button.label == "Find My Best Solution").click().run()
        self.assertFalse(app.exception)
        self.assertIn("Use an approved internal workflow for sensitive information.",
                      [element.value for element in app.info])
        self.assertFalse(app.get("plotly_chart"))

    def test_content_options_follow_task(self):
        self.assertEqual(set(TASK_CONTENTS), set(TASKS))
        for options in TASK_CONTENTS.values():
            self.assertTrue(options)
            self.assertTrue(set(options).issubset(CONTENTS))

        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
        app.switch_page("views/assistant.py").run()
        app.selectbox(key="assistant_task").select("Write or debug code").run()
        content = app.selectbox(key="assistant_content")
        self.assertEqual(content.options, [PLAIN_TEXT, NO_FILE])
        self.assertEqual(content.value, PLAIN_TEXT)
        app.selectbox(key="assistant_task").select("Summarize a document").run()
        self.assertIn(WORD, app.selectbox(key="assistant_content").options)
        self.assertEqual(app.selectbox(key="assistant_content").value, PLAIN_TEXT)

        app.switch_page("views/optimizer.py").run()
        app.segmented_control(key="optimizer_tool").set_value("Prompt builder").run()
        app.selectbox(key="prompt_task").select("Write or debug code").run()
        self.assertEqual(app.selectbox(key="prompt_content").options, [PLAIN_TEXT, NO_FILE])
        self.assertFalse(app.exception)

