# Higher throughput. Slower first token?

**English** · [简体中文](README.zh-CN.md) · [Usage terms](LICENSE)

Open the repository's saved `lab.html` in a browser and select the benchmark analyzer. Compare [sample A](sample-a.csv) and [sample B](sample-b.csv) at concurrency 4. Both simulate 128 requests at this level. B decodes faster, but a small group waits longer for the first token.

| Metric | A | B |
| --- | ---: | ---: |
| Output throughput, tok/s | 263.39 | 312.97 |
| TTFT P50, ms | 73 | 73 |
| TTFT P95, ms | 108 | 203 |
| TTFT P99, ms | 113 | 208 |
| Per-request decode P50, tok/s | 71.43 | 90.91 |

Switch to concurrency 2. The longer tail disappears. The chart connects each run's observed levels, spaced equally. The shaded band shows the selected level. Each histogram bar shows a share of that run's requests. Both runs use the same bins.

## Import two runs

Each file represents a single run per concurrency level. Export only successful requests, one row per request. Import A and B separately. Data stays in the current page. Reset clears imports. The download buttons always generate synthetic examples. A rejected file leaves its previous series intact.

```csv
concurrency,start_ms,ttft_ms,latency_ms,input_tokens,output_tokens
1,0,40,744,256,65
1,744,50,754,256,65
```

- Use the exact header above in UTF-8 CSV with LF or CRLF. Only unsigned decimal numbers, no spaces, quotes, blank rows or extra columns. Limits per file are 2 MiB, 30,000 rows and 16 levels.
- Each level shares a clock origin. Start time is relative to that origin. TTFT and latency are durations from request start to first token and completion. Milliseconds allow ten integer digits and up to three fractional digits. Latency must be positive and cover TTFT. Multi-token outputs require positive decode time.
- Concurrency is a target ceiling from 1 to 100,000. Overlap beyond that ceiling is rejected. A finish exactly at the next start frees a slot. Input and output counts are integers through 100,000,000. Inputs may be zero. Outputs must be positive.

## How to read the numbers

Throughput divides all output tokens by wall seconds from earliest start to latest finish within the level, including gaps. Per request, TPOT = (latency − TTFT) / (output tokens − 1) in ms. Decode speed = 1000 / TPOT. Only these two metrics omit single-token responses. Each percentile uses sorted rank ⌈count × fraction⌉, starting at one. Below 100 samples P99 is the maximum.

Relative change is (B − A) / A. A missing value or zero baseline leaves the change blank (—). Comparisons require a common level, both series imported or both synthetic, and identical multisets of input/output length pairs. The analyzer flags a drop of at least 5% in throughput or median decode speed, or a rise of at least 5% in TTFT P95. These are review prompts. Check failure counts, prompts, arrival pattern, hardware, tokenization and cache state separately. The examples measure no real service.

## Test

In this directory, use Node.js 20+ with no installed dependencies.

```sh
node --test test_analyzer.js
```

[Analyzer source](analyzer.js) · [Styles](analyzer.css) · [Tests](test_analyzer.js)

Commercial use requires prior written permission under the [usage terms](LICENSE).
