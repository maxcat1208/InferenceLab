# 同一条工具调用出现两次，重复发生在哪一层？

[English](README.md) · **简体中文** · [LICENSE](LICENSE)

虚构工具 `paint_dot` 接受一个颜色参数。消费端连续收到两次“画蓝点”。可能是同一条消息送达了两次，解码器把同一个结果发了两遍，也可能确实有两个请求都要画蓝点。

前两个场景都是发出两次、动作计数一次。**最早能区分它们的是送达次数。** 第三个场景使用不同调用号，若只按颜色去重，就会吞掉一次有效请求。

## 运行

用 Python 3.10 或更高版本在本目录运行。[模拟脚本](tool_replay.py) 只用标准库和合成事件，每次模拟动作只给内存计数器加一。脚本不会执行真实工具或访问网络。

```sh
python tool_replay.py
python tool_replay.py --case transport --trace
python tool_replay.py --case decoder --trace
python -m unittest -v
```

```text
case source delivered parsed emitted actions replay conflict rejected
transport 1 2 2 2 1 1 0 0
decoder 1 1 1 2 1 1 0 0
distinct 2 2 2 2 2 0 0 0
truncated 1 1 0 0 0 0 0 1
conflict 2 2 2 2 1 0 1 0
```

## 读懂各层计数

| 输出列 | 统计口径 |
| --- | --- |
| source | 模拟上游提供的调用尝试数，包含未完成的尝试 |
| delivered | 整组送达的次数，每组带有按序的参数片段和结束状态 |
| parsed | 调用号非空、已收到结束事件且参数对象合法的送达次数 |
| emitted | 解码器交给消费端的调用数，包含实验刻意注入的重复结果 |
| actions | 本次流里各调用号首次通过校验的动作数 |
| replay | 调用号和解析后的颜色均相同，跳过的次数 |
| conflict | 调用号相同但颜色不同，拦截且保留原值的次数 |
| rejected | 在解码器发出结果前就被拒绝的送达次数 |

每次送达要么解析成功，要么被拒绝。每次发出结果只计入 `actions`、`replay` 和 `conflict` 中的一项。

## 定位差异

- **transport**　同一组 A 送达两次，每次解码后发出一个结果。
- **decoder**　A 只送达一次，实验让解码器把同一个结果发出两次。
- **distinct**　A 和 B 的颜色相同，调用号不同，各计一次动作。
- **truncated**　收到结束标记时 JSON 尚未闭合，没有发出调用。
- **conflict**　A 再次出现时颜色不同，保留第一次接受的颜色。

把任一场景名传给 `--case`，加上 `--trace` 即可跟踪调用号。[测试](test_tool_replay.py) 还覆盖缺失结束事件、分片边界变化、重复 JSON 键和多层重复叠加。

## 适用范围

一次模拟只处理一条顺序流，假设调用号稳定，每次送达包含该次尝试已有的全部片段。实验没有模拟部分片段重传、并发消费、崩溃或持久化。新流会清空调用号记录。仅凭这些计数无法给真实故障定因，也不能保证生产系统中的动作恰好执行一次。

本示例供非商业学习、研究与评估，商业使用需事先取得书面许可。详见[使用条款](LICENSE)。
