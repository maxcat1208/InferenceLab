# InferenceLab

**同一款模型，升级后吞吐更高，用户为什么反而等得更久？**

用一条命令测流式推理服务，把两个版本的吞吐、首字延迟和失败数放在一起看。也可以用八个离线实验复现推理调度和缓存问题。Python 3.10+，运行时无需第三方包。

<p align="center">
  <a href="https://github.com/maxcat1208/InferenceLab/actions/workflows/tests.yml"><img alt="主分支自动测试" src="https://github.com/maxcat1208/InferenceLab/actions/workflows/tests.yml/badge.svg?branch=main&amp;event=push"></a>
  <a href="check_all.py"><img alt="Python 3.10+" src="assets/badge-python.svg"></a>
  <a href="web/test_lab.js"><img alt="Node.js 20+" src="assets/badge-node.svg"></a>
  <a href="LICENSE"><img alt="仅限非商业学习、研究与评估" src="assets/badge-license.svg"></a>
</p>

<p align="center">
  <a href="https://maxcat1208.github.io/InferenceLab/#routing/zh">在线实验室 ↗</a> &nbsp;·&nbsp;
  <a href="#快速开始">快速开始</a> &nbsp;·&nbsp;
  <a href="#选一个实验">实验导览</a> &nbsp;·&nbsp;
  <a href="lab.html">离线版</a> &nbsp;·&nbsp;
  <a href="README.md">English</a>
</p>

> **[Qwen4-35B-A3B 实测 · 两路并发没变快，四路还值得测吗？](docs/qwen4-sweep.zh-CN.md)**
>
> 并发从 1 增到 2，吞吐几乎没变。并发 4 时，两轮吞吐分别达到 323 和 352 tok/s，首字 P95 也都超过了 300 ms。文章列出 120 条请求的汇总结果和复测命令。

## 快速开始

用 Python 3.10 或更新版本对比两组合成数据。样例完全离线，无需显卡、模型或密钥。

```sh
git clone https://github.com/maxcat1208/InferenceLab.git
cd InferenceLab
python -m inferencelab benchmark --demo a --out run-a
python -m inferencelab benchmark --demo b --baseline run-a/summary.json --out run-b
```

打开 **`run-b/report.html`**，点击图上的并发 32。合成示例 B 在这个档位吞吐最高，首字 P95 却超过 500 毫秒的预算。按这个预算，建议先复测并发 16。

| 并发 | B 吞吐 tok/s | B 首字 P95 | 相比 A 的吞吐 | 相比 A 的首字 P95 |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 312.97 | 203 ms | +18.8% | +88.0% |
| 16 | 774.46 | 268 ms | +12.9% | +54.9% |
| 32 | 837.95 | 558 ms | +11.6% | +20.5% |

**[压测使用指南](docs/benchmark.zh-CN.md)** · [客户端实现](inferencelab/stream.py) · [统计与判定](inferencelab/metrics.py) · [测试](test_benchmark.py)

### 接入自己的服务

下面的命令会实际发送 1 次预热和 60 次计量请求。只在获准压测的环境使用，替换模型标识并确认费用。服务需支持流式 Chat Completions 及 usage。

```sh
python -m inferencelab benchmark --url http://127.0.0.1:8000/v1 --model YOUR_MODEL --concurrency 1,2,4 --requests 20 --out before
```

每次运行生成离线报告、可用于版本对比的 `summary.json` 和供[浏览器分析器](experiments/benchmark-analyzer/README.zh-CN.md)导入的 `requests.csv`。CSV 只含成功请求，完整失败统计保留在报告中。

