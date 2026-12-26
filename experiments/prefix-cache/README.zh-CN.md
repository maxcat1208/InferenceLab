# 只换一页，为什么会少命中四页？

[English](README.md) · **简体中文** · [使用条款](LICENSE)

用 `ABCD` 预热一个容量为四页的 KV 缓存。只改最后一页，还能复用三页。只改第一页，即使后面仍然是 `BCD`，命中也会降到零。

| 请求 | 四页对应的缓存键 | 可复用页数 |
| --- | --- | ---: |
| `ABCD` | **A**、**AB**、**ABC**、**ABCD** | 4/4 |
| `ABCX` | **A**、**AB**、**ABC**、ABCX | 3/4 |
| `XBCD` | X、XB、XBC、XBCD | 0/4 |

每个字母代表一页等长、完整的合成输入。每页的缓存键包含从开头到当前页的全部内容。修改第一页后，第二页的键从 `AB` 变为 `XB`，因此同样的 B 页也要重新计算。

## 运行示例

进入本目录，用 Python 3.10 或更高版本运行。[模拟器](prefix_cache.py) 和[测试](test_prefix_cache.py) 只依赖标准库。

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

每行都从同一个预热状态独立开始。`H` 表示命中，`M` 表示需要计算。模型先从头统计连续命中的页数，再写入新页。`evicted` 按顺序列出本次淘汰的键。

## 如果请求会回到旧分支呢？

加入 `--chain` 后只预热一次，后续请求沿用上一轮缓存。用两种淘汰策略重放同一组请求。

```sh
python -B prefix_cache.py --warm ABC --chain --policy lru ABD ABC ABE ABD
python -B prefix_cache.py --warm ABC --chain --policy fifo ABD ABC ABE ABD
```

| 策略 | 写入 ABE 时淘汰的键 | 最后一次 ABD 的命中页数 |
| --- | --- | ---: |
| LRU | ABD | 2/3 |
| FIFO | ABC | 3/3 |

第一条请求结束后，缓存中有 `A`、`AB`、`ABC` 和 `ABD`。再次访问 `ABC` 会刷新它在 LRU 中的使用时间。FIFO 仍把 `ABC` 视为最先写入的分支。把最后一条请求换成 `ABC`，两种策略的结果就会反过来。

## 假设与边界

- 每条请求用一串大写字母 A–Z 表示。`--capacity` 为非负整数，单位是页。容量为零时不保存任何页。请求超过容量时只保留能放下的最长前缀。
- 写入时保护当前请求的路径，只淘汰路径之外的叶子页，确保所有已缓存的页都保留其完整前缀。LRU 在可淘汰页中选择最久未使用的页，FIFO 选择最早写入的页。
- 允许整条请求在逻辑上全部命中。模型省略了不满一页的输入、后续生成、最后一个词元的重算、并发、硬件和计时。不能从这些命中数推断真实延迟，也无法据此判断其他负载下哪种策略更好。

商业使用需事先取得书面许可。详见[使用条款](LICENSE)。
