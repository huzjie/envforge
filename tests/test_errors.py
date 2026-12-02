import unittest

from envforge import errors


class TestErrors(unittest.TestCase):
    def test_hierarchy(self):
        for name in ("ConfigError", "CorpusError", "IndexError_", "EnvironmentError_",
                     "QuestionError", "BudgetExceeded", "VerificationError"):
            cls = getattr(errors, name)
            self.assertTrue(issubclass(cls, errors.EnvforgeError))

    def test_message(self):
        e = errors.ConfigError("bad")
        self.assertEqual(str(e), "bad")


if __name__ == "__main__":
    unittest.main()
