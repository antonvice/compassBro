import re
import unittest
from math import dist

from compass_data import IDEOLOGIES, QUESTIONS
from scoring import cell_color, detect_tensions, score_answers


class CompassDataTests(unittest.TestCase):
    def test_compass_has_one_ideology_at_each_of_64_coordinates(self):
        self.assertEqual(len(IDEOLOGIES), 64)
        self.assertEqual(len({ideology.slug for ideology in IDEOLOGIES}), 64)
        self.assertEqual(
            {(ideology.row, ideology.col) for ideology in IDEOLOGIES},
            {(row, col) for row in range(8) for col in range(8)},
        )

        for ideology in IDEOLOGIES:
            with self.subTest(ideology=ideology.slug):
                self.assertEqual(ideology.x, -8.75 + ideology.col * 2.5)
                self.assertEqual(ideology.y, 8.75 - ideology.row * 2.5)

    def test_quiz_has_50_nonempty_sequential_prompts(self):
        self.assertEqual(len(QUESTIONS), 50)
        self.assertEqual([question.id for question in QUESTIONS], list(range(1, 51)))
        self.assertTrue(all(question.prompt.strip() for question in QUESTIONS))
        self.assertTrue(all(question.section.strip() for question in QUESTIONS))


class ScoringTests(unittest.TestCase):
    def test_all_neutral_answers_land_at_center(self):
        result = score_answers({question.id: 0 for question in QUESTIONS})

        self.assertEqual((result.x, result.y), (0.0, 0.0))
        self.assertEqual(result.answered, 50)
        self.assertEqual(result.economic_label, "near the center")
        self.assertEqual(result.authority_label, "near the center")
        self.assertFalse(result.traits)
        self.assertFalse(result.tensions)
        self.assertFalse(result.signals)

    def test_all_strong_answer_sets_stay_within_axis_bounds(self):
        for answer in (-3, 3):
            with self.subTest(answer=answer):
                result = score_answers({question.id: answer for question in QUESTIONS})
                self.assertLessEqual(-10, result.x)
                self.assertLessEqual(result.x, 10)
                self.assertLessEqual(-10, result.y)
                self.assertLessEqual(result.y, 10)
                self.assertEqual(result.answered, 50)

    def test_weighted_prompts_pull_in_expected_axis_directions(self):
        left = score_answers({1: 3})
        right = score_answers({2: 3})
        authority = score_answers({9: 3})
        liberty = score_answers({11: 3})

        self.assertLess(left.x, 0)
        self.assertGreater(right.x, 0)
        self.assertGreater(authority.y, 0)
        self.assertLess(liberty.y, 0)
        self.assertIn("left", left.economic_label)
        self.assertIn("right", right.economic_label)
        self.assertIn("authority-oriented", authority.authority_label)
        self.assertIn("liberty-oriented", liberty.authority_label)

    def test_result_returns_three_nearest_cells_in_distance_order(self):
        result = score_answers({1: 2, 9: 1})

        self.assertEqual(len(result.nearest), 3)
        self.assertEqual(len({ideology.slug for ideology in result.nearest}), 3)
        distances = [dist((result.x, result.y), (item.x, item.y)) for item in result.nearest]
        self.assertEqual(distances, sorted(distances))

    def test_tension_detection_requires_agreement_with_both_prompts(self):
        tensions = detect_tensions({31: 2, 32: 2})

        self.assertEqual(len(tensions), 1)
        self.assertIn("competition and cooperation", tensions[0])
        self.assertEqual(detect_tensions({31: 1, 32: 3}), ())


class CellColorTests(unittest.TestCase):
    def test_cell_colors_are_valid_unique_hex_values_with_expected_corners(self):
        colors = {
            (row, col): cell_color(row, col)
            for row in range(8)
            for col in range(8)
        }

        self.assertEqual(len(set(colors.values())), 64)
        self.assertTrue(all(re.fullmatch(r"#[0-9a-f]{6}", color) for color in colors.values()))
        self.assertEqual(colors[(0, 0)], "#ff777e")
        self.assertEqual(colors[(0, 7)], "#80c3ff")
        self.assertEqual(colors[(7, 0)], "#ffde69")
        self.assertEqual(colors[(7, 7)], "#89e48a")


if __name__ == "__main__":
    unittest.main()
