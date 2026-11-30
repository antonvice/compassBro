from __future__ import annotations

import json
from hashlib import sha256
from itertools import groupby as iter_groupby
from pathlib import Path
from shutil import copytree

from fasthtml.common import *

from compass_data import IDEOLOGIES, QUESTIONS, SECTION_DESCRIPTIONS, Ideology, Question
from scoring import GROUP_TENSIONS, PAIR_TENSIONS, TRAIT_LABELS, cell_color


def brand():
    return A(
        Span(I(), I(), I(), I(), cls="brand-mark", aria_hidden="true"),
        Span("COMPASS / 64", cls="brand-name"),
        href="#top",
        cls="brand",
        aria_label="Compass 64 home",
    )


def topbar():
    return Header(
        brand(),
        Nav(
            A("How it works", href="#primer", cls="nav-link"),
            A("Explore", href="#compass", cls="nav-link"),
            A("Take the quiz ↘", href="#quiz", cls="button primary"),
            aria_label="Primary navigation",
        ),
        cls="topbar site-shell",
    )


def hero():
    return Section(
        Div(
            P("Two axes · 64 neighborhoods · zero labels forced", cls="eyebrow"),
            H1("Map the ", Span("friction", cls="highlight"), " in what you believe."),
            P(
                "Explore an interactive 8×8 political compass, then answer 50 value questions to see where your beliefs pull—and where they resist a tidy label.",
                cls="hero-copy",
            ),
            Div(
                A("Start the quiz →", href="#quiz", cls="button primary"),
                A("Explore all 64 cells", href="#compass", cls="button blue"),
                cls="hero-actions",
            ),
            Div(
                Span("~8 minutes"),
                Span("Transparent scoring"),
                Span("No account · no answer storage"),
                cls="hero-meta",
            ),
        ),
        Div(
            Span("Authority ↑", cls="axis-word top"),
            Span("Liberty ↓", cls="axis-word bottom"),
            Span("Left ←", cls="axis-word left"),
            Span("Right →", cls="axis-word right"),
            Span("?", cls="axis-center", aria_hidden="true"),
            cls="axis-poster",
            aria_label="Political compass axes: economic left to right and authority to liberty",
        ),
        id="top",
        cls="hero site-shell",
    )


def primer():
    directions = (
        ("left", "←", "Left", "Who should own wealth?", "Equality, redistribution, worker power, public goods, and less economic hierarchy."),
        ("right", "→", "Right", "Who should decide economically?", "Private property, markets, enterprise, competition, and individual economic choice."),
        ("authority", "↑", "Authority", "How much order from above?", "Stronger institutions, hierarchy, security, regulation, tradition, and collective direction."),
        ("liberty", "↓", "Liberty", "How much room from below?", "Civil liberties, decentralization, voluntary association, privacy, and skepticism of coercion."),
    )
    return Section(
        Div(
            Div(
                P("Read the axes", cls="section-kicker"),
                H2("A map, not a verdict."),
            ),
            P(
                "Horizontal is mostly economic. Vertical is mostly authority versus personal liberty. Real ideologies spill across both—and beyond them.",
            ),
            cls="section-heading",
        ),
        Div(
            *(
                Article(
                    Span(arrow, cls="arrow", aria_hidden="true"),
                    P(question, cls="mono"),
                    H3(name),
                    P(description),
                    cls=f"direction-card {css_class}",
                )
                for css_class, arrow, name, question, description in directions
            ),
            cls="direction-grid",
        ),
        id="primer",
        cls="primer site-shell",
    )


