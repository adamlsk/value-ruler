#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
合理价值看板渲染器（零第三方依赖核心）。

用法：
    python render_board.py data.json --out 输出路径.png [--lang zh|en] [--market cn|us]

参数：
    data      数据 JSON 文件路径
    --out     输出路径（.png 或 .html）
    --lang    输出语言：zh（默认，中文）/ en（英文）
    --market  市场：cn（默认，A 股）/ us（美股）。影响标题、币种与公式文案。
              若 JSON 内含「市场」字段则自动识别，本参数优先。

data.json 字段（中文键名，--lang en 时自动映射为英文标签；亦可直接使用英文键名）：
{
  "市场": "cn",
  "公司": "某公司",
  "代码": "000000",
  "报告期": "2025 年年报",
  "适用规则": "成熟行业",
  "每股合理价值": 73.13,
  "价值情景": {"偏低": 62.16, "合理": 73.13, "偏高": 84.10},
  "财报输入": {
      "每股净资产": "18.30 元",
      "每股盈利（扣非）": "3.51 元",
      "净资产收益率": "19.2%",
      "分红比例": "30.0%"
  },
  "经营数据": {
      "年份": ["前三年", "前二年", "上年", "最新"],
      "营业收入": [1200, 1450, 1680, 2140],
      "净利润": [90, 110, 135, 180],
      "净资产收益率": [16.8, 18.2, 19.0, 19.2],
      "毛利率": [21.0, 22.5, 23.2, 23.8]
  },
  "依据说明": ["用到的财报数字…", "各维度打分…", "数据缺口…"]
}

输出：
  默认写 HTML（与 out 同目录，后缀 .html）。
  若环境安装 playwright 且有 Chromium/Edge，自动追加输出 PNG。
  脚本主体不依赖任何第三方库；PNG 转换是可选增强。
