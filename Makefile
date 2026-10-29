# engineering-playbook 仓库自检入口（规范仓库自身必须可验证）
#
#   make            # = make all（测试 + 守卫自检 + 文档一致性）
#   make test       # Skill/checker 测试 + aiopslib 单元测试
#   make guards     # 三个守卫脚本 --self-test
#   make docs-check # 文档一致性（版本/占位符/规则引用）
#
# CI: .github/workflows/ci.yml 调用 `make all`。

PYTHON ?= python3

.PHONY: all test guards docs-check

all: test guards docs-check

test:
	$(PYTHON) skills/engineering-playbook/scripts/test_playbook.py
	$(PYTHON) skills/engineering-playbook/scripts/test_checkers.py
	@if $(PYTHON) -c "import pytest" 2>/dev/null; then \
		$(PYTHON) -m pytest 04-参考实现/aiopslib/tests -q; \
	else \
		echo "[test] pytest 不可用，回退直接运行（__main__ 入口）"; \
		$(PYTHON) 04-参考实现/aiopslib/tests/test_arch_guard.py && \
		$(PYTHON) 04-参考实现/aiopslib/tests/test_branch_hygiene.py && \
		$(PYTHON) 04-参考实现/aiopslib/tests/test_check_code_smells.py; \
	fi

guards:
	$(PYTHON) 04-参考实现/aiopslib/arch_guard.py --self-test
	$(PYTHON) 04-参考实现/aiopslib/check_code_smells.py --self-test
	$(PYTHON) 04-参考实现/aiopslib/branch_hygiene.py --self-test

docs-check:
	$(PYTHON) scripts/check_docs.py
