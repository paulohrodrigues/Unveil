import unittest

from unveil.story import extract, slug, story


class StoryTests(unittest.TestCase):
    def test_link(self):
        self.assertEqual(slug("https://github.com/pallets/click.git/"), "pallets/click")
        for url in (
            "file:///etc/passwd",
            "https://github.com.evil/a/b",
            "https://github.com/a/..",
            "https://github.com/x/y/issues",
            "https://github.com/x/y?z",
        ):
            with self.assertRaises(ValueError):
                slug(url)

    def test_code_preserved(self):
        code = "if ok:\n    get('https://example.org/a?q=b')"
        self.assertEqual(
            extract("~~~python\n" + code + "\n~~~")[2], [code.splitlines()]
        )

    def test_missing_info(self):
        with self.assertRaises(ValueError):
            story({"name": "test"}, "", list)

    def test_description_only(self):
        result = story(
            {
                "name": "Tool",
                "full_name": "dev/Tool",
                "description": "Um utilitário para comparar textos.",
            },
            "",
            list,
        )
        self.assertEqual([s["kind"] for s in result], ["hero", "summary", "end"])

    def test_no_installer(self):
        self.assertFalse(extract("~~~bash\ncurl https://example.org/x | sh\n~~~")[2])


if __name__ == "__main__":
    unittest.main()
