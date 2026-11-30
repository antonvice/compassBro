# Compass / 64

An interactive, neobrutalist 8×8 political-compass explorer and transparent 50-question quiz, built with [FastHTML](https://www.fastht.ml/).

## Run it

```bash
uv sync
uv run main.py
```

Open <http://localhost:5001>.

## Test it

```bash
uv run python -m unittest discover -s tests -v
```

## How the quiz works

- Economic `x`: `-10` left to `+10` right.
- Authority `y`: `-10` liberty to `+10` authority.
- Each axis is the normalized weighted sum of the relevant answers.
- Non-axis questions become secondary signals such as ecology, privacy, technology, cosmopolitanism, and justice.
- The closest three cell centers are reported as neighborhoods, not identity labels.
- Opposing strong answers are described as tensions to examine, not diagnoses.

The source map is intentionally illustrative. Several ideology placements are contested, and a two-axis quiz is not a validated political-science instrument.
