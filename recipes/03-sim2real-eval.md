# 配方 3：评测「模拟到真实」的掉分

**场景**：担心本地环境太干净，训练出的策略一到真网页就崩。

## 做法

```python
from envforge.eval.sim2real import compare_envs, make_perturbed_env
from envforge.eval.suite import EvalConfig

dirty = make_perturbed_env(built.chunks, built.index)
r = compare_envs(built.env, dirty, built.questions, policy_factory,
                 EvalConfig(group_size=4))
print(r["clean"]["coverage_mean"], r["dirty"]["coverage_mean"], r["relative_drop"])
```

`make_perturbed_env` 做了三件事：注入 6% 故障、把干扰项从 3 提到 6、推进 30 天并让 25% 内容漂移。

## 判定标准

| relative_drop | 含义 | 动作 |
|---|---|---|
| < 5% | 策略鲁棒 | 可以上线到真实检索 |
| 5%-15% | 正常 | 训练时加故障率再压一压 |
| > 15% | 过拟合干净环境 | 提高 `web.fault_rate`、增加干扰项、开漂移 |

## 提升鲁棒性的三招

1. **训练时就注入故障**，不要只在评测时注入 —— 策略才会学到「重试」。
2. **让干扰项来自同题材**（`corpus.synth.distractor_chunks`），随机噪声骗不过模型也练不出能力。
3. **对齐时间语义**：脏环境的 as_of 要和训练环境不同，否则漂移永远不触发。
