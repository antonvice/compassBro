from __future__ import annotations

from dataclasses import dataclass
from math import dist

from compass_data import IDEOLOGIES, QUESTIONS, Ideology


@dataclass(frozen=True)
class QuizResult:
    x: float
    y: float
    answered: int
    nearest: tuple[Ideology, ...]
    traits: tuple[tuple[str, float], ...]
    tensions: tuple[str, ...]
    signals: tuple[str, ...]
    headline: str
    economic_label: str
    authority_label: str
    cell_fit: str


TRAIT_LABELS = {
    "pluralism": ("Pluralist", "Tradition-oriented"),
    "cosmopolitanism": ("Cosmopolitan", "Sovereignty-oriented"),
    "tech_optimism": ("Tech-optimist", "Tech-cautious"),
    "ecology": ("Ecology-first", "Growth-first"),
    "rehabilitation": ("Rehabilitative justice", "Punitive justice"),
    "cooperation": ("Cooperation-first", "Competition-first"),
    "moral_subjectivism": ("Moral pluralist", "Moral objectivist"),
    "long_termism": ("Long-term focused", "Present focused"),
    "decentralization": ("Decentralist", "Centralist"),
    "security": ("Security-first", "Liberty-first"),
    "secularism": ("Secular government", "Religion-friendly government"),
    "evidence_orientation": ("Evidence-oriented", "Tradition-oriented"),
    "enhancement": ("Human-enhancement friendly", "Enhancement-cautious"),
    "privacy": ("Privacy-first", "Convenience / security-first"),
    "post_scarcity": ("Post-scarcity minded", "Scarcity-realist"),
}


def _clamp(value: float, low: float = -10, high: float = 10) -> float:
    return min(high, max(low, value))


def _axis_score(answers: dict[int, int], weight_name: str) -> float:
    weighted = 0.0
    maximum = 0.0
    for question in QUESTIONS:
        if question.id not in answers:
            continue
        weight = getattr(question, weight_name)
        weighted += answers[question.id] * weight
        maximum += 3 * abs(weight)
    return round(_clamp(10 * weighted / maximum), 1) if maximum else 0.0


def _trait_scores(answers: dict[int, int]) -> tuple[tuple[str, float], ...]:
    totals: dict[str, float] = {}
    maxima: dict[str, float] = {}
    for question in QUESTIONS:
        if question.id not in answers:
            continue
        for facet, weight in question.facets:
            totals[facet] = totals.get(facet, 0.0) + answers[question.id] * weight
            maxima[facet] = maxima.get(facet, 0.0) + 3 * abs(weight)

    scored = []
    for facet, total in totals.items():
        score = round(_clamp(10 * total / maxima[facet]), 1) if maxima[facet] else 0.0
        if abs(score) < 2.0:
            continue
        positive, negative = TRAIT_LABELS.get(facet, (facet.replace("_", " ").title(), f"Low {facet}"))
        scored.append((positive if score >= 0 else negative, score))
    return tuple(sorted(scored, key=lambda item: abs(item[1]), reverse=True)[:5])


def _average_agreement(answers: dict[int, int], ids: tuple[int, ...]) -> float:
    values = [answers[i] for i in ids if i in answers]
    return sum(values) / len(values) if values else 0.0


def detect_tensions(answers: dict[int, int]) -> tuple[str, ...]:
    tensions: list[str] = []
    groups = (
        (
            (4, 8, 31),
            (1, 5, 7, 27, 43),
            "You favor both market competition and strong social or regulatory guarantees—a mixed-economy impulse rather than a clean left/right package.",
        ),
        (
            (11, 16, 33, 45),
            (10, 12, 14, 15, 46),
            "You strongly protect personal autonomy while also accepting meaningful powers for order or safety. The unresolved question is where your emergency line sits.",
        ),
        (
            (33, 44),
            (3, 27, 43),
            "You are drawn to decentralization but also to centrally guaranteed public outcomes. You may care more about results than one fixed level of government.",
        ),
        (
            (18, 29),
            (19, 28, 30),
            "You combine international solidarity with sovereignty, cultural continuity, or defense priorities—a cosmopolitan outlook with national guardrails.",
        ),
        (
            (21, 22, 23, 41, 42),
            (25,),
            "You are optimistic about technology while placing a hard value on privacy. Your politics may hinge on who controls the tools, not whether they exist.",
        ),
    )
    for first, second, message in groups:
        if _average_agreement(answers, first) >= 1.5 and _average_agreement(answers, second) >= 1.5:
            tensions.append(message)

    explicit = (
        (31, 32, "You endorsed both competition and cooperation as producing the best outcomes; context probably matters more to you than a single rule."),
        (33, 34, "You trust both personal judgment and expert influence. That suggests a tension about when expertise should override consent."),
        (35, 36, "You prioritized both freedom and equality. That is a real value tradeoff, not necessarily an inconsistency."),
        (37, 38, "You supported both rehabilitation and harsher sentencing, pointing to different instincts for different kinds of harm."),
        (40, 45, "You preferred a highly ordered society while also treating individual rights as nearly inviolable."),
        (45, 46, "You treated individual rights as nearly inviolable and also allowed collective needs to outweigh them."),
        (47, 48, "You described moral values as both objective and subjective—possibly separating core duties from personal or cultural judgments."),
    )
    for first, second, message in explicit:
        if answers.get(first, 0) >= 2 and answers.get(second, 0) >= 2:
            tensions.append(message)

    return tuple(dict.fromkeys(tensions))[:4]


