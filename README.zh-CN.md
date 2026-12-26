# InferenceLab

**[打开在线实验室 →](https://maxcat1208.github.io/InferenceLab/)** · [English](README.md) · [使用条款](LICENSE)

八个大模型推理实验，打开浏览器就能试，无需安装软件或准备 GPU。

**为了命中缓存，值得排多久的队？** 节点 A 能复用 90% 的输入，但要排队 120 毫秒。节点 B 没有缓存，却能马上开始。试着调短 A 的等待时间，找到选择反转的那一刻。

## 选一个实验

| 点击体验 | 动手试试 |
| --- | --- |
| [缓存路由](https://maxcat1208.github.io/InferenceLab/#routing/zh) | 把 A 的等待时间调到 70 毫秒，两边持平。再调到 20 毫秒，看看 A 能省多少时间。 |
| [投机解码](https://maxcat1208.github.io/InferenceLab/#speculative/zh) | 切换两个接受概率为 90% 的预设。在哪个批量下，验证开销会抵消收益？ |
| [压测分析](https://maxcat1208.github.io/InferenceLab/#benchmark/zh) | 看并发 4 的分布图。吞吐提高了 18.8%，首字耗时 P95 却从 108 毫秒升到了 203 毫秒。 |
| [Qwen4 双草稿调度](https://maxcat1208.github.io/InferenceLab/#scheduler/zh) | 点击“前四轮”，数一数两种策略各服务了几个队列。 |
| [前缀缓存](https://maxcat1208.github.io/InferenceLab/#prefix/zh) | 依次试 `ABCD`、`ABCX`、`XBCD`。为什么只改一页，就可能少命中四页？ |
| [Top-K 同分](https://maxcat1208.github.io/InferenceLab/#topk/zh) | 把 K 从 2 调到 3。反转遍历顺序，还会改变入选成员吗？ |
| [配对评测](https://maxcat1208.github.io/InferenceLab/#paired/zh) | 两轮都是 8 道题答对 4 道。把 B 轮第 3 题改成答对，逐题翻转率会从 50% 降到 37.5%。 |
| [工具调用重放](https://maxcat1208.github.io/InferenceLab/#replay/zh) | 切换“传输重放”和“解析重复”，看哪一步的计数最先出现差异。 |

预设使用合成数据，模拟结果不能直接预测硬件性能。压测分析器也支持导入两份数值 CSV 做对照，文件只在当前浏览器内处理。

**[完整实验源码与测试](https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/README.zh-CN.md)** · [离线 HTML](https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/lab.html) · [CSV 格式与示例](https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/experiments/benchmark-analyzer/README.zh-CN.md)

完整实验室在 [`showcase/inference-experiments` 分支](https://github.com/maxcat1208/InferenceLab/tree/showcase/inference-experiments)，下载其中的 `lab.html` 即可离线使用。默认分支 `main` 保留下方的 Qwen4 调度示例。

## Qwen4 双草稿调度

一篇 5,000 token 的文档正在进入模型，另一个用户已经在等下一段回答。这时还有一个写代码的请求。怎么安排三个请求，才能让长文档和短回答都往前走？

这个小实验用 Python 标准库演示一种调度思路。它使用合成请求，不需要 GPU、权重、密钥或外部服务。适合讨论调度顺序，无法测量吞吐、延迟、草稿接受率或模型准确率。

### 实验一 · 两个轮换开关为什么会互相干扰

使用 Python 3.10 或更高版本，克隆仓库并运行对照脚本。

```sh
git clone https://github.com/maxcat1208/InferenceLab.git
cd InferenceLab
python -B compare.py
```

两类请求分别使用 MTP 和 DFlash2，每类各有一条长输入、一条正在生成的回答。两条长输入各分成 8 块，两条回答各需要 8 次解码。两种算法使用同一批请求，唯一变化是怎样记录下一次该处理预填充还是解码。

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
