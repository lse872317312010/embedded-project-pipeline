# 生产架构与现有接口

## 生产链设计

首轮采用现成模块集成。参考 [Seeed Grove 的成品模块与线缆接插方式](https://wiki.seeedstudio.com/Grove_Starter_kit_for_Arduino_101/)，只借鉴连接方式，不假定其支持本项目的 CAN FD 指标。

1. 需求分解为主控、通信、供电、下载调试、对端测试和固定。选择能合并功能的成品板，按具体淘宝 SKU 和板卡版本核对实物图、原厂资料、接口是否已焊好、随货附件和驱动支持。
2. 同等满足功能时，先选一体板加成品线，再选带防呆插头的模块组合、免工具弹簧端子，最后才考虑少量螺钉端子。统计实际拧紧和拆卸次数，包括接线端子。禁用需要现场焊接、剥线、压接或改板的方案。
3. 填写 [采购表](examples/purchase.csv)。产品件、线缆、测试设备、工具分别核算。每项标明另购、随附、已核库存或不适用及依据。工具单独计一次性投入。螺丝刀按实际螺钉槽型、规格和操作空间选，零螺丝时保留该行并记数量 0。
4. 填写 [接线表](examples/wiring.csv)。每条连接绑定采购项，依据两端手册核对针序、方向、电压、供电路径、共地或隔离要求。CAN FD 必须确认两端收发器、速率、终端设置及线束定义。插头相同不能证明电气兼容。
5. 未核实项阻断对应采购或上电。到货复核实物，再按断电接线、核对供电、设备识别、固件下载、通信测试的顺序执行。换 SKU 须重验受影响连接。记录人工步骤和失败原因。

## 嘉立创定制生产

以下为选型依据和待验证方案。进入定制阶段后只跑通一条设计源路径。嘉立创作为生产端，EDA 依据源工程选择，避免为了自动化强制转板。

| 环节 | 先复用的公开实践 | 首轮验证边界 |
| --- | --- | --- |
| 嘉立创 EDA 原生设计 | [专业版导出能力](https://prodocs.lceda.cn/cn/introduction/std-vs-pro/) | 先接收原生 Gerber、BOM、坐标文件。另测能否无界面导出，手工导出计入人工介入 |
| KiCad 工程 | [KiBot 内置 JLCPCB 配置](https://kibot.readthedocs.io/en/latest/configuration/imports.html) | 默认模板仅含贴片件。含通孔连接器时比较 JLCPCB_with_THT 和实际装配范围。用国内平台预览核对，禁止直接假定格式兼容 |
| 发布检查 | [BoardReadyOps 的独立校验模式](https://github.com/oaslananka/boardreadyops) | 用 P0 反例评估已有检查，记录漏检。先评估 AGPL-3.0 许可与部署方式，再决定是否引入 |
| 贴装资料 | [嘉立创坐标文件规范](https://www.jlc.com/portal/q7i53182.html) | 按装配变体排除不装件，展开 BOM 合并位号，核对待贴集合。坐标每行一个位号，拒绝重复、缺失、多余项和不明单位。另核对层面、原点与旋转 |
| 制造与采购 | [嘉立创开放平台说明](https://www.jlc.com/portal/q7i64392.html) · [接入入口](https://open.jlc.com/) | PCB 公布计价、下单、返单和跟踪能力。SMT 先验证查单、进度和器件信息。自动贴片下单、支付、商城库存权限逐项核实，未核实前不启用 |
| 固件与台架 | 现有工程构建命令、[OpenHTF 测量与判定](https://github.com/google/openhtf/blob/master/openhtf/core/measurements.py) | 保留原始总线日志，先复算示例的 RX 和 BUS 指标，再评估是否需要引入台架框架 |

## 机械设计与三维模型

定制阶段的试点范围为板卡、两片式外壳、支撑柱、紧固件和配套插头。先对照标准壳图纸选型。试点用定制打印壳验证建模与发厂能力，不要求所有项目定制外壳。

### 设计输入与交付物

1. **布板前**由整机定义安装面、允许外形、固定孔和接口窗口。约定毫米、原点、轴向与 PCB 到壳体的变换。为每个关键尺寸记录来源、上下偏差及验收方法。未确认的尺寸保留为缺项，禁止 Agent 猜值发厂。
2. **布板后**从同版 PCB 提取板框、孔位和器件位置。[嘉立创 EDA 导出说明](https://prodocs.lceda.cn/cn/pcb/export-3d-file/index.html) 提醒 STEP 可能缺少器件模型。逐项对照实装 BOM，区分精确模型、保守包络和缺失件。连接器、最高件等关键几何缺失时阻断。高度占位块不能证明插拔可行。
3. **建模**先用 [TurboCase](https://github.com/KiCADNexus/TurboCase) 评估 KiCad 工程的壳体生成。嘉立创 EDA 的 STEP 路径优先试用 [CadQuery](https://cadquery.readthedocs.io/en/latest/importexport.html) 导入装配体和生成参数化零件。按源工程选择一条路径，实测命令行重建、许可和格式兼容性。保留原生参数源、工具版本、零件与总装 STEP、机械 BOM、关键尺寸图及装配顺序。
4. **校核**标明允许接触的配合面，逐对检查非预期穿透和最差公差下的剩余间隙。检查插头从外部到完全插入的扫掠空间、线缆出线、螺丝刀路径及烧录夹具可达性。将实测或计算值、要求值、涉及零件和结论写入报告。缺公差或工艺依据时标记待核。
5. **制造**按[嘉立创打印文件指南](https://www.jlc.com/portal/server_guide_29868.html)优先逐件导出 STL，回读核对毫米尺度、包围盒、网格闭合和关键孔径。按选定材料和工艺核对壁厚、公差及后处理。依据[开放平台说明](https://www.jlc.com/portal/q7i64392.html)验证 3D 打印询价、下单与跟踪权限。CNC 与钣金另行验证，不沿用打印公差或接口假设。

### 执行和恢复

- 工程任务输入为任务号、硬件版本、结构版本、装配变体、固件提交、生产数量、验收条件和授权引用。销售订单可选。现有 plan 仅用于估算，不作为生产入口。
- Agent 读取任务并调用现成 CLI，保存命令、返回码、报告路径与摘要。复用现有 CI 做公开样例回归。真实设计与客户资料只在授权环境处理。
- 每次发单前持久化批次号、动作、生产包摘要、工艺、数量和请求状态。同一批次相同请求不得重复发出。超时先查单，无法唯一匹配则暂停。变更文件或数量后重新计价并核验授权。合法复产分配新批次号。
- 每件实物关联板卡及结构件制造单号、装配记录、固件和原始测量。区分资料通过、供应商受理、实物通过和客户验收。现有 verify 仅核对申报值与文件摘要。

## v0.1 离线接口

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