def compass_cell(ideology: Ideology):
    searchable = " ".join((ideology.name, ideology.summary, *ideology.tenets, *ideology.tags)).lower()
    return Button(
        Span(f"{ideology.row + 1}.{ideology.col + 1}", cls="cell-index"),
        H3(ideology.name),
        P(ideology.summary, cls="cell-peek"),
        Div(*(Span(tag, cls="cell-tag") for tag in ideology.tags[:2]), cls="cell-tags"),
        type="button",
        cls="ideology-cell",
        style=f"--cell-bg:{cell_color(ideology.row, ideology.col)};--tilt:{'-0.6deg' if (ideology.row + ideology.col) % 2 else '0.6deg'}",
        data_search=searchable,
        data_ideology=ideology.slug,
        aria_haspopup="dialog",
        aria_label=f"Open details for {ideology.name}",
    )


def compass():
    return Section(
        Div(
            Div(
                P("Explore the map", cls="section-kicker"),
                H2("64 political neighborhoods."),
            ),
            Div(
                Label(
                    Span("⌕", aria_hidden="true"),
                    Input(
                        id="compass-search",
                        type="search",
                        placeholder="Search: ecology, markets…",
                        autocomplete="off",
                        aria_label="Search ideologies",
                    ),
                    cls="search-wrap",
                ),
                Button("Reset", type="button", id="compass-reset", cls="button small"),
                cls="compass-toolbar",
            ),
            cls="section-heading",
        ),
        Div(
            Span("Hover, focus, or tap a cell for more"),
            Span("64 / 64 visible", id="compass-count"),
            cls="compass-note",
        ),
        Div(
            Span("Authority ↑", cls="axis-label top"),
            Span("Liberty ↓", cls="axis-label bottom"),
            Span("← Economic left", cls="axis-label left"),
            Span("Economic right →", cls="axis-label right"),
            Div(
                Div(
                    *(compass_cell(ideology) for ideology in IDEOLOGIES),
                    Div(id="compass-marker", cls="compass-marker", hidden=True, aria_label="Your quiz result"),
                    cls="compass-grid",
                ),
                cls="compass-scroll",
            ),
            cls="compass-frame",
        ),
        P("No matching ideology. Try a broader term.", id="compass-empty", cls="empty-search", hidden=True),
        Dialog(id="ideology-drawer", cls="ideology-drawer", aria_labelledby="ideology-title"),
        *(Template(ideology_detail(ideology), id=f"detail-{ideology.slug}") for ideology in IDEOLOGIES),
        id="compass",
        cls="compass-section",
    )


ANSWER_SCALE = (
    (-3, "Strongly disagree"),
    (-2, "Disagree"),
    (-1, "Slightly disagree"),
    (0, "Neutral / unsure"),
    (1, "Slightly agree"),
    (2, "Agree"),
    (3, "Strongly agree"),
)


def quiz_question(question: Question):
    return Fieldset(
        Legend(
            Span(f"{question.id:02d}", cls="question-number"),
            Span(question.prompt),
            cls="question-prompt",
        ),
        Div(
            *(
                Label(
                    Input(
                        type="radio",
                        name=f"q{question.id}",
                        value=str(value),
                        required=True,
                    ),
                    Span(Strong(f"{value:+d}" if value else "0"), label),
                    cls="answer-option",
                )
                for value, label in ANSWER_SCALE
            ),
            cls="answer-scale",
            aria_label=f"Response to statement {question.id}",
        ),
        cls="question-card",
    )


def quiz_step(section: str, questions: tuple[Question, ...], index: int, total: int):
    actions = []
    if index:
        actions.append(Button("← Previous", type="button", data_prev_step="", cls="button"))
    else:
        actions.append(Span())
    if index < total - 1:
        actions.append(Button("Next section →", type="button", data_next_step="", cls="button primary"))
    else:
        actions.append(
            Button("Calculate my coordinates", type="submit", cls="button primary")
        )
    return Section(
        Div(
            Span(f"{index + 1:02d}", cls="step-number"),
            Div(
                H3(section, tabindex="-1"),
                P(SECTION_DESCRIPTIONS[section]),
            ),
            cls="step-head",
        ),
        Div(*(quiz_question(question) for question in questions), cls="question-list"),
        P("Answer every statement in this section to continue.", cls="step-error", hidden=True, role="alert"),
        Div(*actions, cls="step-actions"),
        cls=f"quiz-step{' active' if index == 0 else ''}",
        data_step=str(index),
    )


