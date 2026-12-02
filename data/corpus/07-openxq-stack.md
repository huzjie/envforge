---
title: openXQ 软件栈的编译与通信优化
published: 2026-09-02
source: docs
authority: 0.85
url: https://sim.local/xingqiao/openxq
---
# openXQ 软件栈的编译与通信优化

## 编译路径
openXQ 编译器把计算图降到三层 IR：图 IR、Tile IR 与机器 IR。Tile IR 阶段做
算子融合与流水编排，机器 IR 阶段做寄存器分配与指令调度。融合后典型 Transformer
层的 kernel 数量从 41 个降到 9 个，单层时延下降 34%。

## 通信
通信库提供 AllReduce、AllGather 与 ReduceScatter，支持分层聚合：
机内走星链，机间走 RoCEv2。分层聚合在 8 卡节点上把 AllReduce 时延从 1.9 毫秒
降到 0.7 毫秒。通信与计算重叠依赖双缓冲，需要额外 8% 显存。

## 精度
支持 BF16、FP8 与 INT8。FP8 训练需要 per-tensor 缩放因子，实测收敛步数
比 BF16 多 6%，但吞吐提升 1.7 倍。

## 已知限制
动态 shape 场景下 Tile IR 重编译开销较大，建议开启 shape 桶化，
把常见 shape 归并到 16 个桶内，重编译次数可下降 92%。
