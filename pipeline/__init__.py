"""Local embedded project intake and evidence review. No external actions."""

import hashlib
import json
import operator
import re
from pathlib import Path


QUESTIONS = {
    "id": "请给订单分配一个内部编号。",
    "title": "客户希望解决的具体问题是什么？",
    "target": "目标 MCU、板卡版次和关键外设分别是什么？",
    "toolchain": "基线工程、SDK、编译器及版本是什么？",
    "scope": "本轮支持哪些接口、速率和运行条件？",
    "exclusions": "哪些改板、联调、维护或认证工作不在范围内？",
    "deliverables": "需交付哪些源码、固件和测试资料？",
    "hardware": "是否需要实物，谁提供板卡、调试器和测试台架？",
    "acceptance": "每项验收的工况、方法、指标、单位和阈值是什么？",
    "tasks": "请按工作项估算最少和最多工时。",
    "rate_cny_per_hour": "内部采用的小时费率是多少元？",
    "expenses_cny": "器材、寄送等固定开销预计多少元？无开销请填 0。",
    "available_hours": "从样板和资料到齐到约定交期，可投入多少小时？",
    "budget_cny": "客户预算上限是多少元？",
}
OPERATORS = {"<=": operator.le, ">=": operator.ge, "==": operator.eq}
METHODS = {"host", "sil", "bench"}
HARDWARE = {"available", "remote", "unavailable", "not_required", "unknown"}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _natural(value):
    return type(value) is int and value >= 0


def _number(value):
    return type(value) in (int, float) and -float("inf") < value < float("inf")


def _validate(order):
    _require(isinstance(order, dict), "订单必须为 JSON 对象")
    missing = [key for key in QUESTIONS if order.get(key) in (None, "", [])]
    for key in QUESTIONS.keys() - set(missing):
        value = order[key]
        if key in ("available_hours", "budget_cny", "rate_cny_per_hour", "expenses_cny"):
            _require(_natural(value), f"{key} 应为非负整数")
            if key == "rate_cny_per_hour":
                _require(value > 0, "费率应大于零")
        elif key in ("tasks", "acceptance", "deliverables"):
            _require(isinstance(value, list), f"{key} 应为数组")
        else:
            _require(_text(value), f"{key} 应为非空文字")
    hardware = order.get("hardware")
    if "hardware" not in missing:
        _require(hardware in HARDWARE, "不支持的 hardware")
        if hardware == "unknown":
            missing.append("hardware")
    if "deliverables" not in missing:
        _require(all(map(_text, order["deliverables"])), "交付物应逐项填写名称")
    if "tasks" not in missing:
        for i, task in enumerate(order["tasks"], 1):
            _require(isinstance(task, dict) and _text(task.get("name")), f"工作项 {i} 缺名称")
            lo, hi = task.get("low_h"), task.get("high_h")
            _require(_natural(lo) and _natural(hi) and lo <= hi and hi > 0,
                     f"工作项 {i} 工时区间无效")
    if "acceptance" not in missing:
        seen = set()
        for i, rule in enumerate(order["acceptance"], 1):
            _require(isinstance(rule, dict) and all(_text(rule.get(k)) for k in
                     ("id", "condition", "unit", "method", "op")), f"验收项 {i} 缺字段")
            key = rule["id"]
            _require(key not in seen, f"重复验收项 {key}")
            seen.add(key)
            _require(rule["method"] in METHODS and rule["op"] in OPERATORS
                     and _number(rule.get("limit")), f"验收项 {key} 方法或阈值无效")
    return missing


def fingerprint(order):
    data = json.dumps(order, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


def plan(order):
    """Rebuild a decision from the current order and an explicit capacity budget."""
    missing = _validate(order)
    result = {"order_sha256": fingerprint(order), "stage": "clarify",
              "actions": [QUESTIONS[k] for k in missing], "estimate": None}
    if missing:
        return result

    actions = result["actions"]
    low = sum(task["low_h"] for task in order["tasks"])
    high = sum(task["high_h"] for task in order["tasks"])
    rate, extra = order["rate_cny_per_hour"], order["expenses_cny"]
    floor, ceiling = low * rate + extra, high * rate + extra
    result["estimate"] = {"hours": [low, high], "cny": [floor, ceiling]}
    if any(rule["method"] == "bench" for rule in order["acceptance"]):
        if order["hardware"] not in {"available", "remote"}:
            actions.append("验收需要台架，请落实样板或远程台架，再评估交期。")
    if ceiling > order["budget_cny"]:
        actions.append(f"费用上限超预算 {ceiling - order['budget_cny']} 元，请协商范围或预算。")
    if high > order["available_hours"]:
        actions.append(f"最多还需 {high - order['available_hours']} 小时，请协商交期或分期交付。")
    result["stage"] = "renegotiate" if actions else "quote_review"
    if not actions:
        actions.append("人工核对报价、范围和交期，确认后再对外沟通。")
    return result


def _artifact_ok(record, root):
    if not _text(record.get("file")) or not _text(record.get("sha256")):
        return False
    rel = Path(record["file"])
    if rel.is_absolute() or rel.drive or ".." in rel.parts:
        return False
    try:
        path = (root / rel).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size == 0:
            return False
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest() == record["sha256"]
    except (OSError, RuntimeError, ValueError):
        return False


def verify(order, evidence, directory):
    """Check submitted measurements and integrity. Does not certify real hardware."""
    result = plan(order)
    _require(result["stage"] == "quote_review", "请先处理需求缺口和接单冲突")
    _require(isinstance(evidence, dict) and evidence.get("order_sha256") == result["order_sha256"],
             "订单版本不匹配，请复核验收基线")
    kind = evidence.get("kind")
    _require(kind in ("demo", "submission"), "请区分演示数据 demo 和送审材料 submission")
    revision = evidence.get("revision")
    _require(_text(revision) and re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", revision),
             "请提供完整的源码提交或构建物 SHA")
    records = evidence.get("results")
    _require(isinstance(records, dict), "results 应按验收项编号索引")
    _require(not (records.keys() - {r["id"] for r in order["acceptance"]}), "存在未约定的验收项")
    root = Path(directory).resolve(strict=True)
    actions = []
    for rule in order["acceptance"]:
        key = rule["id"]
        record = records.get(key)
        if not isinstance(record, dict):
            actions.append(f"{key} 缺少记录")
        elif record.get("method") != rule["method"] or record.get("unit") != rule["unit"]:
            actions.append(f"{key} 测试方法或单位不符")
        elif not _artifact_ok(record, root):
            actions.append(f"{key} 证据文件缺失、越界、为空或 SHA-256 不符")
        elif not _number(record.get("value")) or not OPERATORS[rule["op"]](record["value"], rule["limit"]):
            actions.append(f"{key} 实测值无效或未达标")
    result["revision"] = revision
    if actions:
        result.update(stage="rework", actions=actions)
    elif kind == "demo":
        result.update(stage="demo_review", actions=["演示记录校验已完成，未进行真机测试，不能用于客户验收。"])
    else:
        result.update(stage="delivery_review", actions=["请人工复核原始日志、构建版本和交付物，等待客户确认。"])
    return result
