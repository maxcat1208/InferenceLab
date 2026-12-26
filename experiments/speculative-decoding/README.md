# Does high draft acceptance guarantee a speedup?

**English** · [简体中文](README.zh-CN.md) · [Usage terms](LICENSE)

A small model proposes four tokens. A target model verifies the draft in one round. Suppose each token has a 90% chance of passing given that all previous tokens passed. The round commits 4.0951 tokens per sequence on average. **How many ordinary decoding steps does that round cost?** This determines whether the draft saves time.

| Synthetic scenario | Batch B | Conditional acceptance | Tokens per sequence per round | Cost in steps | Speedup | Best K |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Default | 1 | 80% | 3.3616 | 1.800 | 1.868× | 4 |
| 20% verification increment | 1 | 90% | 4.0951 | 2.200 | 1.861× | 5 |
| 20% verification increment | 32 | 90% | 4.0951 | 5.300 | 0.773× | 0 |

All displayed speedups use K=4. In the last two rows, only the batch size changes. The extra verification work becomes more expensive as the batch grows. Each speedup compares against ordinary decoding at **the same batch size**. Absolute throughput across batch sizes cannot be inferred.

## Reproduce

Run the [model](speculative.py) and [tests](test_speculative.py) from this directory with Python 3.10+ and the standard library.

```sh
python -B speculative.py
python -B speculative.py --accept 90 --verify 20 --batch 1
python -B speculative.py --accept 90 --verify 20 --batch 32
python -B -m unittest -v
```

The three runs end with these lines, respectively.

```text
Selected K=4 (1.868x)   Best K=4 (1.868x)
Selected K=4 (1.861x)   Best K=5 (1.874x)
Selected K=4 (0.773x)   Best K=0 (1.000x)
```

## Calculation

- `--length` selects the draft length K from 0 to 8, default 4. Zero represents ordinary decoding. Every run sweeps all nine lengths. A tie within 1e-12 favors the shorter draft.
- `--accept` is the conditional acceptance probability p, default 80%. The probability of committing draft position i is p raised to i. The target model adds one correction at the first rejection or one bonus token if the entire draft passes. Expected tokens per sequence per round are `E = 1 + p + p² + … + pᴷ`, with E=1 at K=0. Conditional acceptance differs from the fraction of all proposed tokens eventually committed.
- `--batch` is the fixed number of parallel sequences B from 1 to 32, default 1. One ordinary decoding step at that batch size is the unit of cost.
- `--draft` sets the cost d per draft position. `--verify` sets the extra verification cost v per position at batch size one. Both default to 10%. All three percentage arguments take integers from 0 to 100, divided by 100 in the formula.
- Each round costs `C = K × d + 1 + K × v × (B + 7) / 8`. An early rejection still incurs the full cost. The simulated speedup `E / C` exceeds one only when E exceeds C.

The batch multiplier is a synthetic assumption chosen to illustrate a counterexample. The model assumes continuous decoding, a fixed batch, no early stopping and sequential costs. It omits queueing, prefill, caching, hardware and real sampling. These numbers cannot predict a particular model's performance. The [interactive implementation](speculative.js) uses the same formula.

For noncommercial study, research and evaluation. Commercial use requires prior written permission under the [usage terms](LICENSE).
