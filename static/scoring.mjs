function normalize(total, maximum) {
  if (!maximum) return 0;
  const value = Math.max(-10, Math.min(10, 10 * total / maximum));
  // Match Python's one-decimal rounding at exact binary midpoints (.25 and .75).
  if (Math.abs(value % 0.5) === 0.25) {
    const lower = Math.floor(value * 10);
    return (lower + (lower % 2 !== 0 ? 1 : 0)) / 10;
  }
  return Number(value.toFixed(1));
}

function axisScore(questions, answers, axis) {
  let total = 0;
  let maximum = 0;
  for (const question of questions) {
    if (!answers.has(question.id)) continue;
    total += answers.get(question.id) * question[axis];
    maximum += 3 * Math.abs(question[axis]);
  }
  return normalize(total, maximum);
}

function traitScores(questions, answers, labels) {
  const facets = new Map();
  for (const question of questions) {
    if (!answers.has(question.id)) continue;
    for (const [facet, weight] of question.facets) {
      const [total, maximum] = facets.get(facet) ?? [0, 0];
      facets.set(facet, [total + answers.get(question.id) * weight, maximum + 3 * Math.abs(weight)]);
    }
  }
  return [...facets]
    .map(([facet, [total, maximum]]) => {
      const score = normalize(total, maximum);
      return [labels[facet][score < 0 ? 1 : 0], score];
    })
    .filter(([, score]) => Math.abs(score) >= 2)
    .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
    .slice(0, 5);
}

function detectTensions(answers, groupRules, pairRules) {
  const average = (ids) => {
    const values = ids.filter((id) => answers.has(id)).map((id) => answers.get(id));
    return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : 0;
  };
  const matches = new Set();
  for (const [first, second, message] of groupRules) {
    if (average(first) >= 1.5 && average(second) >= 1.5) matches.add(message);
  }
  for (const [first, second, message] of pairRules) {
    if (answers.get(first) >= 2 && answers.get(second) >= 2) matches.add(message);
  }
  return [...matches].slice(0, 4);
}

function strongestSignals(questions, answers) {
  return questions
    .map(({ id, x, y, prompt }) => {
      const answer = answers.get(id) ?? 0;
      return { id, answer, pull: Math.abs(answer) * (Math.abs(x) + Math.abs(y)), prompt };
    })
    .filter(({ pull }) => pull > 0)
    .sort((a, b) => b.pull - a.pull || Math.abs(b.answer) - Math.abs(a.answer) || b.id - a.id)
    .slice(0, 4)
    .map(({ answer, prompt }) => `${answer > 0 ? "Agreed" : "Disagreed"}: ${prompt}`);
}

function axisLabel(value, negative, positive) {
  const magnitude = Math.abs(value);
  if (magnitude < 1) return "near the center";
  const degree = magnitude < 3 ? "slightly" : magnitude < 6 ? "moderately" : "strongly";
  return `${degree} ${value < 0 ? negative : positive}`;
}

function cellFit(x, y) {
  const boundaries = [-7.5, -5, -2.5, 0, 2.5, 5, 7.5];
  const gap = Math.min(...boundaries.map((boundary) => Math.min(Math.abs(x - boundary), Math.abs(y - boundary))));
  if (gap < 0.35) return "Right on a cell boundary—neighboring labels matter almost equally.";
  if (gap < 0.85) return "Near a cell edge—read the closest few ideologies as a cluster.";
  return "Comfortably inside one grid cell, within the limits of this simplified map.";
}

export function describePosition(x, y, ideologies) {
  const horizontal = x < -1 ? "left" : x > 1 ? "right" : "economic center";
  const vertical = y < -1 ? "Liberty-minded" : y > 1 ? "Authority-minded" : "Institutionally balanced";
  const distance = (ideology) => (x - ideology.x) ** 2 + (y - ideology.y) ** 2;
  return {
    x, y,
    nearest: [...ideologies].sort((a, b) => distance(a) - distance(b)).slice(0, 3),
    headline: `${vertical} ${horizontal}`,
    economicLabel: axisLabel(x, "left", "right"),
    authorityLabel: axisLabel(y, "liberty-oriented", "authority-oriented"),
    cellFit: cellFit(x, y),
  };
}

export function scoreAnswers(answers, data) {
  const { questions, ideologies, traitLabels, groupTensions, pairTensions } = data;
  const x = axisScore(questions, answers, "x");
  const y = axisScore(questions, answers, "y");
  return {
    ...describePosition(x, y, ideologies),
    answered: answers.size,
    traits: traitScores(questions, answers, traitLabels),
    tensions: detectTensions(answers, groupTensions, pairTensions),
    signals: strongestSignals(questions, answers),
  };
}
