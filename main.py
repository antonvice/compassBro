from __future__ import annotations

from itertools import groupby as iter_groupby

from fasthtml.common import *

from compass_data import IDEOLOGIES, QUESTIONS, SECTION_DESCRIPTIONS, Ideology, Question
from scoring import QuizResult, cell_color, score_answers


app, rt = fast_app(
    pico=False,
    static_path="static",
    hdrs=(
        Meta(charset="utf-8"),
        Meta(name="viewport", content="width=device-width, initial-scale=1"),
        Meta(
            name="description",
            content="Explore 64 political neighborhoods and map your values with a transparent 50-question quiz.",
        ),
        Link(rel="icon", href="/favicon.svg", type="image/svg+xml"),
        Link(rel="stylesheet", href="/styles.css"),
        Script(src="/app.js", defer=True),
    ),
)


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
        hx_get=f"/ideology/{ideology.slug}",
        hx_target="#ideology-drawer",
        hx_swap="innerHTML",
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
                Div(*(compass_cell(ideology) for ideology in IDEOLOGIES), cls="compass-grid"),
                Div(id="compass-marker", cls="compass-marker", hidden=True, aria_label="Your quiz result"),
                cls="compass-scroll",
            ),
            cls="compass-frame",
        ),
        P("No matching ideology. Try a broader term.", id="compass-empty", cls="empty-search", hidden=True),
        Div(id="ideology-drawer", cls="ideology-drawer", role="dialog", aria_modal="true", aria_live="polite"),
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
            Button(
                Span("Calculate my coordinates"),
                Span("Working…", cls="htmx-indicator", id="quiz-spinner"),
                type="submit",
                cls="button primary",
            )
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
        Form(
            Div(
                Div(Div(id="quiz-progress", cls="quiz-progress-bar"), cls="quiz-progress-track"),
                Span("0 / 50 answered", id="quiz-progress-label", cls="quiz-progress-label"),
                cls="quiz-progress-wrap",
            ),
            *(quiz_step(section, questions, index, len(grouped)) for index, (section, questions) in enumerate(grouped)),
            P(
                "Privacy: the server calculates this response in memory and does not save answers. This is an exploratory model, not a validated political-science instrument.",
                cls="quiz-privacy",
            ),
            id="compass-quiz",
            method="post",
            action="/results",
            hx_post="/results",
            hx_target="#quiz-result",
            hx_swap="innerHTML",
            hx_indicator="#quiz-spinner",
        ),
        Div(id="quiz-result", cls="result-panel", aria_live="polite"),
        id="quiz",
        cls="quiz-section site-shell",
    )


def result_explanation(result: QuizResult) -> str:
    if abs(result.x) < 1:
        economic = "Your economic answers nearly cancel: market freedom and collective provision have comparable pull."
    elif result.x < 0:
        economic = "Public guarantees, economic equality, regulation, or worker power outweighed your market-oriented answers."
    else:
        economic = "Markets, private property, competition, or limits on redistribution outweighed your economically egalitarian answers."

    if abs(result.y) < 1:
        vertical = "On power and freedom, your answers sit close to the midpoint."
    elif result.y < 0:
        vertical = "Civil liberty, privacy, autonomy, and decentralization outweighed order-first uses of authority."
    else:
        vertical = "Order, security, hierarchy, or coordinated public power outweighed your liberty-first answers."
    return f"{economic} {vertical}"