def _axis_label(value: float, negative: str, positive: str) -> str:
    magnitude = abs(value)
    if magnitude < 1:
        return "near the center"
    degree = "slightly" if magnitude < 3 else "moderately" if magnitude < 6 else "strongly"
    return f"{degree} {negative if value < 0 else positive}"


def _headline(x: float, y: float) -> str:
    horizontal = "Left" if x < -1 else "Right" if x > 1 else "Economic center"
    vertical = "liberty-minded" if y < -1 else "authority-minded" if y > 1 else "institutionally balanced"
    return f"{vertical.capitalize()} {horizontal.lower()}"


def _cell_fit(x: float, y: float) -> str:
    boundaries = (-7.5, -5, -2.5, 0, 2.5, 5, 7.5)
    gap = min(min(abs(x - boundary), abs(y - boundary)) for boundary in boundaries)
    if gap < 0.35:
        return "Right on a cell boundary—neighboring labels matter almost equally."
    if gap < 0.85:
        return "Near a cell edge—read the closest few ideologies as a cluster."
    return "Comfortably inside one grid cell, within the limits of this simplified map."


def _nearest(x: float, y: float, count: int = 3) -> tuple[Ideology, ...]:
    ranked = sorted(
        IDEOLOGIES,
        key=lambda ideology: dist((x, y), (ideology.x, ideology.y)),
    )
    return tuple(ranked[:count])


def _signals(answers: dict[int, int]) -> tuple[str, ...]:
    candidates = []
    for question in QUESTIONS:
        answer = answers.get(question.id, 0)
        pull = abs(answer) * (abs(question.x_weight) + abs(question.y_weight))
        if answer and pull:
            verb = "Agreed" if answer > 0 else "Disagreed"
            candidates.append((pull, abs(answer), question.id, f"{verb}: {question.prompt}"))
    candidates.sort(reverse=True)
    return tuple(item[3] for item in candidates[:4])


def score_answers(answers: dict[int, int]) -> QuizResult:
    cleaned = {
        question_id: max(-3, min(3, int(value)))
        for question_id, value in answers.items()
        if 1 <= int(question_id) <= len(QUESTIONS)
    }
    x = _axis_score(cleaned, "x_weight")
    y = _axis_score(cleaned, "y_weight")
    return QuizResult(
        x=x,
        y=y,
        answered=len(cleaned),
        nearest=_nearest(x, y),
        traits=_trait_scores(cleaned),
        tensions=detect_tensions(cleaned),
        signals=_signals(cleaned),
        headline=_headline(x, y),
        economic_label=_axis_label(x, "left", "right"),
        authority_label=_axis_label(y, "liberty-oriented", "authority-oriented"),
        cell_fit=_cell_fit(x, y),
    )


def cell_color(row: int, col: int) -> str:
    corners = {
        "tl": (255, 93, 102),
        "tr": (104, 184, 255),
        "bl": (255, 216, 77),
        "br": (115, 223, 116),
    }
    x, y = col / 7, row / 7
    rgb = []
    for channel in range(3):
        top = corners["tl"][channel] * (1 - x) + corners["tr"][channel] * x
        bottom = corners["bl"][channel] * (1 - x) + corners["br"][channel] * x
        value = (top * (1 - y) + bottom * y) * 0.84 + 255 * 0.16
        rgb.append(round(value))
    return "#" + "".join(f"{channel:02x}" for channel in rgb)
