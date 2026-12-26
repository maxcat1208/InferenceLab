# Same score, different answers

**English** · [简体中文](README.zh-CN.md) · [Usage terms](LICENSE)

Both runs score 4 out of 8. Four items change their verdict. Which ones?

| Items | Run A | Run B | Change in points |
| --- | --- | --- | ---: |
| Q1, Q2 | Correct | Correct | 0 |
| Q3, Q4 | Correct | Wrong | −2 |
| Q5, Q6 | Wrong | Correct | +2 |
| Q7, Q8 | Wrong | Wrong | 0 |

**Accuracy change** measures the net effect. Two gains offset two losses, so the difference is zero percentage points. **Flip rate** counts every changed verdict. Here it is (2 + 2) / 8, or 50%. Looking at losses separately tells you to revisit Q3 and Q4.

## Run the example

Use Python 3.10 or later in this directory. Everything runs locally with the standard library.

```sh
python paired.py --ids
python -m unittest -v
```

The scores in [run A](a.csv) and [run B](b.csv) are synthetic. The second file has a different row order. [The script](paired.py) pairs items by ID. [Tests](test_paired.py) cover all 256 pairs of four-item binary score vectors, missing items, duplicate IDs and invalid scores.

```text
A: 4/8 correct
B: 4/8 correct
Both correct: 2    Both wrong: 2
Gained: 2    Lost: 2
Accuracy change: +0.0 percentage points
Items that flipped: 4/8 (50.0%)
Wrong to correct: Q5, Q6
Correct to wrong: Q3, Q4
```

Try `python paired.py a.csv a.csv`. Both scores are still 4/8. This time the flip rate is zero.

## Compare your own runs

```sh
python paired.py before.csv after.csv
```

Provide two UTF-8 CSV files with the header `item_id,correct`. Include each ID exactly once per file and use 0 or 1 for each score. Both files must cover the same IDs. The default output is aggregate only. Use `--ids` to print changed IDs locally. Keep prompts, responses and personal information out of the IDs.

## Interpretation

Check that the evaluation set, scoring rules and run conditions are comparable. For repeated trials, compare matching runs separately. Repeating an item does not make it an independent new question.

These descriptive counts cannot establish statistical significance, model superiority or cause. Even if an item scores zero both times, the two wrong answers can differ.

The example is for noncommercial study, research and evaluation under the [usage terms](LICENSE). Commercial use requires prior written permission.
