#!/usr/bin/env bash
# 全流程复现：数据集 -> 评估 -> 审计 -> 文档/报告
set -e
cd "$(dirname "$0")/.."
python3 src/build_dataset.py
python3 src/train_eval.py
python3 src/audit_extras.py
python3 src/spot_check.py
python3 src/make_blind_tool.py
python3 src/build_cards.py
python3 src/build_report.py
