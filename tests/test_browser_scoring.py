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
    def run_node(self, script, data):
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            cwd=Path(__file__).resolve().parents[1],
            input=json.dumps(data),
            text=True,
            capture_output=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return completed.stdout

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
        results = json.loads(self.run_node(script, {"data": quiz_data(), "cases": cases}))
        for index, (answers, browser) in enumerate(zip(cases, results, strict=True)):
            with self.subTest(case=index):
                python = score_answers(answers)
                expected = asdict(python)
                expected["nearest"] = [item.slug for item in python.nearest]
                for field in ("economic_label", "authority_label", "cell_fit"):
                    prefix, suffix = field.split("_")
                    expected[prefix + suffix.title()] = expected.pop(field)
                self.assertEqual(browser, json.loads(json.dumps(expected)))

    def test_shared_link_reconstructs_only_the_position(self):
        self.run_node("""
            import assert from 'node:assert/strict';
            import { readFileSync } from 'node:fs';
            import { describePosition, scoreAnswers } from './static/scoring.mjs';
            import { resultLink, sharedCoordinates } from './static/share.mjs';
            const data = JSON.parse(readFileSync(0, 'utf8'));
            const base = 'https://antonvice.github.io/compassBro/';
            const answers = new Map(data.questions.map(({ id }) => [id, 1]));
            const score = scoreAnswers(answers, data);
            const shared = resultLink(base + '?q1=3#quiz', score);
            assert.equal(shared, base + '#result=-0.9,0.5');
            const { x, y } = sharedCoordinates(new URL(shared).hash);
            assert.deepEqual({ x, y }, { x: score.x, y: score.y });
            assert.deepEqual(describePosition(x, y, data.ideologies).nearest, score.nearest);
            assert.deepEqual(sharedCoordinates('#result=-10.0,10.0'), { x: -10, y: 10 });
            for (const hash of ['', '#quiz', '#result=10.1,0.0', '#result=0.0,-11.0',
                                '#result=NaN,0.0', '#result=0.0,0.0&q1=3']) {
                assert.equal(sharedCoordinates(hash), null);
            }
        """, quiz_data())
