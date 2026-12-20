# ReplyAudit · 电商客服答复质检

**把客服回复里的订单状态和退货期限，逐项对照订单记录与店铺政策。**

> “您好，订单 DEMO-1001 已签收，签收后 30 天内可退货。”

这段回复读起来很自然，却有两处事实错误。把它交给 ReplyAudit，程序会列出每一处差异，以及复核时该查哪条记录。

| 核查项 | 客服说法 | 实际记录 | 核查依据 |
| :--- | :--- | :--- | :--- |
| 订单状态 | 已签收 | 运输中 | [订单 DEMO-1001](data/orders.json) |
| 退货申请期限 | 30 天 | 7 天 | [退货政策 POL-RET-01](data/policies.json) |

[快速开始](#快速开始) · [工作流程](#工作流程) · [源码导读](audit/README.md) · [测试用例](audit/test_agent.py)

## 快速开始

项目使用 Python 和 [PocketFlow](https://github.com/The-Pocket/PocketFlow)。仓库已包含框架核心代码和模拟数据，默认离线运行，无需安装依赖或配置 API 密钥。以下命令已在 Python 3.14 下验证。

```bash
git clone https://github.com/sixforeverlucky/ReplyAudit.git
cd ReplyAudit
python -X utf8 audit/agent.py
```

不传参数时，程序会核查开头的示例。也可以直接传入一段客服回复。

```bash
python -X utf8 audit/agent.py "DEMO-1001 运输中，签收后 30 天内可退货。"
```

这次物流状态说对了，退货期限仍然有误。程序保留两条核查记录，方便质检人员只修改出错的部分。

```json
{
  "result": "发现冲突",
  "checks": [
    {"field": "status", "stated": "运输中", "expected": "运输中", "source": "DEMO-1001", "verdict": "一致"},
    {"field": "days", "stated": 30, "expected": 7, "source": "POL-RET-01", "verdict": "冲突"}
  ]
}
```

## 工作流程

```mermaid
flowchart TD
    A[输入一条客服回复] --> B[提取订单状态和退货天数]
    B --> C{还有待核查的字段吗？}
    C -->|订单状态| D[按订单号查询物流状态]
    C -->|退货期限| E[从退货政策读取申请期限]
    D --> F[记录原话中的值、依据和比对结果]
    E --> F
    F --> C
    C -->|没有| G[汇总为 JSON 报告]
```

同一句话可以包含多个可独立验证的事实。拆开核查后，即使订单号查不到，程序也能继续检查退货期限。

| 输入示例 | 汇总结论 | 原因 |
| --- | --- | --- |
| `DEMO-1002 已签收，7天内退货` | 已核字段一致 | 两项都有依据，且数值或状态匹配 |
| `DEMO-9999 运输中，7天内退货` | 待复核 | 退货期限匹配，但模拟订单表里没有这笔订单 |
| `DEMO-9999 运输中，30天内退货` | 发现冲突 | 已确认的政策冲突优先，订单状态仍标为待复核 |

## 适用范围

这是一个独立运行的**客服质检原型**，使用模拟数据，每次处理一条回复。它可以和 [客服 Agent](https://github.com/sixforeverlucky/customer-support-agent) 分别演示，目前两个项目没有自动调用关系。

- **默认模式**用规则识别“运输中”“已签收”和阿拉伯数字表示的天数。只检查已提取的字段，不判断商品是否符合退货条件，也不保证整段答复准确。
- **可选模型模式**用本地 Ollama 再提取一次字段。模型与规则不一致时交给人工复核。最终比对依据始终来自本地数据。[配置与失败处理](audit/README.md#可选的本地模型)
- **已知误判**：当配送和退货出现在同一句话里，例如“预计 3 天送达，退货请联系客服”，程序可能把配送时长当成退货期限。请勿据此自动放行或拦截真实客服消息。

## 运行测试

```bash
python -m unittest discover -s audit -v
```

[7 项单元测试](audit/test_agent.py)覆盖双字段冲突、字段匹配、未知订单、歧义输入、模拟模型的一致与分歧，以及超时处理。真实模型尚未做端到端验证。

## 开源来源

参考 [PocketFlow Agent 示例](https://github.com/The-Pocket/PocketFlow/tree/f74d023f93607b8c3268133339a5e532a949898c/cookbook/pocketflow-agent) 的循环结构，实现了客服字段提取、订单与政策核查、报告汇总和测试。随附的 [PocketFlow 核心代码](audit/pocketflow/__init__.py) 保留原作者 Zachary Huang 的 [MIT 许可](audit/pocketflow/LICENSE)。