def quiz():
    grouped = tuple(
        (section, tuple(questions))
        for section, questions in iter_groupby(QUESTIONS, key=lambda question: question.section)
    )
    return Section(
        Div(
            P("Find your coordinates", cls="section-kicker"),
            H2("50 statements. No party labels."),
            P(
                "Use the full scale. Neutral is valid; it just adds no pull. The result shows the strongest signals, nearby cells, and tensions worth unpacking.",
            ),
            cls="section-heading",
        ),
        Noscript(P("Enable JavaScript to take the quiz and open ideology details.")),
        Form(
            Div(
                Div(Div(id="quiz-progress", cls="quiz-progress-bar"), cls="quiz-progress-track"),
                Span("0 / 50 answered", id="quiz-progress-label", cls="quiz-progress-label"),
                cls="quiz-progress-wrap",
            ),
            *(quiz_step(section, questions, index, len(grouped)) for index, (section, questions) in enumerate(grouped)),
            P(
                "Your browser calculates your result locally. Answers stay on this page and clear when you retake the quiz or reload.",
                cls="quiz-privacy",
            ),
            id="compass-quiz",
            method="dialog",
            autocomplete="off",
            novalidate=True,
        ),
        Div(id="quiz-result", cls="result-panel", aria_live="polite"),
        id="quiz",
        cls="quiz-section site-shell",
    )


def result_coordinates():
    return Div(
        Span(cls="coordinate-badge", data_economic=""),
        Span(cls="coordinate-badge", data_authority=""),
        cls="coordinate-badges",
    )


def result_map(label=""):
    return Div(
        Span(label, cls="result-map-dot"),
        cls="result-map",
        role="img",
    )


def shared_result_template():
    return Template(Article(
        Div(
            Div(
                H2("Shared compass result", tabindex="-1"),
                result_coordinates(),
                cls="shared-result-heading",
            ),
            result_map(),
            Div(
                H3("Closest ideologies"),
                Ol(cls="nearest-list"),
                Div(
                    Button("View on the 8×8 compass", type="button", cls="button blue small", data_show_compass=""),
                    Button("Copy result link", type="button", cls="button small", data_copy_link=""),
                    cls="result-actions",
                ),
                cls="shared-result-details",
            ),
            cls="result-hero shared-result-hero",
        ),
        cls="result-card",
    ), id="shared-result-template")


def results_template():
    return Template(Article(
        Div(
            Div(
                P(cls="stamp"),
                H3(tabindex="-1"),
                P(
                    "Your coordinate is closest to ", Strong(), " on this illustrative grid.",
                    cls="result-lede",
                ),
                result_coordinates(),
            ),
            result_map("YOU"),
            cls="result-hero",
        ),
        Div(
            Section(
                H4("Why you landed here"),
                P(data_explanation=""),
                P(cls="drawer-caveat"),
                cls="result-block",
            ),
            Section(
                H4("Closest on this map"),
                Ol(cls="nearest-list"),
                cls="result-block",
            ),
            Section(
                H4("Secondary signals"),
                Div(cls="trait-cloud"),
                H4("Biggest coordinate pulls", style="margin-top:26px"),
                Ul(cls="signal-list"),
                cls="result-block",
            ),
            Section(
                H4("Tensions worth unpacking"),
                Ul(cls="tension-list"),
                cls="result-block",
            ),
            cls="result-body",
        ),
        Footer(
            P(
                "Illustrative result only. Two axes cannot represent every political tradition, and several placements in the 8×8 source map are editorial or contested.",
                cls="result-disclaimer",
            ),
            Div(
                Button("Copy result link", type="button", cls="button primary small", data_copy_link=""),
                Button("Plot on full map", type="button", cls="button blue small", data_show_compass=""),
                Button("Copy summary", type="button", cls="button small", data_copy_result=""),
                Button("Retake", type="button", cls="button pink small", data_restart_quiz=""),
                cls="result-actions",
            ),
            cls="result-footer",
        ),
        cls="result-card",
    ), id="result-template")


