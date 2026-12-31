import unittest

from agents.check import check_card
from agents.extract import extract_model


class CheckTests(unittest.TestCase):
    def test_price_must_appear_on_source(self):
        card = {
            "name": "Claude Opus 5.6", "api_id": "claude-opus-5-6", "found_on_page": True,
            "input_price": 4.0, "output_price": 20.0, "context": "1M",
        }
        source = "Claude Opus 5.6 context 1M tokens $4 / input MTok $20 / output MTok"
        others = [card["name"], card["api_id"]]
        self.assertEqual(check_card(card, source, others), [])
        card["input_price"] = 9.0
        self.assertTrue(check_card(card, source, others))

    def test_missing_model_is_rejected(self):
        card = {"name": "Nope", "api_id": "nope", "found_on_page": False}
        self.assertTrue(check_card(card, "Claude Opus 5.6", ["Nope", "nope"]))

    def test_extract_reads_nearby_prices(self):
        text = "GPT-6.3 Astra Input price $8 / Input MTok Output price $40 / Output MTok Context window 1.05M Max output 128K tokens"
        spec = {"name": "GPT-6.3 Astra", "api_id": "gpt-6.3-astra", "family": "GPT-6", "best_for": "hard work"}
        company = {"id": "openai", "name": "OpenAI"}
        card = extract_model(text, spec, company, "https://example.com", [spec["name"], spec["api_id"]])
        self.assertTrue(card["found_on_page"])
        self.assertEqual(card["input_price"], 8.0)
        self.assertEqual(card["output_price"], 40.0)
        self.assertEqual(card["context"], "1.05M")


if __name__ == "__main__":
    unittest.main()
