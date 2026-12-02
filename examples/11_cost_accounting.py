import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""成本账：单次 rollout 与一次训练跑，两种口径。"""
from envforge.observability.cost import CostModel, SearchCostReport

cm = CostModel()
print("单次 rollout（120 次搜索）:", cm.per_rollout(120))
print()
print("一次训练跑（80000 rollout）:", cm.training_run(80000, 120))
print()
rep = SearchCostReport(ledger_cost_usd=0.00012, searches=60)
print("本次示例环境账本折算:", rep.to_dict())
