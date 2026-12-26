# Top-K ties: who gets the last slot?

**English** · [简体中文](README.zh-CN.md) · [LICENSE](LICENSE)

Pick two items with the highest scores. There is one clear winner and a tie for the last slot.

| Original ID | Score | Value |
| ---: | ---: | ---: |
| 0 | 9 | 1 |
| 1 | 7 | 2 |
| 2 | 7 | 8 |
| 3 | 2 | 4 |

Both scans return scores **[9, 7]**. If the first item encountered wins the tie, a forward scan selects IDs 0 and 1, whose values sum to **3**. A reverse scan selects IDs 0 and 2, whose values sum to **9**. Only the scores determine eligibility. Summing the selected values makes the change in membership easy to see.

## Run the example

Run these commands in this directory with Python 3.10 or later. The [script](topk.py) and [tests](test_topk.py) use only the standard library and synthetic data.

```sh
python -B topk.py
python -B -m unittest -v
```

```text
first | scan [0, 1, 2, 3] | IDs [0, 1] | scores [9, 7] | sum 3
first | scan [3, 2, 1, 0] | IDs [0, 2] | scores [9, 7] | sum 9
index | scan [0, 1, 2, 3] | IDs [0, 1] | scores [9, 7] | sum 3
index | scan [3, 2, 1, 0] | IDs [0, 1] | scores [9, 7] | sum 3
```

- **first** sorts by descending score. Python's stable sort preserves the order in which tied items arrived. Reverse the scan and the tied items swap places.
- **index** sorts by descending score and then ascending original ID. Apply this rule **before** taking the first K items. Sorting a result that already excluded ID 1 cannot bring it back.

The IDs stay attached to the same items throughout. Assigning fresh indices after reversing the input would change the rule.

## Membership vs. order

Try `python -B topk.py -k 3`. Both tied items now fit. Under **first**, the outputs are [0, 1, 2] and [0, 2, 1]. Membership and the sum of 11 agree, but the order differs. Check the ordered IDs whenever a later operation depends on rank.

To try a different tie and traversal:

```sh
python -B topk.py --scores -3 -3 -5 --values 10 20 30 -k 1 --order 1 2 0
```

Supply equally long lists of integer scores and values in original ID order. Choose K from 1 through the item count. The optional scan order must contain each ID from 0 through the last index exactly once. The script also runs the reverse scan.

## Scope

The exhaustive test covers 81 four-item score vectors over {−1, 0, 1}, 24 traversal orders and all four choices of K. Across all 7,776 combinations, **index** returns the same ordered IDs for each fixed vector and K. Both rules return the expected top scores.

This is a full-sort reference for exact integer ties. It makes no predictions about floating-point rounding, library defaults, kernel speed or model quality.

For noncommercial study, research and evaluation under the [usage terms](LICENSE). Commercial use requires prior written permission.