**低增长会持续吗？** 在同一环境用 `--reverse` 从高到低复测，输出到另一个目录。报告按并发从小到大排列，标出首次增长不足 10% 的档位和后续恢复增长的档位。[查看正反序复测命令与判读方法](docs/qwen4-sweep.zh-CN.md#复测方法)。

### 复现一个调度问题

[Qwen4 双草稿调度](#qwen4-双草稿调度)中，两次看似公平的交替会让两个就绪队列在 16 轮里始终得不到服务。运行 `python compare.py` 对照修正前后的合成轨迹，或[在线查看](https://maxcat1208.github.io/InferenceLab/#scheduler/zh)。

## 选一个实验

[![InferenceLab · 打开在线实验室](assets/cover-zh.svg)](https://maxcat1208.github.io/InferenceLab/#routing/zh)

点击图表进入实验，点击“说明”查看假设和源码。预设均使用合成数据，适合比较不同策略，无法用来预测硬件性能。

<table>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#routing/zh"><img src="assets/routing.svg" width="100%" alt="A 用时 130 毫秒，B 用时 80 毫秒。"><br>
<b>01 · 缓存路由</b></a> · <a href="experiments/cache-routing/README.zh-CN.md">说明</a><br>
把 A 的排队时间再调到 20 毫秒。这时 A 比 B 早多久完成预填充？
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#speculative/zh"><img src="assets/speculative.svg" width="100%" alt="K 为 4 时，模拟倍率从 1.861× 降到 0.773×。"><br>
<b>02 · 投机解码</b></a> · <a href="experiments/speculative-decoding/README.zh-CN.md">说明</a><br>
切换两个接受率为 90% 的预设。K 同为 4，为什么批量为 32 时反而变慢？
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#benchmark/zh"><img src="assets/benchmark.svg" width="100%" alt="吞吐提高 18.8%，首字耗时 P95 从 108 毫秒升到 203 毫秒。"><br>
<b>03 · 压测分析</b></a> · <a href="experiments/benchmark-analyzer/README.zh-CN.md">说明</a><br>
并发为 4 时，吞吐提高了 18.8%。对照分布图，哪组的首字耗时 P95 更高？
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#scheduler/zh"><img src="assets/scheduler.svg" width="100%" alt="16 轮内，四个队列的服务次数从 8、0、0、8 变成 4、4、4、4。"><br>
<b>04 · Qwen4 双草稿调度</b></a> · <a href="compare.py">源码</a><br>
图中是前 16 轮的结果。点击“前四轮”，数数两种策略各服务了几个队列。
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#prefix/zh"><img src="assets/prefix.svg" width="100%" alt="ABCD、ABCX 和 XBCD 分别复用 4、3、0 页。"><br>
<b>05 · 前缀缓存</b></a> · <a href="experiments/prefix-cache/README.zh-CN.md">说明</a><br>
从 ABCD 开始，先试 ABCX，再试 XBCD。为什么只改第一页就会丢掉全部命中？
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#topk/zh"><img src="assets/topk.svg" width="100%" alt="两个候选同为 7 分，争夺最后一个席位。"><br>
<b>06 · Top-K 同分</b></a> · <a href="experiments/topk-ties/README.zh-CN.md">说明</a><br>
把 K 从 2 调到 3，对照正序和逆序两行。什么时候入选成员不同？
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#paired/zh"><img src="assets/paired.svg" width="100%" alt="两轮各答对 4 道题，有 4 道题的正误发生了变化。"><br>
<b>07 · 配对评测</b></a> · <a href="experiments/paired-eval/README.zh-CN.md">说明</a><br>
两轮都答对了 4 道题。把 B 轮第 3 题改成答对，翻转率会从 50% 降到 37.5%。
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#replay/zh"><img src="assets/replay.svg" width="100%" alt="同一请求发出两次调用，计为一次模拟动作。"><br>
<b>08 · 工具调用重放</b></a> · <a href="experiments/tool-replay/README.zh-CN.md">说明</a><br>
切换“传输重放”和“解析重复”。哪个计数最先出现差异？
</td>
</tr>
</table>

## 实验结果怎么看

- **草稿接受率与速度**。当 K 为 4、条件接受率为 90% 时，模拟倍率从批量 1 的 **1.861×** 降至批量 32 的 **0.773×**。这个例子假设验证成本随批量增加。每个倍率都与同批量的常规解码相比。
- **吞吐和等待时间**。并发为 4 时，样例 B 的输出吞吐比 A 高 **18.8%**，首字耗时 P95 却从 **108 毫秒升到 203 毫秒**，两组中位数仍然都是 73 毫秒。

想比较自己的两轮压测，可以按[数值 CSV 格式](experiments/benchmark-analyzer/README.zh-CN.md)导入两个文件。请先去掉提示词和身份信息，文件仅在当前浏览器标签页内处理。也可以拿[样例 A](experiments/benchmark-analyzer/sample-a.csv) 和[样例 B](experiments/benchmark-analyzer/sample-b.csv) 试跑。

## Qwen4 双草稿调度

我们在使用 MTP 和 DFlash2 为 **Qwen4-35B-A3B** 提供推理服务时遇到一个调度问题。草稿器每轮交替，预填充和解码也每轮交替，为什么有两个队列在前 16 轮里一次都没被选中？可以[在线对比两种策略](https://maxcat1208.github.io/InferenceLab/#scheduler/zh)，也可以查看下方的合成轨迹。

两类请求分别使用 MTP 和 DFlash2，每类各有一条长输入、一条正在生成的回答。两条长输入各分成 8 块，两条回答各需要 8 次解码。两种算法使用同一批请求，唯一变化是怎样记录下一次该处理预填充还是解码。

![前 16 次调度，共享状态时四种请求依次轮到 8、0、0、8 次，各自记录后均为 4 次。](timeline.svg)

前 16 轮里，四个队列的服务次数从 `8 / 0 / 0 / 8` 变为 `4 / 4 / 4 / 4`。共用状态时，第一个草稿器总在偶数轮预填充，第二个总在奇数轮解码。两个队列在这段时间里一直有工作，却从未被选中。让每个草稿器记住自己的下一阶段，前四轮就能覆盖全部队列。两种方案最终完成的总工作量相同，差别在于谁先等到了服务。

<details>
<summary><strong>复现调度轨迹，查看混合请求和研究背景</strong></summary>

在仓库根目录运行 `python -B compare.py`。换成 `python compare.py --chunks 3` 看看观察窗口缩短以后会发生什么。轮次与墙钟时间无固定比例，演示无法给出实际 GPU 提速幅度。

### 长文档、短回答与延迟就绪的工具请求

一篇 5,000 token 的文档正在进入模型，另一个用户已经在等下一段回答。这时还有一个写代码的请求。怎么安排三个请求，才能让长文档和短回答都往前走？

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

</details>

## 项目结构

| 路径 | 用途 |
| --- | --- |
| [inferencelab/](inferencelab/) | 流式压测客户端、对照统计和独立报告模板。 |
| [experiments/](experiments/) | 七个实验各有独立目录，包含中英文说明、源码、测试和必要的样例数据。 |
| [demo.py](demo.py) · [compare.py](compare.py) | 第八个实验在根目录，包含双草稿调度器和对照脚本。 |
| [web/](web/) | 共用界面、实验交互逻辑和 JavaScript 测试。 |
| [build_lab.py](build_lab.py) | 将模板、样式和脚本合成为 [lab.html](lab.html) 和 [docs/index.html](docs/index.html)。 |
| [check_all.py](check_all.py) | 核对生成文件是否与源码一致，再运行测试。 |

[在线实验室](https://maxcat1208.github.io/InferenceLab/) 当前仍从[展示分支](https://github.com/maxcat1208/InferenceLab/tree/showcase/inference-experiments/docs)发布。

## 路线图

- [ ] 支持混合长度请求、可选缓存预热和多轮复测。

- [ ] 模拟连续请求引起的队列变化，比较不同路由策略。
- [ ] 支持导出合成实验参数，在离线版里重放同一场景。

## 参与贡献

欢迎[提交问题](https://github.com/maxcat1208/InferenceLab/issues)，附上最小合成示例、复现步骤、预期和实际结果。请勿包含真实提示词、凭据或服务地址。

向 `main` 提交合并请求时，请同步更新中英文说明，并为改动补充测试。修改网页后，先运行 `python -B build_lab.py` 并提交两个生成的 HTML 文件，再运行 `python -B check_all.py --all`。[GitHub Actions](https://github.com/maxcat1208/InferenceLab/actions/workflows/tests.yml) 会在推送到 `main` 或向它提交合并请求时执行同样的检查。

## 使用条款

公开材料限非商业学习、研究与评估使用。商业用途需要事先取得书面授权，详见 [LICENSE](LICENSE)。商业授权可[联系维护者](https://github.com/maxcat1208/InferenceLab/issues/new?title=Commercial%20licensing%20inquiry)，请勿在公开页面提供机密信息。
