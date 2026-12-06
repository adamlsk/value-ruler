# 价值标尺 · Value Ruler

[![SkillHub 版本](https://img.shields.io/badge/SkillHub-v1.3.3-1F6FEB)](https://www.skillhub.cn/skills/user_40898118/stock-fair-value-valuation)
[![许可](https://img.shields.io/badge/License-All%20Rights%20Reserved-8A8A8A)](#七版权与使用许可)

> 给一家 **A 股或美股**公司的名字，技能从公开财报里取数，按统一规则算出**每股合理价值**。
> 每次测算自动输出一张藏蓝看板图，含财报数据、合理价值、规则依据，底部自带版权标记。看板支持**中文与英文**两种语言。

![价值标尺 · 使用说明看板](assets/usage-board.png)

---

## 一、它能做什么

- **读财报**：从公开渠道取最新财务数据，逐项核对来源和报告期
- **按市场选规则**：A 股走传统册／新兴册，美股走美股册，路由只换参数与口径、不改计算链
- **按规则算**：先判断公司属于哪一类资产属性，再按对应的评分表或路由表取值、代入公式
- **出结果**：给出每股合理价值，以及偏低／合理／偏高三个价值情景
- **给依据**：用了哪些财报数字、打了多少分、为什么取这个档位，全部列清楚

**价值投资立场**：只看公司自己赚多少、资产值多少，不看股价、不看市值、不听市场一致预期。

> **致敬沃伦·巴菲特的价值投资理念**
> **投资就是选择伟大的公司，与其一起成长。**
> 本技能沿用这一理念——用公开财报衡量公司自身价值，不问市场报价、不猜市场情绪。谨以此致敬。
> （此处仅为理念致敬，与本技能作者无关联，亦不代表巴菲特本人对本技能有任何认可或背书。）

**同一把尺子**：所有公司用同一套内核与同一把尺子，不因公司名气、热度或谁持有而调整参数——不偏袒任何一家公司。

**支持 A 股与美股**（港股及其他市场不在范围内）。不给买卖点、不给仓位、不给投资建议；三个价值情景是合理价值的上下浮动，不是交易点位。

---

## 二、怎么触发

直接说需求即可，不用记命令：

- "帮我算一下某公司的合理价值"
- "按财报算算这家 A 股每股值多少钱"
- "这家美股值多少钱" / "US stock fair value"
- "复核一下这个合理价值算得对不对"
- "对比这几家公司的合理价格"

给出公司名称或代码就行：A 股用 6 位证券代码，美股用 ticker。技能会先确认标的、市场和财报期（默认最新已披露财报）。港股等不支持的标的会明确拒绝。

**看板语言**：默认中文；用英文提问时会自动输出英文看板，也可以直接说"给我英文版看板"。

---

## 三、数据从哪来

按公开程度优先：

1. 公司财报原文（PDF）——逐页读，不凭记忆填数
2. 公开财务数据接口
3. 第三方财经站点

**提示**：可结合使用东方财富妙想（mx-data）技能获取最新财务数据，其美股库覆盖美股财务字段。该数据源为可选项，需使用者自行开通；本技能不绑定或内嵌任何密钥。

每个数字都记录来源和报告期。某项数据确实取不到时，按规则取保守档并注明"数据不可得"。

---

## 四、你会拿到什么

**一张看板图**，四个区块：

- **核心结论**：直接告诉你「这家公司目前值多少钱（每股）」+ 偏低／目前值／偏高三个价值情景
- **红色重要提示**：仅作合理价值评估，不构成投资决策或买卖交易建议，投资有风险、入市需谨慎
- **财报数据**：参与计算的每股净资产、每股盈利、净资产收益率、分红比例等
- **走势图表**：营业收入与净利润、净资产收益率与毛利率
- **规则依据**：用了哪套规则、打了哪些分、数据缺口

通俗标签，不出现任何专业符号，拿到图即可看懂。看板底部带版权标记、生成时间和编号，核心结论区带醒目风险提示。币种按市场自动切换（A 股显示「元」，美股显示「美元／USD」）。

### 成果看板示例（虚构演示数据）

![成果看板示例](assets/result-demo.png)

> ⚠ 上图为**虚构演示数据**。公司名称、代码与全部数字均为示例，仅用于展示输出样式，不对应任何真实上市公司，不构成投资建议。

---

## 五、覆盖范围与规则选择

> ⚠ **先说清能力边界**：本技能**自动实现的是 EPE（内生合理 PE）主链**，适用于盈利稳定、净资产为正的公司。方法论里还定义了 PB-ROE／EV-EBITDA／PS／SOTP／金融三链／强周期正常化 PE 等方法，用于银行保险券商、未盈利、强周期、多元业务等标的——**这些方法目前只有规则文档，没有自动脚本**。遇到这类标的，技能会明确告诉你「需要哪种方法、暂无自动实现」，并按规则手工逐步列式计算（全程可复算），不会硬套 EPE 给出错误结果。

**A 股**

| 类别 | 覆盖行业 | 自动化程度 |
|---|---|---|
| 成熟行业 | 消费品牌、医药成熟、水电/公用事业、面板、航运、锂电材料、多晶硅、化工/养殖 | EPE 主链，自动 |
| 成熟行业 | 煤炭/有色（强周期） | 需正常化 PE，**手工列式** |
| 成熟行业 | 银行/保险/券商 | 需 PB-ROE / P-EV，**手工列式** |
| 成熟行业 | 多元集团 | 需 SOTP 分部估值，**手工列式** |
| 新兴行业 | AI 算力/服务器、光模块/液冷、半导体设备/材料、芯片设计 Fabless、SoC、创新医疗器械、创新药、光伏逆变器、储能系统集成、商业航天、互联网平台、SaaS | EPE 主链，自动（未盈利标的转 PS，**手工列式**） |

行业只是找规则的线索，最终看公司自身资产和盈利特点。以扣非每股收益为主；亏损或特殊资产类型按规则改用其他方法。

**美股**

按资产属性路由（U01–U12），不依赖行业清单：

| 路由 | 适用标的 | 方法 | 自动化程度 |
|---|---|---|---|
| U01 | 银行/保险/券商 | PB-ROE / P-EV | **手工列式** |
| U02-a | 亏损但近 5 年 GAAP 净利率中位 > 0 | 正常化盈利 + EPE | 自动 |
| U02-b | 亏损且无法论证稳态盈利 | 不可估值，列缺项清单 | 自动 |
| U03 | 重资产高折旧（晶圆制造/航空/电信） | EPE 主锚 + EV/EBITDA 口径校验 | 自动（校验项手工） |
| U04 | 强周期（近 5–10 年 GAAP 净利 max/min ≥ 3） | 正常化利润 + EPE | 自动 |
| U05 | 多元业务（任一板块收入 ≥20%） | SOTP 分部估值 | **手工列式** |
| U06 | ROE₁ > 100% 或净资产 ≤ 0（长期回购压缩） | EPE + 配对还原 | 自动 |
| U07 | 60% < ROE₁ ≤ 100%（高 ROE 观察区） | EPE 原始轨道 + 40% 情景披露 | 自动 |
| U08–U10 | 软件平台／消费医药品牌／硬件半导体设计 | EPE 主锚 | 自动 |
| U11 | 未上市 / ADR 存疑 / 财务不可追溯 | 不可估值，列缺项清单 | 自动 |
| U12 | 其余盈利稳定标的 | EPE 主锚 | 自动 |

美股与 A 股的关键口径差异：每股收益取 **GAAP 摊薄、TTM（最近四个已披露季度之和）**，每股净资产取**最新已披露季度末**权益（均不构造扣非）；**每股净资产与正常化每股收益的分母统一取与每股收益同口径的加权平均摊薄股本**，期末已发行普通股只作对账、差异超 5% 须披露成因；一次性损益只识别披露、不剔除；**回购不计入分红率**；长期回购压低净资产导致 ROE 失真时触发配对还原；**综合系数默认 1.00**（不叠加五维打分，避免重复计价）。美股的净资产收益率、分红率与强周期判据仍用**近 3—5 个完整财年**的多年窗口，以穿越周期。

完整规则见 [`references/methodology.md`](references/methodology.md)（A 股）与 [`references/us-methodology.md`](references/us-methodology.md)（美股），给 AI 执行用，使用者无需阅读。

---

## 六、使用前须知

- **支持 A 股与美股**；港股及其他市场不在范围内。
- **财报数字决定结果质量**：抄错数、混用口径会导致结果失真。
- **这是规则化估算，不是精确预测**；参数按客观档位取值，不按期望价格反推。
- **市场价格不参与计算**：刻意不用现价、市值、目标价共识做输入或校准，所以结果可能与市场共识差很多，这属于正常现象。
- **不偏袒任何公司**：同一套内核、同一组档位，谁用都一样。
- **美股以美元本币计价**，不折算人民币；汇率风险需自行考虑。
- **本技能输出不构成投资建议**，据此操作风险自担。

---

## 七、版权与使用许可

本技能著作权归技能作者所有，保留所有权利（作者选择不公开姓名）。

- **允许**：个人学习、研究、记录等非商业使用
- **禁止**：转售倒卖、冒充原创、抹除看板版权标记、未经授权二次发布（作者本人发布到 SkillHub 不在此限）

用技能生成的每张看板，底部都会自动写入版权标记、生成时间和编号，请勿删除或改写。完整条款见 [`LICENSE.md`](LICENSE.md)。如需商业授权或二次分发，请取得作者书面许可。

---

## 八、安装

**从技能市场安装（推荐）**：WorkBuddy 左侧边栏 → **专家·技能·连接器** → **技能** 页签 → 技能市场，找到本技能，点卡片右上角 **+** 号即可安装，**无需解压**。也可以在对话里说"帮我找价值标尺技能"，确认后自动安装。装完在「已安装」里启用即可对话调用。

命令行安装：

```bash
skillhub install stock-fair-value-valuation --namespace user_40898118
```

**本地技能包导入**：技能板块 → **添加技能 → 上传技能**，选中本仓库的 [`stock-fair-value-valuation.zip`](stock-fair-value-valuation.zip)，系统自动配置，同样无需手动解压。

---

## 九、仓库结构

```
├── SKILL.md                      技能主文件（市场路由 + 工作流 + 校验清单）
├── references/
│   ├── methodology.md            A 股册：路由判定、打分卡、参数档位、系数链
│   └── us-methodology.md         美股册：U01–U12 路由、GAAP 口径、参数表
├── scripts/
│   ├── epe.py                    EPE 剩余收益引擎（Decimal 28 位精度）
│   └── render_board.py           看板渲染器（--lang zh|en，--market cn|us）
├── assets/                       说明看板与演示看板（中英各一版）
├── CHANGELOG.md                  版本更新日志
├── LICENSE.md                    使用许可
└── stock-fair-value-valuation.zip  可直接上传的技能包
```

---

# Value Ruler — Overview (English)

Give the name of an **A-share or US-listed** company. The skill pulls figures from public filings, applies one unified rule set, and computes **fair value per share**. It then generates a dashboard in Chinese or English. It outputs fair value and a valuation range only — no buy/sell signals, no position sizing, no investment advice.

![Value Ruler · User Guide](assets/usage-board-en.png)

**How it works.** The skill routes by market: A-shares use the traditional or emerging-industry rule book; US stocks use an asset-attribute router (U01–U12). Routing switches only the parameter set and data conventions — the calculation chain itself is identical across markets. Market prices, market capitalisation and consensus targets are never used as inputs or calibration.

**Scope — please read.** The automated path is the EPE main chain, for companies with stable earnings and positive equity. Banks, insurers, brokers, loss-making, highly cyclical and multi-segment companies need PB-ROE / P-EV / PS / SOTP / normalised PE. Those methods are documented in the rule books but not yet scripted: the skill says so explicitly and works through them step by step (fully reproducible), rather than forcing EPE and returning a wrong number.

**What you get.** A dashboard with the fair value per share, a low / fair / high case range (±15% around fair value), the financial inputs used, operating trends, and the basis for every parameter choice. Currency follows the market: CNY for A-shares, USD for US stocks, with no FX conversion in the calculation.

**US conventions.** EPS is GAAP diluted on a TTM basis (sum of the latest four reported quarters) and book value per share uses the latest reported quarter-end equity; the share count behind book value per share and normalised EPS is the weighted-average diluted share count consistent with EPS, with period-end shares outstanding kept only as a reconciliation item; non-recurring items are disclosed but not stripped out; buybacks are excluded from the payout ratio; the composite factor defaults to 1.00. ROE, the payout ratio and the cyclicality test still use multi-year windows of the latest 3–5 full fiscal years, so they span the cycle.

### Demo dashboard (fictional data)

![Demo dashboard](assets/result-demo-en.png)

> ⚠ The demo dashboard above uses **fictional data**. The company name, ticker and all figures are illustrative only and do not correspond to any real listed company. Nothing here is investment advice.

**Install**

```bash
skillhub install stock-fair-value-valuation --namespace user_40898118
```

Full rule books: [`references/methodology.md`](references/methodology.md) (A-shares) and [`references/us-methodology.md`](references/us-methodology.md) (US stocks).

---

**In tribute to the value-investing philosophy of Warren Buffett.** Investing is about choosing great companies and growing with them. This skill measures what a company earns and owns — never what the market is willing to pay. This is a tribute to the idea only; it implies no endorsement.