"""
import argparse
import html
import json
import os
import sys
import uuid
from datetime import datetime

# ---------------------------------------------------------------------------
# 多语言标签表。zh 为默认；en 为英文版。
# 市场相关文案按 (lang, market) 取值，未单独定义时回落到 zh/cn。
# ---------------------------------------------------------------------------
T = {
    'zh': {
        'doc_title': '合理价值看板',
        'h1': {'cn': 'A 股合理价值测算 · 结果看板', 'us': '美股合理价值测算 · 结果看板'},
        'tagline': '价值投资 · 同一把尺子不偏袒',
        'tag_invest': '价值投资',
        'tag_market': {'cn': 'A 股', 'us': '美股'},
        'tag_fair': '一视同仁',
        'default_company': '某公司',
        'default_period': '最新已披露财报',
        'default_rule': '成熟行业',
        'card_core': '核心结论',
        'price_title': '这家公司目前值多少钱（每股）',
        'currency': {'cn': '元', 'us': '美元'},
        'price_sub': '按最新公开财报 · 用统一规则测算',
        'eq': {
            'cn': '每股盈利 × 合理市盈率 × 调整系数 = 每股合理价值',
            'us': '每股盈利 × 合理市盈率 × 综合系数（1.00）= 每股合理价值',
        },
        'eq_sub': '只看公司自身价值，不看现价、不看市值、不听市场预期',
        'scene_low': '偏低情景',
        'scene_mid': '目前值',
        'scene_high': '偏高情景',
        'scene_low_sub': '合理价 −15%',
        'scene_mid_sub': '中性情形',
        'scene_high_sub': '合理价 +15%',
        'scene_note': '三个情景是合理价值的上下浮动区间，不是买卖点位。',
        'disc_title': '重要提示',
        'disc_body': ('本结果仅对公司进行合理价值评估，不构成任何投资决策依据或买卖交易建议。'
                      '投资有风险，投资需谨慎；请独立判断并自行承担投资决策的全部后果。'),
        'card_inputs': '参与计算的财报数据',
        'inputs_fallback_t': '财报输入',
        'inputs_fallback_v': '见依据说明',
        'card_trend': '经营走势',
        'chart_rev_profit': '营业收入与净利润',
        'chart_roe_gross': '净资产收益率与毛利率（%）',
        'card_profitability': '盈利能力走势',
        'card_basis': '依据说明',
        'basis_fallback': '详见依据说明',
        'basis_note': '财报数字不实、口径混用会让结果失真。本结果为规则化估算，不构成投资建议。',
        'legend_rev': '营业收入',
        'legend_profit': '净利润',
        'legend_roe': '净资产收益率',
        'legend_gross': '毛利率',
        'empty_trend': '无经营数据，图表略',
        'empty_profit': '无盈利能力数据，图表略',
        'sign_rights': '© 2026 · 保留所有权利',
        'sign_license': '未经授权不得转售或冒充原创',
        'sign_time': '生成时间',
        'sign_serial': '编号',
    },
    'en': {
        'doc_title': 'Fair Value Dashboard',
        'h1': {'cn': 'A-Share Fair Value · Result Dashboard',
               'us': 'US Stock Fair Value · Result Dashboard'},
        'tagline': 'Value Investing · One Ruler for All',
        'tag_invest': 'Value Investing',
        'tag_market': {'cn': 'A-Share', 'us': 'US Stock'},
        'tag_fair': 'Impartial',
        'default_company': 'Sample Co.',
        'default_period': 'Latest Disclosed Report',
        'default_rule': 'Mature Industry',
        'card_core': 'Core Conclusion',
        'price_title': 'What This Company Is Worth (per Share)',
        'currency': {'cn': 'CNY', 'us': 'USD'},
        'price_sub': 'From latest public filings · Unified rule set',
        'eq': {
            'cn': 'EPS × Fair PE × Adjustment Factor = Fair Value per Share',
            'us': 'EPS × Fair PE × Composite Factor (1.00) = Fair Value per Share',
        },
        'eq_sub': 'Company value only — no market price, no market cap, no consensus',
        'scene_low': 'Low Case',
        'scene_mid': 'Fair Value',
        'scene_high': 'High Case',
        'scene_low_sub': 'Fair value −15%',
        'scene_mid_sub': 'Base case',
        'scene_high_sub': 'Fair value +15%',
        'scene_note': 'The three cases are a valuation range around fair value, not buy or sell levels.',
        'disc_title': 'Important Notice',
        'disc_body': ('This result is a fair value assessment only. It is not investment advice and '
                      'does not constitute a recommendation to buy or sell. Investing involves risk; '
                      'please make your own independent judgment and bear all consequences of your decisions.'),
        'card_inputs': 'Financial Inputs Used',
        'inputs_fallback_t': 'Financial inputs',
        'inputs_fallback_v': 'See basis notes',
        'card_trend': 'Operating Trend',
        'chart_rev_profit': 'Revenue and Net Income',
        'chart_roe_gross': 'ROE and Gross Margin (%)',
        'card_profitability': 'Profitability Trend',
        'card_basis': 'Basis Notes',
        'basis_fallback': 'See basis notes',
        'basis_note': 'Inaccurate or mixed-basis figures distort the result. This is a rule-based estimate, not investment advice.',
        'legend_rev': 'Revenue',
        'legend_profit': 'Net Income',
        'legend_roe': 'ROE',
        'legend_gross': 'Gross Margin',
        'empty_trend': 'No operating data; chart omitted',
        'empty_profit': 'No profitability data; chart omitted',
        'sign_rights': '© 2026 · All Rights Reserved',
        'sign_license': 'No unauthorized resale or passing off as original',
        'sign_time': 'Generated',
        'sign_serial': 'Serial',
    },
}

# ---------------------------------------------------------------------------
# JSON 键名别名：中文键 <-> 英文键。读取时双向兼容，渲染时按 lang 输出标签。
# ---------------------------------------------------------------------------
KEY_ALIASES = {
    '公司': 'company',
    '代码': 'code',
    '报告期': 'period',
    '适用规则': 'rule',
    '每股合理价值': 'fair_value',
    '合理价格': 'fair_value',
    '价值情景': 'scenes',
    '偏低': 'low',
    '合理': 'mid',
    '偏高': 'high',
    '财报输入': 'inputs',
    '经营数据': 'operations',
    '年份': 'years',
    '营业收入': 'revenue',
    '净利润': 'net_income',
    '净资产收益率': 'roe',
    '毛利率': 'gross_margin',
    '依据说明': 'basis',
}

# 反向映射（英文键 -> 中文键），用于把英文键名归一
KEY_REVERSE = {}
for _zh, _en in KEY_ALIASES.items():
    KEY_REVERSE.setdefault(_en, _zh)

# 财报输入里常见字段的中英对照（自由键名，命中即翻译，未命中原样输出）
INPUT_LABELS = {
    '每股净资产': 'Book Value per Share',
    '每股盈利（扣非）': 'EPS (ex-non-recurring)',
    '每股盈利': 'EPS',
    '每股盈利（GAAP 摊薄）': 'EPS (GAAP diluted)',
    '净资产收益率': 'ROE',
    '分红比例': 'Payout Ratio',
    '营业收入（去年）': 'Revenue (last year)',
    '净利润（去年）': 'Net Income (last year)',
    '毛利率': 'Gross Margin',
    '研发费用率': 'R&D Expense Ratio',
    '净利率': 'Net Margin',
    '资产负债率': 'Debt-to-Assets',
    '净债务': 'Net Debt',
    '摊薄股本': 'Diluted Shares',
    '回购金额': 'Buyback Amount',
    '少数股东权益占比': 'Minority Interest %',
    '终值占比': 'TV Share',
    '永续增长率': 'Terminal Growth',
    '股权成本': 'Cost of Equity',
    '显性期': 'Explicit Period',
    '超额收益保留率': 'Excess Return Retention',
}

# 年份标签（经营数据.年份）常见取值的中英对照
YEAR_LABELS = {
    '前三年': 'Y-3',
    '前二年': 'Y-2',
    '前一年': 'Y-1',
    '上年': 'Y-1',
    '去年': 'Last Yr',
    '最新': 'Latest',
    '今年': 'This Yr',
}


def esc(s):
    return html.escape(str(s), quote=True)


def num(x, digits=4):
    """数字格式化：整数位不裁零（避免 1200 显示成 12）。"""
    try:
        s = f"{float(x):.{digits}f}"
        return s.rstrip('0').rstrip('.') if digits > 0 and '.' in s else s
    except (TypeError, ValueError):
        return str(x)


def price_num(x):
    """价格固定两位小数。"""
    try:
        return f"{float(x):.2f}"
    except (TypeError, ValueError):
        return str(x)


def get_field(d, zh_key, default=None):
    """按中文键取值，兼容英文键名。"""
    if zh_key in d:
        return d[zh_key]
    en_key = KEY_ALIASES.get(zh_key)
    if en_key and en_key in d:
        return d[en_key]
    return default


def norm_sub(d, zh_key, default=None):
    """取子字典并把其中的键名归一为中文键，便于统一读取。"""
    sub = get_field(d, zh_key, default)
    if not isinstance(sub, dict):
        return {}
    out = {}
    for k, v in sub.items():
        out[KEY_REVERSE.get(k, k)] = v
    return out


def tr_label(label, lang):
    """翻译自由键名（财报输入字段、年份标签）。"""
    if lang != 'en':
        return label
    return INPUT_LABELS.get(label, YEAR_LABELS.get(label, label))


def _align_series(years, *series):
    """把各序列对齐到 years 的长度，缺项补 None。

    看板允许「经营数据」部分缺失（例如只给了营收与净利润、没给毛利率），
    但 years 与各数值序列长度不一致时，原实现会 IndexError 直接崩掉整张看板。
    这里统一按 years 长度截断／补齐，补齐项为 None，由调用方决定是否跳过。
    """
    if not years:
        return [], [None] * len(years)
    n = len(years)
    out = []
    for s in series:
        s = list(s) if s else []
        if len(s) >= n:
            out.append(s[:n])
        else:
            out.append(s + [None] * (n - len(s)))
    return list(years), out


def _num(v):
    """安全转 float；None / 非数字返回 None（供图表跳过该点）。"""
    if v is None:
        return None
    try:
        return float(str(v).replace(',', '').replace('%', ''))
    except (TypeError, ValueError):
        return None


def bars_svg(years, rev, profit, t):
    """营收与净利润柱状图，数值直接内嵌标签。"""
    if not years or not rev:
        return '<div style="color:#8aa0bb;font-size:12px">%s</div>' % esc(t['empty_trend'])
    years, (rev, profit) = _align_series(years, rev, profit)
    rev = [_num(x) for x in rev]
    profit = [_num(x) for x in profit]
    n = len(years)
    w, h = 500, 170
    left, right, top, bottom = 40, 10, 30, 30
    plot_h = h - top - bottom
    nums = [x for x in rev + profit if x is not None]
    if not nums:
        return '<div style="color:#8aa0bb;font-size:12px">%s</div>' % esc(t['empty_trend'])
    vmax = max(nums + [1]) * 1.15
    slot = (w - left - right) / n
    p = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for gy in (top, top + plot_h / 2, top + plot_h):
        p.append(f'<line x1="{left}" y1="{gy:.0f}" x2="{w-right}" y2="{gy:.0f}" stroke="#e2eaf3"/>')
    p.append(f'<line x1="{left}" y1="{top+plot_h}" x2="{w-right}" y2="{top+plot_h}" stroke="#cbd7e5"/>')
    for i in range(n):
        cx = left + slot * i + slot / 2
        rv = rev[i] if i < len(rev) else None
        pv = profit[i] if i < len(profit) else None
        rh = (rv / vmax * plot_h) if rv is not None else 0
        ph = (pv / vmax * plot_h) if pv is not None else 0
        p.append(f'<rect x="{cx-24:.1f}" y="{top+plot_h-rh:.1f}" width="22" height="{rh:.1f}" fill="#12365f"/>')
        p.append(f'<rect x="{cx+2:.1f}" y="{top+plot_h-ph:.1f}" width="22" height="{ph:.1f}" fill="#7fb0e4"/>')
        if rv is not None:
            p.append(f'<text x="{cx-13:.1f}" y="{top+plot_h-rh-4:.1f}" font-size="11" fill="#12365f" text-anchor="middle">{esc(num(rv,0))}</text>')
        if pv is not None and ph > 0:
            p.append(f'<text x="{cx+13:.1f}" y="{top+plot_h-ph-4:.1f}" font-size="10" fill="#5d8cc0" text-anchor="middle">{esc(num(pv,0))}</text>')
        p.append(f'<text x="{cx:.1f}" y="{h-8}" font-size="11" fill="#5d7292" text-anchor="middle">{esc(str(years[i]))}</text>')
    p.append(f'<rect x="{left}" y="8" width="11" height="11" fill="#12365f"/><text x="{left+16}" y="18" font-size="11" fill="#5d7292">{esc(t["legend_rev"])}</text>')
    p.append(f'<rect x="{left+90}" y="8" width="11" height="11" fill="#7fb0e4"/><text x="{left+106}" y="18" font-size="11" fill="#5d7292">{esc(t["legend_profit"])}</text>')
    p.append('</svg>')
    return ''.join(p)


def lines_svg(years, roe, gross, t):
    """净资产收益率与毛利率折线图，数值直接内嵌标签。"""
    if not years or not roe:
        return '<div style="color:#8aa0bb;font-size:12px">%s</div>' % esc(t['empty_profit'])
    years, (roe, gross) = _align_series(years, roe, gross)
    roe = [_num(x) for x in roe]
    gross = [_num(x) for x in gross]
    n = len(years)
    vals = [x for x in roe + gross if x is not None]
    if not vals:
        return '<div style="color:#8aa0bb;font-size:12px">%s</div>' % esc(t['empty_profit'])
    w, h = 500, 170
    left, right, top, bottom = 40, 10, 30, 30
    plot_h = h - top - bottom
    vmin, vmax = max(0, min(vals) - 5), max(vals) + 5
    span = max(vmax - vmin, 1)
    slot = (w - left - right) / n

    def y(v):
        return top + plot_h - (float(v) - vmin) / span * plot_h

    p = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for gy in (top, top + plot_h / 2, top + plot_h):
        p.append(f'<line x1="{left}" y1="{gy:.0f}" x2="{w-right}" y2="{gy:.0f}" stroke="#e2eaf3"/>')

    def poly(data, color):
        """只连相邻的连续有效点，缺失点断开而非报错。"""
        seg = []
        for i, v in enumerate(data):
            if v is None:
                if len(seg) > 1:
                    p.append(f'<polyline points="{" ".join(seg)}" fill="none" stroke="{color}" stroke-width="3"/>')
                seg = []
                continue
            seg.append(f'{left+slot*i+slot/2:.1f},{y(v):.1f}')
        if len(seg) > 1:
            p.append(f'<polyline points="{" ".join(seg)}" fill="none" stroke="{color}" stroke-width="3"/>')
        for i, v in enumerate(data):
            if v is None:
                continue
            cx = left + slot * i + slot / 2
            p.append(f'<circle cx="{cx:.1f}" cy="{y(v):.1f}" r="4" fill="{color}"/>')

    poly(roe, '#12365f')
    poly(gross, '#c99a35')
    for i, v in enumerate(roe):
        if v is None:
            continue
        cx = left + slot * i + slot / 2
        p.append(f'<text x="{cx:.1f}" y="{y(v)-10:.1f}" font-size="11" fill="#12365f" text-anchor="middle">{esc(num(v,1))}</text>')
    for i in range(n):
        cx = left + slot * i + slot / 2
        p.append(f'<text x="{cx:.1f}" y="{h-8}" font-size="11" fill="#5d7292" text-anchor="middle">{esc(str(years[i]))}</text>')
    for i, v in enumerate(gross):
        if v is None:
            continue
        cx = left + slot * i + slot / 2
        p.append(f'<text x="{cx:.1f}" y="{y(v)-10:.1f}" font-size="11" fill="#a3761b" text-anchor="middle">{esc(num(v,1))}</text>')
    p.append(f'<rect x="{left}" y="8" width="11" height="11" fill="#12365f"/><text x="{left+16}" y="18" font-size="11" fill="#5d7292">{esc(t["legend_roe"])}</text>')
    p.append(f'<rect x="{left+120}" y="8" width="11" height="11" fill="#c99a35"/><text x="{left+136}" y="18" font-size="11" fill="#5d7292">{esc(t["legend_gross"])}</text>')
    p.append('</svg>')
    return ''.join(p)


def build_html(d, lang='zh', market=None):
    t = T.get(lang, T['zh'])

    # 市场判定：显式参数优先，其次 JSON「市场」字段，最后默认 cn
    if market not in ('cn', 'us'):
        raw = d.get('市场', d.get('market', 'cn'))
        market = 'us' if str(raw).strip().lower() in ('us', '美股', 'usa') else 'cn'

    company = get_field(d, '公司', t['default_company'])
    code = get_field(d, '代码', '')
    period = get_field(d, '报告期', t['default_period'])
    rule = get_field(d, '适用规则', t['default_rule'])
    price = get_field(d, '每股合理价值', 0)
    scenes = norm_sub(d, '价值情景', {})
    try:
        price_f = float(price)
    except (TypeError, ValueError):
        price_f = 0.0
    low = scenes.get('偏低', price_f * 0.85 if price_f else 0)
    mid = scenes.get('合理', price)
    high = scenes.get('偏高', price_f * 1.15 if price_f else 0)
    inputs = norm_sub(d, '财报输入', {})
    op = norm_sub(d, '经营数据', {})
    basis = get_field(d, '依据说明', []) or []
    series = uuid.uuid4().hex[:8].upper()
    stamp = datetime.now().strftime('%Y-%m-%d %H:%M')

    chips = ''.join(
        f'<div class="ic"><div class="t">{esc(tr_label(k, lang))}</div><div class="v">{esc(v)}</div></div>'
        for k, v in inputs.items()
    ) or ('<div class="ic"><div class="t">%s</div><div class="v">%s</div></div>'
          % (esc(t['inputs_fallback_t']), esc(t['inputs_fallback_v'])))

    bl = ''.join(f'<li>{esc(x)}</li>' for x in basis) or '<li>%s</li>' % esc(t['basis_fallback'])

    years = [tr_label(y, lang) for y in op.get('年份', [])]

    return f'''<!DOCTYPE html>
<html lang="{'en' if lang == 'en' else 'zh-CN'}"><head><meta charset="utf-8"><title>{esc(t['doc_title'])}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:"Microsoft YaHei","PingFang SC",sans-serif;background:#f3f6fa;color:#1a2b45}}
.board{{width:1180px;padding:32px 36px 24px;background:#f3f6fa}}
.hd{{display:flex;justify-content:space-between;align-items:flex-start;border-bottom:3px solid #12365f;padding-bottom:16px;margin-bottom:20px}}
h1{{font-size:29px;color:#0b1f3a;letter-spacing:1px}}
.sub{{font-size:13px;color:#5d7292;margin-top:7px}}
.tags{{display:flex;gap:8px}}
.tag{{background:#12365f;color:#fff;font-size:12px;padding:6px 12px;border-radius:14px}}
.tag.gold{{background:#b8862b}}
.card{{background:#fff;border:1px solid #d8e1ec;border-radius:10px;padding:18px 20px;margin-bottom:16px}}
.card h2{{font-size:15px;color:#0b1f3a;margin-bottom:13px;border-left:4px solid #1e5aa8;padding-left:9px}}
.pricewrap{{display:flex;gap:16px}}
.price{{background:linear-gradient(135deg,#0b1f3a,#153d68);color:#fff;border-radius:10px;padding:22px;width:42%}}
.price .t{{font-size:14px;color:#d2e0f0;font-weight:700}}
.price .v{{font-size:46px;font-weight:700;margin:8px 0 4px}}
.price .u{{font-size:14px;color:#b9cde5}}
.price .eq{{margin-top:16px;border-top:1px solid #3a5c86;padding-top:12px;font-size:12px;color:#d2e0f0;line-height:1.8}}
.scenes{{flex:1;display:flex;gap:10px}}
.sc{{flex:1;background:#fff;border:1px solid #d8e1ec;border-radius:10px;text-align:center;padding:18px 8px}}
.sc .t{{font-size:13px;color:#5d7292}}
.sc .v{{font-size:21px;font-weight:700;color:#12365f;margin-top:10px}}
.sc.mid{{background:#12365f;border-color:#12365f}}
.sc.mid .t,.sc.mid .v{{color:#fff}}
.inputs{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}}
.ic{{background:#f5f8fc;border:1px solid #dce5f0;border-radius:7px;padding:11px 12px}}
.ic .t{{font-size:11.5px;color:#6d82a0}}
.ic .v{{font-size:17px;font-weight:700;color:#12365f;margin-top:5px}}
.charts{{display:flex;gap:16px}}
.charts>div{{flex:1}}
.chartbox{{background:#fff;border:1px solid #d8e1ec;border-radius:8px;padding:12px 14px}}
.chartbox .ct{{font-size:12.5px;font-weight:700;color:#12365f;margin-bottom:8px}}
svg{{display:block;width:100%}}
.note{{background:#fdf7e8;border-left:4px solid #c99a35;padding:10px 13px;font-size:12.5px;color:#6d5317;border-radius:5px;margin-top:12px;line-height:1.6}}
.disclaimer{{background:#fff1f0;border:2px solid #c0392b;border-radius:8px;padding:14px 18px;margin-top:16px;line-height:1.85}}
.disclaimer .dh{{font-size:14px;font-weight:700;color:#a5281b;margin-bottom:4px}}
.disclaimer .db{{font-size:13px;color:#7d2b22}}
.basis{{font-size:13px;line-height:1.9;color:#3d5678;padding-left:20px}}
.sign{{border-top:2px solid #12365f;padding-top:12px;display:flex;justify-content:space-between;align-items:center;font-size:11.5px;color:#5d7292}}
.sign b{{color:#0b1f3a}}
</style></head><body><div class="board" id="board">
<div class="hd"><div><h1>{esc(t['h1'][market])}</h1>
<div class="sub">{esc(company)}（{esc(code)}）｜{esc(period)}｜{esc(t['tagline'])}</div></div>
<div class="tags"><span class="tag">{esc(t['tag_invest'])}</span><span class="tag">{esc(t['tag_market'][market])}</span><span class="tag">{esc(rule)}</span><span class="tag gold">{esc(t['tag_fair'])}</span></div></div>

<div class="card"><h2>{esc(t['card_core'])}</h2><div class="pricewrap">
<div class="price"><div class="t">{esc(t['price_title'])}</div><div class="v">{esc(price_num(price))} <span class="u">{esc(t['currency'][market])}</span></div>
<div class="u">{esc(t['price_sub'])}</div>
<div class="eq">{esc(t['eq'][market])}<br>{esc(t['eq_sub'])}</div></div>
<div class="scenes">
<div class="sc"><div class="t">{esc(t['scene_low'])}</div><div class="v">{esc(price_num(low))}</div><div class="t">{esc(t['scene_low_sub'])}</div></div>
<div class="sc mid"><div class="t">{esc(t['scene_mid'])}</div><div class="v">{esc(price_num(mid))}</div><div class="t">{esc(t['scene_mid_sub'])}</div></div>
<div class="sc"><div class="t">{esc(t['scene_high'])}</div><div class="v">{esc(price_num(high))}</div><div class="t">{esc(t['scene_high_sub'])}</div></div>
</div></div><div class="note">{esc(t['scene_note'])}</div>
<div class="disclaimer"><div class="dh">{esc(t['disc_title'])}</div><div class="db">{esc(t['disc_body'])}</div></div></div>

<div class="card"><h2>{esc(t['card_inputs'])}</h2><div class="inputs">{chips}</div></div>

<div class="charts"><div class="card"><h2>{esc(t['card_trend'])}</h2><div class="chartbox"><div class="ct">{esc(t['chart_rev_profit'])}</div>
{bars_svg(years, op.get('营业收入', []), op.get('净利润', []), t)}</div></div>
<div class="card"><h2>{esc(t['card_profitability'])}</h2><div class="chartbox"><div class="ct">{esc(t['chart_roe_gross'])}</div>
{lines_svg(years, op.get('净资产收益率', []), op.get('毛利率', []), t)}</div></div></div>

<div class="card"><h2>{esc(t['card_basis'])}</h2><ul class="basis">{bl}</ul>
<div class="note">{esc(t['basis_note'])}</div></div>

<div class="sign"><span><b>{esc(t['sign_rights'])}</b> · {esc(t['sign_license'])}</span>
<span>{esc(t['sign_time'])} {esc(stamp)} · {esc(t['sign_serial'])} {esc(series)}</span></div>
</div></body></html>'''


def main():
    ap = argparse.ArgumentParser(description='合理价值看板渲染器 / Fair value dashboard renderer')
    ap.add_argument('data', help='数据 JSON 文件路径 / path to data JSON')
    ap.add_argument('--out', default='合理价值看板.png', help='输出路径（.png 或 .html）')
    ap.add_argument('--lang', default='zh', choices=['zh', 'en'], help='输出语言 / output language')
    ap.add_argument('--market', default=None, choices=['cn', 'us'],
                    help='市场 / market（缺省按 JSON「市场」字段自动识别，默认 cn）')
    args = ap.parse_args()

    try:
        with open(args.data, encoding='utf-8') as f:
            d = json.load(f)
        html_text = build_html(d, lang=args.lang, market=args.market)
        out = os.path.abspath(args.out)
        html_path = os.path.splitext(out)[0] + '.html'
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_text)
        print(f'HTML 已生成 / HTML written: {html_path}')

        if out.lower().endswith('.png'):
            try:
                from playwright.sync_api import sync_playwright
            except ImportError:
                print('未安装 playwright，PNG 未生成。请用浏览器打开 HTML 后另存为图片。'
                      ' / playwright not installed; PNG not generated. '
                      'Open the HTML in a browser and save it as an image.')
                return
            with sync_playwright() as p:
                try:
                    browser = p.chromium.launch(channel='msedge', headless=True)
                except Exception:
                    try:
                        browser = p.chromium.launch(headless=True)
                    except Exception:
                        print('未找到可用浏览器，PNG 未生成。请用浏览器打开 HTML 后另存为图片。'
                              ' / No usable browser found; PNG not generated. '
                              'Open the HTML in a browser and save it as an image.')
                        return
                page = browser.new_page(viewport={'width': 1260, 'height': 900}, device_scale_factor=2)
                page.goto('file:///' + html_path.replace('\\', '/'), wait_until='load')
                page.locator('#board').screenshot(path=out)
                browser.close()
            print(f'PNG 已生成 / PNG written: {out}')
    except Exception as e:
        print(f'渲染失败 / render failed: {e}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
