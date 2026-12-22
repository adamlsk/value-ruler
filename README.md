# 价值标尺 · Value Ruler

给一家 **A 股或美股**公司的名字，按公开财报和统一规则算出**每股合理价值**。不看股价、不看市值、不给买卖点。

![说明看板](assets/usage-board.png)

---

## 三图速览

**① 说明看板**——能做什么、怎么触发、覆盖哪些市场（上图）。

**② 成果看板**——实际输出长什么样（下图，虚构演示数据）。

![成果看板示例](assets/result-demo.png)

> ⚠ 上图为**虚构演示数据**，公司名与全部数字均为示例，仅展示样式，不对应任何真实公司，不构成投资建议。

**③ 本次更新**——规则同步了什么、有没有影响估值（下图）。

![本次更新看板](assets/change-board.png)

---

## 怎么用

直接说需求，不用记命令：

- "帮我算一下某公司的合理价值"
- "这家美股值多少钱" / "US stock fair value"
- "复核一下这个合理价值算得对不对" / "对比这几家的合理价格"

给公司名即可：A 股用 6 位代码，美股用 ticker。默认中文看板，英文提问出英文看板。

## 你会拿到什么

**一张看板图**：核心结论（每股合理价值 + 偏低／合理／偏高三个价值情景）、财报数据、走势图表、规则依据。底部带版权标记、生成时间和编号，核心结论区带醒目风险提示。通俗标签，拿到即可看懂。

## 覆盖与边界

- **自动实现**：EPE 主链，适用盈利稳定、净资产为正的公司（A 股传统/新兴册、美股 U01–U12 路由）。
- **手工列式**：银行保险券商、未盈利、强周期、多元业务等需 PB-ROE／P-EV／PS／SOTP／正常化 PE，技能会说明"暂无自动实现"并按规则逐步计算，不硬套 EPE。
- **不做**：买卖点、仓位、目标价、投资建议；港股及其他市场不在范围内。

完整规则见 `references/methodology.md`（A 股）与 `references/us-methodology.md`（美股），给 AI 执行用，使用者无需阅读。

## 安装

技能市场搜"价值标尺"点 + 即可；或命令行：

```bash
skillhub install stock-fair-value-valuation --namespace user_40898118
```

## 版权

著作权归作者所有，保留所有权利。允许个人学习研究等非商业使用；禁止转售、冒充原创、抹除看板版权标记、未经授权二次发布。看板底部版权标记请勿删除或改写。完整条款见 `LICENSE.md`。

---

# Value Ruler — Overview (English)

Give an **A-share or US-listed** company name. The skill computes **fair value per share** from public filings using one unified rule set — no market price, no buy/sell signals, no investment advice.

![Value Ruler · User Guide](assets/usage-board-en.png)

**How it works.** A-shares use the traditional / emerging rule book; US stocks route by asset attributes (U01–U12). Routing switches only parameters and data conventions, never the calculation chain. Market prices and consensus targets are never used as inputs.

![Demo dashboard (fictional data)](assets/result-demo-en.png)

> ⚠ The demo uses **fictional data** for layout illustration only — no real company, no investment advice.

![What's New](assets/change-board-en.png)

**What you get.** One dashboard: fair value per share, a low/fair/high range (±15%), the financial inputs used, operating trends, and the basis for each parameter. CNY for A-shares, USD for US stocks.

**Scope.** The automated path is the EPE main chain (stable earnings, positive equity). Banks, loss-making, cyclical and multi-segment names need PB-ROE / P-EV / PS / SOTP / normalised PE — documented but not scripted; the skill states this and computes step by step rather than forcing EPE.

**Install:** `skillhub install stock-fair-value-valuation --namespace user_40898118`

Full rules: `references/methodology.md` (A-shares), `references/us-methodology.md` (US stocks).

*In tribute to the value-investing idea of choosing great companies and growing with them. A tribute to the idea only — no endorsement implied.*
