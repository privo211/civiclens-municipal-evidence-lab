import unittest
from search import DOCS, answer, index

class SearchTest(unittest.TestCase):
    def test_exact_reference(self):
        result = answer(index(), "Which source is FEE-303?", "public")
        self.assertEqual(result["evidence"][0]["ref"], "FEE-303")
        self.assertEqual(len(result["evidence"][0]["digest"]), 64)

    def test_keyword_query(self):
        result = answer(index(), "deck drawings", "public")
        self.assertEqual([x["ref"] for x in result["evidence"]], ["BLD-101"])

    def test_restricted_reference(self):
        self.assertEqual(answer(index(), "INT-901", "public")["status"], "abstain")
        self.assertEqual(answer(index(), "INT-901", "staff")["status"], "abstain")
        self.assertEqual(answer(index(), "INT-901", "admin")["status"], "evidence")

    def test_public_ranking_unchanged_by_restricted_fixture(self):
        question = "deck"
        fewer_docs = tuple(doc for doc in DOCS if doc[-1] == "public")
        self.assertEqual(answer(index(), question, "public"), answer(index(fewer_docs), question, "public"))

    def test_no_result(self):
        self.assertEqual(answer(index(), "meteorite liability", "public")["status"], "abstain")

    def test_role_fails_closed(self):
        with self.assertRaises(ValueError):
            answer(index(), "deck", "unknown")

if __name__ == "__main__":
    unittest.main()
