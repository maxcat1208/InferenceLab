# Same suffix, different cache hits

**English** · [简体中文](README.zh-CN.md) · [Usage terms](LICENSE)

Warm a four-page cache with `ABCD`. Replacing just the last page gives three hits. Replacing just the first page gives zero, even though `BCD` still appears in both requests.

| Query | Keys for the four pages | Reusable pages |
| --- | --- | ---: |
| `ABCD` | **A**, **AB**, **ABC**, **ABCD** | 4/4 |
| `ABCX` | **A**, **AB**, **ABC**, ABCX | 3/4 |
| `XBCD` | X, XB, XBC, XBCD | 0/4 |

Each letter stands for one complete, equal-sized synthetic page. A page's key includes the entire prefix through that page. After changing the first page, the second page's key becomes `XB`. The cached entry for `AB` cannot supply it.

## Run the example

Use Python 3.10 or later in this directory. The [simulator](prefix_cache.py) and [tests](test_prefix_cache.py) use only the standard library.

```sh
python -B prefix_cache.py
python -B -m unittest -v
```

```text
warm=ABCD  capacity=4  policy=lru  mode=independent
ABCD  HHHH  hits=4/4  evicted=-
ABCX  HHHM  hits=3/4  evicted=ABCD
XBCD  MMMM  hits=0/4  evicted=ABCD,ABC,AB,A
```

Each row starts from the same warm state. `H` means a resident prefix hit. `M` means the page requires computation. The model counts consecutive hits from the start before admitting any new pages. The eviction column lists removed keys in order.

## What happens when a branch returns?

Use `--chain` to warm once and carry cache state across requests. Try the same four queries with two eviction policies.

```sh
python -B prefix_cache.py --warm ABC --chain --policy lru ABD ABC ABE ABD
python -B prefix_cache.py --warm ABC --chain --policy fifo ABD ABC ABE ABD
```

| Policy | Key removed to admit ABE | Last ABD |
| --- | --- | ---: |
| LRU | ABD | 2/3 |
| FIFO | ABC | 3/3 |

After the first query, the resident keys are `A`, `AB`, `ABC` and `ABD`. Revisiting `ABC` refreshes its recency under LRU. FIFO still considers `ABC` the older branch. Swapping the last query to `ABC` reverses the comparison.

## Model boundaries

- Use uppercase letters A–Z, one sequence per request. Set `--capacity` to a nonnegative page count. Zero disables storage. A request longer than capacity retains only its longest prefix that fits.
- The active path is protected during admission. Only leaves outside it are eligible for eviction, so each resident page retains all its ancestors. LRU removes the least recently used eligible leaf. FIFO removes the earliest inserted one.
- Full logical hits are allowed. The model omits partial pages, generation, final-token recomputation, concurrency, hardware and timing. These counts cannot predict latency or establish a policy winner for other workloads.

Commercial use requires prior written permission. See the [usage terms](LICENSE).
