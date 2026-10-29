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
	# aiopslib 测试统一走 __main__ 入口（无需 pytest）：测试文件自带 UTF-8
	# 重配与逐条断言；pytest 的 capture 与其 reconfigure 冲突（CI 曾失败），
	# 故不要用 `python -m pytest` 收集（装了 pytest 时可手动 `pytest tests/`）。
	$(PYTHON) 04-参考实现/aiopslib/tests/test_arch_guard.py
	$(PYTHON) 04-参考实现/aiopslib/tests/test_branch_hygiene.py
	$(PYTHON) 04-参考实现/aiopslib/tests/test_check_code_smells.py

guards:
	$(PYTHON) 04-参考实现/aiopslib/arch_guard.py --self-test
	$(PYTHON) 04-参考实现/aiopslib/check_code_smells.py --self-test
	$(PYTHON) 04-参考实现/aiopslib/branch_hygiene.py --self-test

docs-check:
	$(PYTHON) scripts/check_docs.py
