import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import simon_game


class SimonGameWebTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.score_file_patch = patch.object(
            simon_game, "SCORE_FILE", Path(self.temp_dir.name) / "scores.json"
        )
        self.score_file_patch.start()
        simon_game.app.config["TESTING"] = True
        self.client = simon_game.app.test_client()

    def tearDown(self):
        self.score_file_patch.stop()
        self.temp_dir.cleanup()

    def test_game_sequence_and_leaderboard(self):
        with patch.object(simon_game.random, "choice", side_effect=["red", "blue"]):
            started = self.client.post("/api/start").get_json()
            self.assertEqual(started["sequence"], ["red"])
            self.client.post("/api/ready")

            correct = self.client.post("/api/guess/red").get_json()
            self.assertTrue(correct["round_complete"])
            self.assertEqual(correct["score"], 1)
            self.assertEqual(correct["sequence"], ["red", "blue"])

            self.client.post("/api/ready")
            game_over = self.client.post("/api/guess/green").get_json()
            self.assertTrue(game_over["game_over"])
            self.assertEqual(game_over["high_score"], 1)

        leaderboard = self.client.get("/api/scores").get_json()
        self.assertEqual(leaderboard, {"scores": [1], "high_score": 1})

    def test_game_page_is_served(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Keep the", response.data)


if __name__ == "__main__":
    unittest.main()