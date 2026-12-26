# InferenceLab

[English](README.md) · **简体中文** · [使用范围](LICENSE)

## 四个可以动手改的推理实验

两轮评测都答对了 4 道题，逐题对照却发现 **8 道题里有 4 道的得分变了**。从这个例子开始，换一个条件，看看差异究竟出现在哪一步。

**[打开交互实验文件](lab.html)**，点击 GitHub 文件页的下载按钮，保存后用浏览器打开。中英文界面均可离线使用。四个实验全部使用合成数据。

| 实验 | 动手试试 | 观察结果 |
| --- | --- | --- |
| [配对评测](experiments/paired-eval/README.zh-CN.md) | 把 B 轮第 3 题改成答对 | 初始翻转率为 50%，改完降至 37.5%。 |
| [Top-K 同分](experiments/topk-ties/README.zh-CN.md) | 把 K 从 2 调到 3 | K 为 2 时，正反遍历选中项的关联值之和分别为 3 和 9。K 为 3 时，成员相同，顺序仍有差别。 |
| [前缀缓存](experiments/prefix-cache/README.zh-CN.md) | 用 `ABCD` 预热，再分别试 `ABCD`、`ABCX`、`XBCD` | 四页容量下，依次能复用 4、3、0 页。 |
| [工具调用重放](experiments/tool-replay/README.zh-CN.md) | 切换传输重放与解析重复 | 两者都发出两次结果、只计一次模拟动作。比较送达次数，就能看出差异从哪一层开始。 |

### 运行所有实验

用 Python 3.10 或更高版本在仓库根目录执行。只依赖标准库。[统一测试入口](check_all.py) 同时检查四个实验和下方原有的双草稿调度。

```sh
git clone --single-branch --branch showcase/inference-experiments https://github.com/maxcat1208/InferenceLab.git
cd InferenceLab
python -B check_all.py
python -B experiments/paired-eval/paired.py --ids
python -B experiments/topk-ties/topk.py
python -B experiments/prefix-cache/prefix_cache.py
python -B experiments/tool-replay/tool_replay.py --case transport --trace
```

示例仅演示决策与计数逻辑，不运行真实模型或工具，不衡量硬件性能。仅供非商业学习、研究与评估，商业使用须事先取得书面许可，详见[使用条款](LICENSE)。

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
