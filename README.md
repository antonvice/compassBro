# Compass / 64

An interactive 8×8 political compass and 50-question quiz. FastHTML generates the static site. The browser scores the quiz locally, and answers are never sent to a server.

## Build and preview

```bash
uv run --locked python main.py
uv run --locked python -m http.server 5001 --directory dist
```

Open <http://localhost:5001>. The live site is published to [GitHub Pages](https://antonvice.github.io/compassBro/) on pushes to `main`.

## Test it

```bash
uv run --locked python -m unittest discover -s tests -v
```

The scorer parity test uses Node.js to compare browser results with the original Python scoring rules.

## How the quiz works

- Economic `x`: `-10` left to `+10` right.
- Authority `y`: `-10` liberty to `+10` authority.
- Each axis is the normalized weighted sum of the relevant answers.
- Non-axis questions become secondary signals such as ecology, privacy, technology, cosmopolitanism, and justice.
- The closest three cell centers are reported as neighborhoods, not identity labels.
- Opposing strong answers are described as tensions to examine, not diagnoses.

The source map is intentionally illustrative. Several ideology placements are contested, and a two-axis quiz is not a validated political-science instrument.