def results_panel(result: QuizResult):
    closest = result.nearest[0]
    traits = result.traits or (("No strong secondary tilt", 0.0),)
    tensions = result.tensions or (
        "No sharp opposing pulls crossed the quiz threshold. That means the selected answers were directionally compatible—not that one label captures everything.",
    )
    x_percent = (result.x + 10) * 5
    y_percent = (10 - result.y) * 5
    share_text = (
        f"My Compass / 64 result: Economic {result.x:+.1f}, Authority {result.y:+.1f}. "
        f"Closest on this simplified map: {', '.join(item.name for item in result.nearest)}."
    )
    return Article(
        Div(
            Div(
                P(f"{result.answered} / 50 answers mapped", cls="stamp"),
                H3(result.headline),
                P(
                    f"Your coordinate is closest to {closest.name} on this illustrative grid. Treat that as a neighborhood, not an identity assignment.",
                    cls="result-lede",
                ),
                Div(
                    Span(f"Economic {result.x:+.1f} · {result.economic_label}", cls="coordinate-badge"),
                    Span(f"Authority {result.y:+.1f} · {result.authority_label}", cls="coordinate-badge"),
                    cls="coordinate-badges",
                ),
            ),
            Div(
                Span("YOU", cls="result-map-dot"),
                cls="result-map",
                style=f"--dot-x:{x_percent:.1f}%;--dot-y:{y_percent:.1f}%",
                role="img",
                aria_label=f"Result plotted at economic {result.x:+.1f}, authority {result.y:+.1f}",
            ),
            cls="result-hero",
            style=f"--result-bg:{cell_color(closest.row, closest.col)}",
        ),
        Div(
            Section(
                H4("Why you landed here"),
                P(result_explanation(result)),
                P(result.cell_fit, cls="drawer-caveat"),
                cls="result-block",
            ),
            Section(
                H4("Closest on this map"),
                Ol(
                    *(
                        Li(
                            Span(str(index), cls="nearest-rank"),
                            Span(Strong(ideology.name), Small(ideology.summary)),
                            cls="nearest-item",
                            style=f"--item-bg:{cell_color(ideology.row, ideology.col)}",
                        )
                        for index, ideology in enumerate(result.nearest, 1)
                    ),
                    cls="nearest-list",
                ),
                cls="result-block",
            ),
            Section(
                H4("Secondary signals"),
                Div(
                    *(
                        Span(
                            f"{label} {abs(score):.1f}" if score else label,
                            cls="trait",
                            style=f"--trait-bg:{'#73df74' if score >= 0 else '#ff9fce'}",
                        )
                        for label, score in traits
                    ),
                    cls="trait-cloud",
                ),
                H4("Biggest coordinate pulls", style="margin-top:26px"),
                Ul(*(Li(signal) for signal in result.signals), cls="signal-list"),
                cls="result-block",
            ),
            Section(
                H4("Tensions worth unpacking"),
                Ul(*(Li(tension) for tension in tensions), cls="tension-list"),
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
                Button("Plot on full map", type="button", cls="button blue small", data_show_compass=""),
                Button("Copy summary", type="button", cls="button small", data_copy_result=""),
                Button("Retake", type="button", cls="button pink small", data_restart_quiz=""),
                cls="result-actions",
            ),
            cls="result-footer",
        ),
        cls="result-card",
        data_result_coordinates="",
        data_x=str(result.x),
        data_y=str(result.y),
        data_share_text=share_text,
    )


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


@rt("/")
def get():
    return (
        Title("Compass / 64 — map the friction in what you believe"),
        A("Skip to the compass", href="#compass", cls="skip-link"),
        topbar(),
        Main(hero(), primer(), compass(), quiz(), about()),
        Footer(Div("Compass / 64 · exploratory, transparent, and intentionally debatable", cls="site-shell")),
    )


@rt("/ideology/{slug}")
def get(slug: str):
    ideology = next((item for item in IDEOLOGIES if item.slug == slug), None)
    if ideology is None:
        return Div(
            Button("×", type="button", cls="icon-button", data_close_drawer="", aria_label="Close"),
            P("That ideology cell was not found."),
            cls="drawer-card",
        )
    return Article(
        Div(
            Div(
                P(f"Cell {ideology.row + 1}.{ideology.col + 1} · x {ideology.x:+.2f} · y {ideology.y:+.2f}", cls="stamp"),
                H2(ideology.name),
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


@rt("/results")
async def post(req):
    form = await req.form()
    answers = {
        int(key[1:]): int(value)
        for key, value in form.items()
        if key.startswith("q") and key[1:].isdigit() and str(value).lstrip("-").isdigit()
    }
    return results_panel(score_answers(answers))


serve()
