import json
import random
import subprocess
import unittest
from dataclasses import asdict
from pathlib import Path

from compass_data import QUESTIONS
from main import quiz_data
from scoring import score_answers


class BrowserScoringTests(unittest.TestCase):
    def test_browser_scores_match_python(self):
        rng = random.Random(64)
        cases = [
            {},
            {1: 3, 11: 3},
            {2: 3, 9: 3},
            {31: 2, 32: 2},
            {31: 1, 32: 3},
            *({q.id: answer for q in QUESTIONS} for answer in (-3, 0, 1, 3)),
            *({q.id: rng.randint(-3, 3) for q in QUESTIONS} for _ in range(100)),
        ]
        script = """
            import { readFileSync } from 'node:fs';
            import { scoreAnswers } from './static/scoring.mjs';
            const { data, cases } = JSON.parse(readFileSync(0, 'utf8'));
            console.log(JSON.stringify(cases.map((answers) => {
                const result = scoreAnswers(new Map(Object.entries(answers).map(([id, value]) => [Number(id), value])), data);
                return { ...result, nearest: result.nearest.map(({ slug }) => slug) };
            })));
        """
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=Path(__file__).resolve().parents[1],
            input=json.dumps({"data": quiz_data(), "cases": cases}),
            text=True,
            capture_output=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        results = json.loads(completed.stdout)
        for index, (answers, browser) in enumerate(zip(cases, results, strict=True)):
            with self.subTest(case=index):
                python = score_answers(answers)
                expected = asdict(python)
                expected["nearest"] = [item.slug for item in python.nearest]
                for field in ("economic_label", "authority_label", "cell_fit"):
                    prefix, suffix = field.split("_")
                    expected[prefix + suffix.title()] = expected.pop(field)
                self.assertEqual(browser, json.loads(json.dumps(expected)))