def about():
    return Section(
        Div(
            H2("Useful simplification. Dangerous certainty."),
            P(
                "This project turns the supplied 8×8 image into an explorable interface. The quiz is transparent and deterministic, but it is not psychometrically validated. Immigration, ecology, technology, religion, justice, and metaethics become secondary signals because forcing them onto two axes would pretend to more precision than the model has.",
            ),
            cls="site-shell",
        ),
        cls="about-strip",
    )


def ideology_detail(ideology: Ideology):
    return Article(
        Div(
            Div(
                P(f"Cell {ideology.row + 1}.{ideology.col + 1} · x {ideology.x:+.2f} · y {ideology.y:+.2f}", cls="stamp"),
                H2(ideology.name, id="ideology-title"),
            ),
            Button("×", type="button", cls="icon-button", data_close_drawer="", aria_label="Close ideology details"),
            cls="drawer-head",
        ),
        P(ideology.summary, cls="drawer-summary"),
        Ul(*(Li(tenet) for tenet in ideology.tenets), cls="tenet-list"),
        P(
            ideology.caveat
            or "Placement is approximate and contested; use this cell as a reading prompt, not a complete definition.",
            cls="drawer-caveat",
        ),
        cls="drawer-card",
        style=f"--drawer-bg:{cell_color(ideology.row, ideology.col)}",
    )


def quiz_data():
    return {
        "questions": [
            dict(id=q.id, prompt=q.prompt, x=q.x_weight, y=q.y_weight, facets=q.facets) for q in QUESTIONS
        ],
        "ideologies": [
            dict(slug=i.slug, name=i.name, summary=i.summary, x=i.x, y=i.y, color=cell_color(i.row, i.col))
            for i in IDEOLOGIES
        ],
        "traitLabels": TRAIT_LABELS,
        "groupTensions": GROUP_TENSIONS,
        "pairTensions": PAIR_TENSIONS,
    }


def build():
    root = Path(__file__).resolve().parent
    output = root / "dist"
    static = root / "static"
    digest = sha256()
    for asset in sorted(path for path in static.rglob("*") if path.is_file()):
        digest.update(asset.relative_to(static).as_posix().encode())
        digest.update(asset.read_bytes())
    asset_dir = f"assets/{digest.hexdigest()[:12]}"
    copytree(static, output / asset_dir, dirs_exist_ok=True)
    data = json.dumps(quiz_data(), ensure_ascii=False).replace("<", "\\u003c")
    page = Html(
        Head(
            Meta(charset="utf-8"),
            Meta(name="viewport", content="width=device-width, initial-scale=1"),
            Meta(name="description", content="Explore an 8×8 political compass and map your values with a 50-question quiz."),
            Title("Compass / 64 — map the friction in what you believe"),
            Link(rel="icon", href=f"./{asset_dir}/favicon.svg", type="image/svg+xml"),
            Link(rel="stylesheet", href=f"./{asset_dir}/styles.css"),
            Script(src=f"./{asset_dir}/app.js", type="module"),
        ),
        Body(
            A("Skip to the compass", href="#compass", cls="skip-link"),
            topbar(),
            Main(
                Section(id="shared-result", cls="result-panel site-shell", hidden=True),
                hero(), primer(), compass(), quiz(), about(),
            ),
            Footer(Div("Compass / 64 · exploratory, transparent, and intentionally debatable", cls="site-shell")),
            results_template(),
            shared_result_template(),
            Script(NotStr(data), id="quiz-data", type="application/json"),
        ),
        lang="en",
    )
    (output / "index.html").write_text("<!doctype html>\n" + to_xml(page), encoding="utf-8")


if __name__ == "__main__":
    build()
