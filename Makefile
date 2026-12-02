# envforge 常用任务
.PHONY: help doctor test bench eval examples clean index serve docker

PY ?= python

help:
	@echo "make doctor    环境自检（10 项）"
	@echo "make test      跑全部单测"
	@echo "make bench     跑四项基准"
	@echo "make eval      跑评测并出报告"
	@echo "make examples  跑全部示例"
	@echo "make index     建索引"
	@echo "make serve     起 HTTP 服务"
	@echo "make clean     清理产物"

doctor:
	$(PY) -m envforge doctor

test:
	$(PY) tests/run_all.py

bench:
	$(PY) -m envforge bench --out artifacts/bench.json

eval:
	$(PY) -m envforge eval --out artifacts/eval_report.md

examples:
	@for f in examples/*.py; do echo "=== $$f ==="; $(PY) $$f > /dev/null || exit 1; done
	@echo "all examples ok"

index:
	$(PY) -m envforge build-index --out artifacts/index

serve:
	$(PY) -m envforge serve --host 127.0.0.1 --port 8080

docker:
	docker build -f deploy/Dockerfile -t envforge:1.0.0 .

clean:
	rm -rf artifacts __pycache__ .pytest_cache
	find . -name "__pycache__" -type d -prune -exec rm -rf {} + 2>/dev/null || true
