# Qwen4 dual-draft scheduling · 双草稿调度演示

一篇 5,000 token 的文档正在进入模型，另一个用户已经在等下一段回答。这时还有一个写代码的请求。怎么安排三个请求，才能让长文档和短回答都往前走？

这个小实验用 Python 标准库演示一种调度思路。它使用合成请求，不需要 GPU、权重、密钥或外部服务。适合讨论调度顺序，无法测量吞吐、延迟、草稿接受率或模型准确率。

## 运行 / Run

Python 3.10+

```sh
python -B demo.py
python -B -m unittest -v
```

| 决策轮次 | 草稿器 | 阶段 | 请求 | 本轮 token |
| ---: | --- | --- | --- | ---: |
| 0 | MTP | 预填充 | document | 2,048 |
| 1 | DFlash2 | 预填充 | function | 160 |
| 2 | MTP | 解码 | answer | 1 |
| 3 | DFlash2 | 解码 | function | 1 |
| 4 | MTP | 预填充 | document | 2,048 |

第 2 轮，短回答已经继续生成。长文档在第 0、4、8 轮分别处理 2,048、2,048 和 904 个 token。模拟的工具请求到第 5 轮才就绪，之后与普通请求排队。把 [demo.py](demo.py) 末尾的 `simulate(EXAMPLE)` 换成 `simulate(EXAMPLE, chunk=512)`，观察文档被切成几块、短回答在哪一轮结束。

## How it works

1. Synthetic labels route code requests to DFlash2 and the other requests to MTP. A zero-length prompt represents a request already decoding.
2. Recheck readiness on each turn. Rotate between available drafters. Each drafter remembers whether to prefer prefill or decode next.
3. Run one request from the selected queue. Prefill consumes a bounded chunk. Decode emits one synthetic token. Return unfinished requests to the appropriate queue.

The trace illustrates scheduling decisions only. There is no real model execution, batching, grammar compiler, KV cache or speculative verification. The program is an independent teaching example, not a loadable framework patch. The tests check ordering, readiness and token accounting.

## 讨论背景 / Context

[Qwen4 serving discussion in vLLM #75108](https://github.com/vllm-project/vllm/issues/75108#issuecomment-8061921765) describes phase separation and prefill chunking in a customized serving environment. Scheduling alone does not establish a fix for tool-selection errors. [Qwen4 #41](https://github.com/QwenLM/Qwen4/issues/41) documents separate generation controls.
