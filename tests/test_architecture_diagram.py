import unittest

from tools.update_architecture import START, END, render, replace_diagram


class ArchitectureDiagramTests(unittest.TestCase):
    def test_references_follow_new_and_removed_components(self):
        old = "def main():\n    helper()\ndef helper():\n    return 1\n"
        new = old.replace("helper()", "catalog()").replace("return 1", "return 99")
        first, second = render(old), render(new)
        self.assertIn("n_main -->|usa| n_helper", first)
        self.assertIn("n_main -->|usa| n_catalog", second)
        self.assertNotIn("n_helper", second)
        self.assertEqual(first, render(old.replace("return 1", "return 7")))

    def test_generated_block_is_idempotent_and_preserves_surroundings(self):
        before = "# README\r\n\r\n"
        after = "\r\n\r\nNot a generated section.\r\n"
        old = before + START + "\r\n```mermaid\r\nold\r\n```" + after
        diagram = render("def main():\n    print('ok')\n")
        new = replace_diagram(old, diagram)
        self.assertTrue(new.startswith(before))
        self.assertTrue(new.endswith(END + after))
        self.assertEqual(new, replace_diagram(new, diagram))
        for bad in (before, old + old):
            with self.assertRaises(ValueError):
                replace_diagram(bad, diagram)
