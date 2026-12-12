# 输入输出与实现边界

`pipeline/__init__.py` 提供 `plan(order)` 和 `verify(order, evidence, directory)`。命令行入口负责 JSON 读取、重复键检查、Markdown 展示及退出码。两个阶段均按输入重新计算，无数据库或外部服务依赖。

## 订单

[完整输入](examples/order.json)是可直接修改的模板。请用 UTF-8 保存。缺项会生成问题，错误的数字、区间、枚举和重复的验收编号会触发输入错误。

| 字段 | 约定 |
| --- | --- |
| `id`、`title` | 内部编号和客户目标，避开个人身份信息 |
| `target`、`toolchain` | MCU、板卡版次、外设、SDK、编译器与版本 |
| `hardware` | available 已有实物，remote 可远程实测，unavailable 未落实，not_required 无需实物，unknown 待澄清 |
| `scope`、`exclusions`、`deliverables` | 范围、排除项，以及非空的交付物名称数组 |
| `tasks` | 每项含 name、low_h、high_h。整数小时，0 ≤ low_h ≤ high_h 且 high_h > 0 |
| `rate_cny_per_hour`、`expenses_cny` | 正整数小时费率、非负整数固定开销，单位为元 |
| `budget_cny`、`available_hours` | 预算上限和交期前可用工时，非负整数。可用工时需自行扣除等待样板、其他项目等影响 |
| `acceptance` | 每项含唯一 id、工况 condition、方法 method、比较符 op、数值 limit、单位 unit。方法为 host、sil 或 bench，比较符为 <=、>= 或 == |

两个费用端点分别为各项对应工时之和乘小时费率再加固定开销。按上限检查预算和可投入时间，不自动加收风险费、税费或加急费。需要台架时，只有 available 或 remote 可进入报价复核。

## 证据

以 [演示文件](examples/evidence.demo.json) 为格式参考。每份清单绑定一份订单、一项代码或构建版本。

- `kind` 取 demo 或 submission。演示通过返回 demo_review，送审材料通过返回 delivery_review。
- `order_sha256` 取自 plan 的输出。Python 用 UTF-8、键排序、无额外空格、保留 Unicode 的 JSON 计算 SHA-256，数组顺序有意义。修改范围、价格或阈值都需要重新核对。
- `revision` 为 40 位小写十六进制源码提交号或 64 位构建物摘要。程序检查其格式，版本与实物的对应关系需人工验证。
- 每条 `results[id]` 填 method、unit、value、file 和 sha256。文件必须非空且位于清单目录内，路径相对清单填写。可按下方命令计算文件摘要。

```sh
python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('examples/logs/bus.txt').read_bytes()).hexdigest())"
```

| 输出 stage | 含义 |
| --- | --- |
| clarify | 需求或内部估算参数不全 |
| renegotiate | 预算、工时或台架存在冲突 |
| quote_review | 可以人工复核内部估算 |
| rework | 证据缺失、方法或单位不符、文件摘要不符或申报值未达标 |
| demo_review | 演示数据核对完成 |
| delivery_review | 已提交的材料可供人工复核 |

当前程序信任操作者录入的测试数值和方法标签。摘要只能检查文件与清单是否一致，无法证明记录来源，也不会从日志中复算数值。订单状态按输入推导，没有记录客户批准、实际工时、支付或正式交付事件。
