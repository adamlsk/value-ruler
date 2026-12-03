#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
合理价值看板渲染器（零第三方依赖核心）。

用法：
    python render_board.py data.json --out 输出路径.png

data.json 字段（全部用通俗中文，不写内部符号）：
{
  "公司": "某公司",
  "代码": "000000",
  "报告期": "2025 年年报",
  "适用规则": "成熟行业",
  "每股合理价值": 73.13,
  "价值情景": {"偏低": 62.16, "合理": 73.13, "偏高": 84.10},
  "财报输入": {
      "营业收入（去年）": "1,680 亿",
      "净利润（去年）": "135 亿",
      "每股盈利（扣非）": "3.51 元",
      "每股净资产": "18.30 元",
      "净资产收益率": "19.2%",
      "分红比例": "30.0%",
      "毛利率": "23.8%",
      "研发费用率": "5.6%"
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


def bars_svg(years, rev, profit):
    """营收与净利润柱状图，数值直接内嵌标签。"""
    if not years or not rev:
        return '<div style="color:#8aa0bb;font-size:12px">无经营数据，图表略</div>'
    n = len(years)
    w, h = 500, 170
    left, right, top, bottom = 40, 10, 30, 30
    plot_h = h - top - bottom
    vmax = max(list(rev) + list(profit) + [1]) * 1.15
    slot = (w - left - right) / n
    p = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for gy in (top, top + plot_h / 2, top + plot_h):
        p.append(f'<line x1="{left}" y1="{gy:.0f}" x2="{w-right}" y2="{gy:.0f}" stroke="#e2eaf3"/>')
    p.append(f'<line x1="{left}" y1="{top+plot_h}" x2="{w-right}" y2="{top+plot_h}" stroke="#cbd7e5"/>')
    for i in range(n):
        cx = left + slot * i + slot / 2
        rh = float(rev[i]) / vmax * plot_h
        ph = float(profit[i]) / vmax * plot_h if i < len(profit) else 0
        p.append(f'<rect x="{cx-24:.1f}" y="{top+plot_h-rh:.1f}" width="22" height="{rh:.1f}" fill="#12365f"/>')
        p.append(f'<rect x="{cx+2:.1f}" y="{top+plot_h-ph:.1f}" width="22" height="{ph:.1f}" fill="#7fb0e4"/>')
        p.append(f'<text x="{cx-13:.1f}" y="{top+plot_h-rh-4:.1f}" font-size="11" fill="#12365f" text-anchor="middle">{esc(num(rev[i],0))}</text>')
        if ph > 0:
            p.append(f'<text x="{cx+13:.1f}" y="{top+plot_h-ph-4:.1f}" font-size="10" fill="#5d8cc0" text-anchor="middle">{esc(num(profit[i],0))}</text>')
        p.append(f'<text x="{cx:.1f}" y="{h-8}" font-size="11" fill="#5d7292" text-anchor="middle">{esc(years[i])}</text>')
    p.append(f'<rect x="{left}" y="8" width="11" height="11" fill="#12365f"/><text x="{left+16}" y="18" font-size="11" fill="#5d7292">营业收入</text>')
    p.append(f'<rect x="{left+90}" y="8" width="11" height="11" fill="#7fb0e4"/><text x="{left+106}" y="18" font-size="11" fill="#5d7292">净利润</text>')
    p.append('</svg>')
    return ''.join(p)


def lines_svg(years, roe, gross):
    """净资产收益率与毛利率折线图，数值直接内嵌标签。"""
    if not years or not roe:
        return '<div style="color:#8aa0bb;font-size:12px">无盈利能力数据，图表略</div>'
    n = len(years)
    w, h = 500, 170
    left, right, top, bottom = 40, 10, 30, 30
    plot_h = h - top - bottom
    vals = [float(x) for x in roe] + [float(x) for x in gross]
    vmin, vmax = max(0, min(vals) - 5), max(vals) + 5
    span = max(vmax - vmin, 1)
    slot = (w - left - right) / n
    def y(v):
        return top + plot_h - (float(v) - vmin) / span * plot_h
    p = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for gy in (top, top + plot_h / 2, top + plot_h):
        p.append(f'<line x1="{left}" y1="{gy:.0f}" x2="{w-right}" y2="{gy:.0f}" stroke="#e2eaf3"/>')
    def poly(data, color):
        pts = ' '.join(f'{left+slot*i+slot/2:.1f},{y(v):.1f}' for i, v in enumerate(data))
        p.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3"/>')
        for i, v in enumerate(data):
            cx = left + slot * i + slot / 2
            p.append(f'<circle cx="{cx:.1f}" cy="{y(v):.1f}" r="4" fill="{color}"/>')
    poly(roe, '#12365f')
    poly(gross, '#c99a35')
    for i, v in enumerate(roe):
        cx = left + slot * i + slot / 2
        p.append(f'<text x="{cx:.1f}" y="{y(v)-10:.1f}" font-size="11" fill="#12365f" text-anchor="middle">{esc(num(v,1))}</text>')
        p.append(f'<text x="{cx:.1f}" y="{h-8}" font-size="11" fill="#5d7292" text-anchor="middle">{esc(years[i])}</text>')
    for i, v in enumerate(gross):
        cx = left + slot * i + slot / 2
        p.append(f'<text x="{cx:.1f}" y="{y(v)-10:.1f}" font-size="11" fill="#a3761b" text-anchor="middle">{esc(num(v,1))}</text>')
    p.append(f'<rect x="{left}" y="8" width="11" height="11" fill="#12365f"/><text x="{left+16}" y="18" font-size="11" fill="#5d7292">净资产收益率</text>')
    p.append(f'<rect x="{left+120}" y="8" width="11" height="11" fill="#c99a35"/><text x="{left+136}" y="18" font-size="11" fill="#5d7292">毛利率</text>')
    p.append('</svg>')
    return ''.join(p)


def build_html(d):
    company = d.get('公司', '某公司')
    code = d.get('代码', '')
    period = d.get('报告期', '最新已披露财报')
    rule = d.get('适用规则', '成熟行业')
    price = d.get('每股合理价值', d.get('合理价格', 0))
    scenes = d.get('价值情景', {})
    low = scenes.get('偏低', float(price) * 0.85 if price else 0)
    mid = scenes.get('合理', price)
    high = scenes.get('偏高', float(price) * 1.15 if price else 0)
    inputs = d.get('财报输入', {})
    op = d.get('经营数据', {})
    basis = d.get('依据说明', [])
    series = uuid.uuid4().hex[:8].upper()
    stamp = datetime.now().strftime('%Y-%m-%d %H:%M')

    chips = ''.join(
        f'<div class="ic"><div class="t">{esc(k)}</div><div class="v">{esc(v)}</div></div>'
        for k, v in inputs.items()
    ) or '<div class="ic"><div class="t">财报输入</div><div class="v">见依据说明</div></div>'

    bl = ''.join(f'<li>{esc(x)}</li>' for x in basis) or '<li>详见依据说明</li>'

    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>合理价值看板</title>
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
<div class="hd"><div><h1>A 股合理价值测算 · 结果看板</h1>
<div class="sub">{esc(company)}（{esc(code)}）｜{esc(period)}｜价值投资 · 同一把尺子不偏袒</div></div>
<div class="tags"><span class="tag">价值投资</span><span class="tag">仅 A 股</span><span class="tag">{esc(rule)}</span><span class="tag gold">一视同仁</span></div></div>

<div class="card"><h2>核心结论</h2><div class="pricewrap">
<div class="price"><div class="t">这家公司目前值多少钱（每股）</div><div class="v">{esc(price_num(price))} <span class="u">元</span></div>
<div class="u">按最新公开财报 · 用统一规则测算</div>
<div class="eq">每股盈利 × 合理市盈率 × 调整系数 = 每股合理价值<br>只看公司自身价值，不看现价、不看市值、不听市场预期</div></div>
<div class="scenes">
<div class="sc"><div class="t">偏低情景</div><div class="v">{esc(price_num(low))}</div><div class="t">合理价 −15%</div></div>
<div class="sc mid"><div class="t">目前值</div><div class="v">{esc(price_num(mid))}</div><div class="t">中性情形</div></div>
<div class="sc"><div class="t">偏高情景</div><div class="v">{esc(price_num(high))}</div><div class="t">合理价 +15%</div></div>
</div></div><div class="note">三个情景是合理价值的上下浮动区间，不是买卖点位。</div>
<div class="disclaimer"><div class="dh">重要提示</div><div class="db">本结果仅对公司进行合理价值评估，不构成任何投资决策依据或买卖交易建议。投资有风险，投资需谨慎；请独立判断并自行承担投资决策的全部后果。</div></div></div>

<div class="card"><h2>参与计算的财报数据</h2><div class="inputs">{chips}</div></div>

<div class="charts"><div class="card"><h2>经营走势</h2><div class="chartbox"><div class="ct">营业收入与净利润</div>
{bars_svg(op.get('年份',[]), op.get('营业收入',[]), op.get('净利润',[]))}</div></div>
<div class="card"><h2>盈利能力走势</h2><div class="chartbox"><div class="ct">净资产收益率与毛利率（%）</div>
{lines_svg(op.get('年份',[]), op.get('净资产收益率',[]), op.get('毛利率',[]))}</div></div></div>

<div class="card"><h2>依据说明</h2><ul class="basis">{bl}</ul>
<div class="note">财报数字不实、口径混用会让结果失真。本结果为规则化估算，不构成投资建议。</div></div>

<div class="sign"><span><b>© 2026 · 保留所有权利</b> · 未经授权不得转售或冒充原创</span>
<span>生成时间 {esc(stamp)} · 编号 {esc(series)}</span></div>
</div></body></html>'''


def main():
    ap = argparse.ArgumentParser(description='合理价值看板渲染器')
    ap.add_argument('data', help='数据 JSON 文件路径')
    ap.add_argument('--out', default='合理价值看板.png', help='输出路径（.png 或 .html）')
    args = ap.parse_args()

    try:
        with open(args.data, encoding='utf-8') as f:
            d = json.load(f)
        html_text = build_html(d)
        out = os.path.abspath(args.out)
        html_path = os.path.splitext(out)[0] + '.html'
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_text)
        print(f'HTML 已生成：{html_path}')

        if out.lower().endswith('.png'):
            try:
                from playwright.sync_api import sync_playwright
            except ImportError:
                print('未安装 playwright，PNG 未生成。请用浏览器打开 HTML 后另存为图片。')
                return
            with sync_playwright() as p:
                try:
                    browser = p.chromium.launch(channel='msedge', headless=True)
                except Exception:
                    try:
                        browser = p.chromium.launch(headless=True)
                    except Exception:
                        print('未找到可用浏览器，PNG 未生成。请用浏览器打开 HTML 后另存为图片。')
                        return
                page = browser.new_page(viewport={'width': 1260, 'height': 900}, device_scale_factor=2)
                page.goto('file:///' + html_path.replace('\\', '/'), wait_until='load')
                page.locator('#board').screenshot(path=out)
                browser.close()
            print(f'PNG 已生成：{out}')
    except Exception as e:
        print(f'渲染失败：{e}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
