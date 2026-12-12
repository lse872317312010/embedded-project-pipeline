# 嵌入式项目接单自动化工作流水线平台

从一条“帮我调通 CAN FD”的消息开始，先列清要问的问题，再计算做完要花多少时间和费用，最后按同一份需求核对测试记录。适合独立开发者和小型固件团队在接单前做判断，在交付前查缺漏。

**当前版本 v0.1** 提供离线 Python CLI。工程师填写结构化订单、分项工时及测试结果。平台生成内部评估单并检查交付证据。接单、对外报价、固件开发、台架操作和客户确认仍由人完成。

## 两分钟试跑

在项目根目录使用 Python 3.10+，只依赖标准库。Windows 可将 `python` 换成 `py -3`，WSL 可使用 `python3`。

```sh
python -m pipeline plan examples/order.json
python -m pipeline verify examples/order.json examples/evidence.demo.json
python -m unittest discover -s tests -v
```

用 `python -m pipeline plan examples/lead.json` 查看资料不全时的追问清单。此时返回码为 1。任一命令后加 `--json` 可输出结构化决策（测试命令除外）。

| 案例 | 预期结果 |
| --- | --- |
| [初始线索](examples/lead.json)缺少协议范围、台架安排和验收指标 | 列出缺项，暂不估价 |
| [完整示例](examples/order.json)中四项工作合计 14–24 小时 | 按示例费率 160 元/小时及固定开销 180 元，得出 2,420–4,020 元 |
| 把预算改成 3,000 元，可投入工时改成 20 小时 | 同时列出 1,020 元和 4 小时两处缺口 |
| [演示证据](examples/evidence.demo.json)与订单一致 | 显示演示校验完成。示例没有运行固件或连接实物 |
| 将 BUS 的方法改成 host，或修改日志内容 | 要求补证或返工 |

以上数字只用于回归测试。费率、工时和项目范围由使用者提供。

## 开始一笔订单

1. 在本地创建 `work/<订单编号>/`，复制 `examples/order.json` 到该目录，按实际情况修改。未知项留空或省略。真实客户文件留在本地，示例目录只放虚构数据。
2. 执行 `python -m pipeline plan work/A01/order.json`。核对条件后，可把 Markdown 输出重定向到内部评估单。内部费率和客户预算均会显示，请勿直接转发。
3. 与客户确认范围后，保存订单快照及输出的 SHA-256。在独立工程中开发、构建和测试。需求发生变化时重新评估。
4. 参照演示清单，填写新的 `evidence.json`，使用 `kind=submission`、实际版本、测量值和相对路径。执行 `python -m pipeline verify work/A01/order.json work/A01/evidence.json`。
5. 人工比对原始日志、版本和实际交付物，再确认是否提交客户验收。工具不会发消息、签单、烧录硬件或上传客户资料。

```mermaid
flowchart TD
    A[录入订单] --> B{信息完整}
    B -->|缺项| C[生成追问]
    C --> A
    B -->|完整| D{工时、预算和台架满足}
    D -->|条件冲突| E[协商范围与排期]
    E --> A
    D -->|满足| F[人工复核报价]
    F --> G[确认范围后开发与测试]
    G --> H{证据核对}
    H -->|缺失或未达标| G
    H -->|材料齐备| I[人工复核与客户验收]
```

返回码 0 表示可进入人工复核或演示校验完成，1 表示有待处理事项，2 表示输入有误或基线不匹配。工作流可根据 JSON 中的 `stage` 区分结果。

详见 [项目原则](CONSTITUTION.md)、[输入输出与实现边界](ARCHITECTURE.md) 和 [迭代计划](ROADMAP.md)。
