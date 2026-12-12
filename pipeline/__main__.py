"""Run with python -m pipeline."""

import argparse
import json
import sys
from pathlib import Path

from . import plan, verify

LABELS = {
    "clarify": "待补充需求", "renegotiate": "待协商条件",
    "quote_review": "报价草案待复核", "rework": "待补证或返工",
    "delivery_review": "交付材料待复核", "demo_review": "演示记录校验完成",
}


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复的 JSON 字段 {key}")
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)


def markdown(order, decision, evidence=None):
    title = order.get("title") or "未命名线索"
    lines = [f"# {title} · {LABELS[decision['stage']]}", "",
             "内部评估草稿，未对外发送。", "", "## 下一步", ""]
    lines.extend("- " + item for item in decision["actions"])
    if decision["estimate"]:
        lo, hi = decision["estimate"]["hours"]
        floor, ceiling = decision["estimate"]["cny"]
        lines += ["", "## 工时与费用", "",
                  f"预计 **{lo}–{hi} 小时**，内部估算 **¥{floor:,}–{ceiling:,}**。",
                  f"小时费率 ¥{order['rate_cny_per_hour']:,}，固定开销 ¥{order['expenses_cny']:,}。",
                  f"可用 {order['available_hours']} 小时，预算 ¥{order['budget_cny']:,}。", ""]
        for task in order["tasks"]:
            lines.append(f"- {task['name']} · {task['low_h']}–{task['high_h']} 小时")
        lines += ["", "## 交付边界", "", f"- 硬件 · {order['target']}（{order['hardware']}）",
                  f"- 工具链 · {order['toolchain']}", f"- 范围 · {order['scope']}",
                  f"- 排除项 · {order['exclusions']}", "- 交付物 · " + "、".join(order["deliverables"]),
                  "", "## 验收清单", ""]
        for rule in order["acceptance"]:
            key = rule["id"]
            lines.append(f"- {key}（{rule['method']}）{rule['condition']}，"
                         f"要求 `{rule['op']} {rule['limit']} {rule['unit']}`。")
            if evidence:
                record = evidence["results"].get(key)
                if isinstance(record, dict):
                    lines.append(f"  - 申报值 · {record.get('value', '缺失')} {record.get('unit', '')}")
    if "revision" in decision:
        lines += ["", f"申报版本 `{decision['revision']}`"]
    lines += ["", f"订单 SHA-256 `{decision['order_sha256']}`"]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="嵌入式项目接单及验收复核")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, purpose in [("plan", "评估范围、预算和工时"), ("verify", "核对验收记录及文件")]:
        sub = commands.add_parser(name, help=purpose)
        sub.add_argument("order", type=Path)
        if name == "verify":
            sub.add_argument("evidence", type=Path)
        sub.add_argument("--json", action="store_true", help="输出结构化决策")
    args = parser.parse_args(argv)
    try:
        order = load(args.order)
        evidence = None
        if args.command == "verify":
            evidence = load(args.evidence)
            result = verify(order, evidence, args.evidence.parent)
        else:
            result = plan(order)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else
              markdown(order, result, evidence))
        return 0 if result["stage"] in ("quote_review", "delivery_review", "demo_review") else 1
    except (ValueError, OSError, RecursionError) as error:
        print(f"输入错误 · {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
