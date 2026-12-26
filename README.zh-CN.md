[![InferenceLab · 打开在线实验室](assets/cover-zh.svg)](https://maxcat1208.github.io/InferenceLab/#routing/zh)

<p align="center">
  <strong><a href="https://maxcat1208.github.io/InferenceLab/">进入实验室&nbsp;↗</a></strong> &nbsp;·&nbsp;
  <a href="README.md">English</a> &nbsp;·&nbsp;
  <a href="https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/README.zh-CN.md">实验源码</a> &nbsp;·&nbsp;
  <a href="https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/lab.html">离线版</a> &nbsp;·&nbsp;
  <a href="LICENSE">使用条款</a>
</p>

## 选一个实验

**为了复用 90% 的输入，值得排多久的队？** 节点 A 有缓存，但要排队 120 毫秒。节点 B 没有缓存，却能马上开始。把 A 的排队时间缩短到多少，两边就一样快？

**InferenceLab** 在浏览器里运行，无需安装软件或准备 GPU。合成示例无法预测硬件性能。

<table>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#routing/zh"><img src="assets/routing.svg" width="100%" alt="A 用时 130 毫秒，B 用时 80 毫秒。"><br>
<b>01 · 缓存路由</b></a><br>
把 A 的排队时间调到 70 毫秒，两边持平。再调到 20 毫秒，A 能省多久？
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#speculative/zh"><img src="assets/speculative.svg" width="100%" alt="K 为 4 时，模拟倍率从 1.861× 降到 0.773×。"><br>
<b>02 · 投机解码</b></a><br>
切换两个接受率为 90% 的预设。K 同为 4，为什么批量为 32 时反而变慢？
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#benchmark/zh"><img src="assets/benchmark.svg" width="100%" alt="吞吐提高 18.8%，首字耗时 P95 从 108 毫秒升到 203 毫秒。"><br>
<b>03 · 压测分析</b></a><br>
并发为 4 时，吞吐提高了 18.8%。对照分布图，哪组的首字耗时 P95 更高？
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#scheduler/zh"><img src="assets/scheduler.svg" width="100%" alt="16 轮内，四个队列的服务次数从 8、0、0、8 变成 4、4、4、4。"><br>
<b>04 · Qwen4 双草稿调度</b></a><br>
图中是前 16 轮的结果。点击“前四轮”，数数两种策略各服务了几个队列。
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#prefix/zh"><img src="assets/prefix.svg" width="100%" alt="ABCD、ABCX 和 XBCD 分别复用 4、3、0 页。"><br>
<b>05 · 前缀缓存</b></a><br>
从 ABCD 开始，先试 ABCX，再试 XBCD。为什么只改第一页就会丢掉全部命中？
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#topk/zh"><img src="assets/topk.svg" width="100%" alt="两个候选同为 7 分，争夺最后一个席位。"><br>
<b>06 · Top-K 同分</b></a><br>
把 K 从 2 调到 3，对照正序和逆序两行。什么时候入选成员不同？
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#paired/zh"><img src="assets/paired.svg" width="100%" alt="两轮各答对 4 道题，有 4 道题的正误发生了变化。"><br>
<b>07 · 配对评测</b></a><br>
两轮都答对了 4 道题。把 B 轮第 3 题改成答对，翻转率会从 50% 降到 37.5%。
</td>
<td width="50%" valign="top">
<a href="https://maxcat1208.github.io/InferenceLab/#replay/zh"><img src="assets/replay.svg" width="100%" alt="同一请求发出两次调用，计为一次模拟动作。"><br>
<b>08 · 工具调用重放</b></a><br>
切换“传输重放”和“解析重复”。哪个计数最先出现差异？
</td>
</tr>
</table>

**比较自己的压测结果。** 在压测分析器里导入两份[数值 CSV](https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/experiments/benchmark-analyzer/README.zh-CN.md)，文件只在当前浏览器内处理。

**离线运行。** 从[离线版下载页](https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/lab.html)下载 `lab.html`，用浏览器打开即可。完整实验室在 [`showcase/inference-experiments` 分支](https://github.com/maxcat1208/InferenceLab/tree/showcase/inference-experiments)，默认分支 `main` 保留下方的 Python 调度示例。

## Qwen4 双草稿调度

草稿器每轮交替，预填充和解码也每轮交替。为什么有两个队列在前 16 轮里一次都没被选中？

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

前 16 轮里，四个队列的服务次数从 `8 / 0 / 0 / 8` 变为 `4 / 4 / 4 / 4`。共用状态时，第一个草稿器总在偶数轮预填充，第二个总在奇数轮解码。两个队列在这段时间里一直有工作，却从未被选中。让每个草稿器记住自己的下一阶段，前四轮就能覆盖全部队列。两种方案最终完成的总工作量相同，差别在于谁先等到了服务。

换成 `python compare.py --chunks 3` 看看观察窗口缩短以后会发生什么。轮次与墙钟时间无固定比例，演示无法给出实际 GPU 提速幅度。

### 实验二 · 长文档、生成中的短回答和延迟就绪的工具请求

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

欢迎用合成负载提交[复现实例](https://github.com/maxcat1208/InferenceLab/issues)。公开材料限非商业学习、研究与评估使用。商业用途需要事先取得书面授权，详见 [LICENSE](LICENSE)。
