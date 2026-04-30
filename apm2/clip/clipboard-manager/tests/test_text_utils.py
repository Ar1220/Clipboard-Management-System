import unittest


from clipboard_manager.text_utils import detect_type, html_to_text


class TestTextUtils(unittest.TestCase):
    def test_html_to_text_strips_tags(self):
        self.assertEqual(html_to_text("<b>Hello</b> <i>world</i>"), "Hello world")

    def test_detect_type_url(self):
        self.assertEqual(detect_type("https://example.com"), "url")

    def test_detect_type_code_multiline(self):
        self.assertEqual(detect_type("def f():\n    return 1"), "code")

    def test_detect_type_text(self):
        self.assertEqual(detect_type("just words"), "text")


if __name__ == "__main__":
    unittest.main()

