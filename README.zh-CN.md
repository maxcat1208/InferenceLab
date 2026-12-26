# InferenceLab

[English](README.md) · **简体中文** · [使用范围](LICENSE)

**[打开在线实验室](https://maxcat1208.github.io/InferenceLab/) · [下载离线页](lab.html)**

缓存命中 90% 的节点要排队 120 毫秒，空闲节点却要从头处理输入。把请求交给谁？从缓存路由开始，试着只改排队时间，找到选择反转的那一刻。

### 八个交互实验

| 在线体验 | 动手试试 | 示例结果与源码 |
| --- | --- | --- |
| [缓存路由](https://maxcat1208.github.io/InferenceLab/#routing) | 把 A 的等待从 120 ms 调至 70 ms，再降到 20 ms | [B 领先 50 ms → 持平 → A 领先 50 ms](experiments/cache-routing/README.zh-CN.md) |
| [投机解码](https://maxcat1208.github.io/InferenceLab/#speculative) | 比较两个接受概率为 90% 的预设 | [K=4 的模拟倍率从 1.861× 降到 0.773×](experiments/speculative-decoding/README.zh-CN.md) |
| [压测分析](https://maxcat1208.github.io/InferenceLab/#benchmark) | 对照并发 4 的两组数据 | [吞吐提高 18.8%，首字耗时 P95 却从 108 ms 增至 203 ms](experiments/benchmark-analyzer/README.zh-CN.md) |
| [双草稿调度](https://maxcat1208.github.io/InferenceLab/#scheduler) | 只看前四轮调度 | [共享阶段时覆盖两个队列，独立切换时覆盖四个](compare.py) |
| [前缀缓存](https://maxcat1208.github.io/InferenceLab/#prefix) | 用 `ABCD` 预热，改最后一页或第一页 | [完整命中、改尾页、改首页分别复用 4、3、0 页](experiments/prefix-cache/README.zh-CN.md) |
| [Top-K 同分](https://maxcat1208.github.io/InferenceLab/#topk) | 把 K 从 2 调到 3 | [正反遍历从成员不同变为仅顺序不同](experiments/topk-ties/README.zh-CN.md) |
| [配对评测](https://maxcat1208.github.io/InferenceLab/#paired) | 把 B 轮第 3 题改成答对 | [逐题翻转率从 50% 降至 37.5%](experiments/paired-eval/README.zh-CN.md) |
| [工具调用](https://maxcat1208.github.io/InferenceLab/#replay) | 切换传输重放与解析重复 | [两者都只计一次模拟动作，可从送达次数区分](experiments/tool-replay/README.zh-CN.md) |

所有预设均为合成数据。投机解码的倍率与同批量常规解码比较，成本曲线为演示假设。实验不运行真实模型或外部工具，无法据此推断硬件性能。

### 用自己的压测结果做对照

打开压测分析，在“CSV 格式与示例下载”里获取模板。每行只放成功请求的并发、起始时间、首字耗时、总耗时、输入和输出词元数。每份限 2 MiB、30,000 行、16 个并发档。数据只在当前页面计算，恢复示例即可清除导入结果。切换实验的链接只记录实验和语言。

若要全程离线使用，打开仓库的 [lab.html](lab.html)，在文件页下载后用浏览器打开。导入之前先移除请求原文和标识信息。

### 复现与测试

Python 3.10 及以上版本可运行模拟器、单元测试与页面一致性检查。追加 `--all` 会使用 Node.js 20 及以上版本测试浏览器计算逻辑，无需安装第三方依赖。

```sh
git clone --single-branch --branch showcase/inference-experiments https://github.com/maxcat1208/InferenceLab.git
cd InferenceLab
python -B check_all.py
python -B check_all.py --all
python -B experiments/cache-routing/routing.py
python -B experiments/speculative-decoding/speculative.py
python -B experiments/paired-eval/paired.py --ids
python -B experiments/topk-ties/topk.py
python -B experiments/prefix-cache/prefix_cache.py
python -B experiments/tool-replay/tool_replay.py --case transport --trace
```

页面由 [web 模板](web/lab.template.html) 和实验目录内的 JS、CSS 生成。修改源码后运行 `python -B build_lab.py`，将生成的 [离线页](lab.html) 和 [站点入口](docs/index.html) 一并提交。公开内容仅供非商业学习、研究与评估，商业使用须事先取得书面许可，详见[使用条款](LICENSE)。

## Qwen4 双草稿调度

一篇 5,000 token 的文档正在进入模型，另一个用户已经在等下一段回答。这时还有一个写代码的请求。怎么安排三个请求，才能让长文档和短回答都往前走？

这个小实验用 Python 标准库演示一种调度思路。它使用合成请求，不需要 GPU、权重、密钥或外部服务。适合讨论调度顺序，无法测量吞吐、延迟、草稿接受率或模型准确率。

### 实验一 · 两个轮换开关为什么会互相干扰

先运行 `python compare.py`。两类请求分别使用 MTP 和 DFlash2，每类各有一条长输入、一条正在生成的回答。两条长输入各分成 8 块，两条回答各需要 8 次解码。两种算法使用同一批请求，唯一变化是怎样记录下一次该处理预填充还是解码。

![前 16 次调度，共享状态时四种请求依次轮到 8、0、0、8 次，各自记录后均为 4 次。](timeline.svg)

共用状态时，第一个草稿器总在偶数轮预填充，第二个总在奇数轮解码。两个队列在这段时间里一直有工作，却从未被选中。让每个草稿器记住自己的下一阶段，前四轮就能覆盖全部队列。两种方案最终完成的总工作量相同，差别在于谁先等到了服务。

换成 `python compare.py --chunks 3` 看看观察窗口缩短以后会发生什么。轮次与墙钟时间无固定比例，演示无法给出实际 GPU 提速幅度。

### 实验二 · 长文档、生成中的短回答和延迟就绪的工具请求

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

### 调度步骤

1. 由合成标签选择草稿器。代码请求走 DFlash2，其他请求走 MTP。零长度输入表示正在解码。
2. 每轮复查请求是否就绪，在可用草稿器之间轮换。每个草稿器单独记录下次优先处理的阶段。
3. 每次处理一个请求。预填充消耗一个输入块，解码产生一个模拟词元。未完成的请求回到相应队尾。

独立教学实现仅演示调度决策。模型、真实批处理、语法编译、KV 缓存和投机验证均未纳入。测试覆盖任务顺序、就绪时间和词元总量。

### 讨论背景 / Context

[vLLM #75108](https://github.com/vllm-project/vllm/issues/75108#issuecomment-8061921765) 记录了定制推理环境中的阶段隔离和长输入分块。[Qwen4 #41](https://github.com/QwenLM/Qwen4/issues/41) 给出工具误调用的独立生成对照。调度对照不能证明工具选择已经修复。

欢迎用合成负载提交[复现实例](https://github.com/maxcat1208/InferenceLab/issues)。公开材料限非商业学习、研究与评估使用。商业用途需要事先取得书面授权，详见 [LICENSE](LICENSE)。
