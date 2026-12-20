# ReplyAudit · 客服答复质检 Agent

客服说“订单 DEMO-1001 已签收，签收后 30 天内可退货”。发给顾客之前，怎样发现两处错误？

这个 Python 工作流复用data 目录的模拟数据，输出逐字段核查记录。独立运行，尚未接入 TypeScript 客服主循环。

## 运行

在包含 audit 和 data 的目录执行。实测 Python 3.14，默认无需联网、密钥或 pip 安装。

```powershell
python -X utf8 audit/agent.py
python -X utf8 audit/agent.py "DEMO-1002 已签收，7天内退货"
python -m unittest discover -s audit -v
```

| 默认示例 | 客服声称 | 证据值 | 来源 |
|---|---|---|---|
| 订单状态 | 已签收 | 运输中 | [DEMO-1001](data/orders.json) |
| 退货申请期限 | 30 天 | 7 天 | [POL-RET-01](data/policies.json) |

第二条命令应返回“已核字段一致”。把订单号改成 DEMO-9999，再观察 expected 为什么变成 null。

## 对照源码读一遍

1. 先看 [上游 flow.py](https://github.com/The-Pocket/PocketFlow/blob/f74d023f93607b8c3268133339a5e532a949898c/cookbook/pocketflow-agent/flow.py)。DecideAction 让模型选择搜索或回答。SearchWeb 把结果追加到 context，再回到决策点。AnswerQuestion 汇总答案并结束。箭头表示下一步去哪里。
2. 打开 [框架源码](audit/pocketflow/__init__.py)，从 Flow._orch 的 while 开始。每轮调用当前节点的 _run，再按返回的动作名查 successors。BaseNode._run 依次调用 prep 取数据、exec 做计算、post 写回共享字典并返回动作。减号和右移运算符在这里用来登记路由。
3. 打开 [agent.py](audit/agent.py)，从底部 audit 入口往上读。plan 从一句话中提取字段，默认示例得到两个待核查项。shared 是单次请求的工作区，pending 放剩余任务，claim 放当前任务，checks 保存证据。
4. Decide 每轮取出一项。Check 根据字段读取订单或政策，只把核查结果写回。第一次返回 decide 时还剩退货期限，第二次返回时队列为空，于是转向 Report。每轮消耗一项，最多核查两项。
5. Report 优先报告冲突。缺少证据或没有可核查字段时转人工。只有全部已提取字段匹配才显示“已核字段一致”。看 [测试](audit/test_agent.py) 了解分支行为。

## 模型与边界

默认采用规则路由。可选运行 python audit/agent.py --ollama，需本机已有 Ollama 服务及 qwen2.5:3b 模型，可通过 AUDIT_MODEL 改名。模型独立抽取字段，与规则不一致或请求超时时转人工。模型不决定事实真伪。测试使用模拟模型，未验证真实推理服务。

只用于模拟数据。没有客户身份验证。规则仅识别两种状态和数字天数，复杂语句可能漏判或误判，例如把配送天数误当退货期限。不能据此自动放行整段答复。

## 来源

沿用 [PocketFlow Agent 示例](https://github.com/The-Pocket/PocketFlow/tree/f74d023f93607b8c3268133339a5e532a949898c/cookbook/pocketflow-agent) 的决策循环，重写质检节点和测试。随附 PocketFlow 核心源码及 [MIT 许可](audit/pocketflow/LICENSE)，版权归 Zachary Huang。

