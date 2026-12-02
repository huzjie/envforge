import unittest

from envforge.agents.budget import Budget
from envforge.errors import BudgetExceeded


class TestBudget(unittest.TestCase):
    def test_ok(self):
        b = Budget(max_tool_calls=2, max_tokens=100, max_seconds=10)
        b.spend_call(0.1)
        b.spend_tokens(50)
        self.assertFalse(b.exhausted())

    def test_calls_exceeded(self):
        b = Budget(max_tool_calls=1)
        b.spend_call()
        with self.assertRaises(BudgetExceeded):
            b.spend_call()

    def test_tokens_exceeded(self):
        b = Budget(max_tokens=10)
        with self.assertRaises(BudgetExceeded):
            b.spend_tokens(11)

    def test_seconds_exceeded(self):
        b = Budget(max_seconds=1.0)
        with self.assertRaises(BudgetExceeded):
            b.spend_call(2.0)

    def test_remaining(self):
        b = Budget(max_tool_calls=5)
        b.spend_call()
        self.assertEqual(b.remaining()["tool_calls"], 4)

    def test_to_dict(self):
        self.assertIn("used_tool_calls", Budget().to_dict())


if __name__ == "__main__":
    unittest.main()
