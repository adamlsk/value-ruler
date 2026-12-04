# -*- coding: utf-8 -*-
"""EPE 内生合理 PE 计算器（剩余收益模型）。

原理：股权价值 = 当期净资产 + 显性期超额收益现值 + 终值。
超额收益 = (ROE - r) × 期初净资产，随 ROE 向 ROE∞ 线性收敛。

主链：
  合理价值 = EPS₀ × EPE × 系数乘积
  EPE = V₀ / EPS₀

入参（全部为公司自身经营数据 + 外生参数，不含任何市场报价）：
  B0    最新一期归母每股净资产
  EPS0  TTM 扣非每股收益（须 > 0）
  ROE1  起始 ROE（近 3 年扣非加权均值）
  d     分红率（钳制 [0, 0.70]）
  r     股权成本（按行业波动档外生给定）
  N     显性增长期（≥3）
  kappa 超额收益保留率（按企业特质归组：甲 0.65 / 乙 0.55 / 丙 0.45）
  ginf  永续增长率（默认 0.03，强周期 0.025）

所有比率入参用小数（如 ROE1=0.175739 表示 17.5739%）。
"""
from decimal import Decimal, getcontext

getcontext().prec = 28


def _d(x):
    return Decimal(repr(float(x)))


def epe(B0, EPS0, ROE1, d, r, N, kappa, ginf=0.030, verbose=False):
    """返回 dict：EPE、V0、ROE 路径、终值、一致性校验。

    所有比率入参用小数（如 ROE1=0.175739 表示 17.5739%）。
    """
    B0, EPS0 = _d(B0), _d(EPS0)
    ROE1, d, r = _d(ROE1), _d(d), _d(r)
    kappa, ginf = _d(kappa), _d(ginf)
    N = int(N)
    assert N >= 3, "N 最小为 3 / N must be at least 3"
    assert EPS0 > 0, ("EPS₀ ≤ 0 时不得使用 EPE 主链，须走 PS / EV-EBITDA 但书 / "
                      "EPS0 must be > 0; the EPE main chain is not applicable — "
                      "use the PS or EV/EBITDA alternative path")

    d = max(Decimal('0'), min(Decimal('0.70'), d))

    # ROE 收敛路径：ROE∞ = r + (ROE1 - r) × kappa，分母 N-1
    if ROE1 < r:
        ROE_inf = ROE1
    else:
        ROE_inf = r + (ROE1 - r) * kappa
        if ROE_inf > ROE1:
            ROE_inf = ROE1

    # 终值一致性约束：g∞ ≤ ROE∞ × (1 - d)；且 g∞ ≤ r - 2pct
    g_cap = ROE_inf * (Decimal('1') - d)
    g_used = min(ginf, g_cap)
    g_clipped = g_used < ginf
    g_r_cap = r - Decimal('0.02')
    if g_used > g_r_cap:
        g_used = g_r_cap
        g_clipped = True
    assert g_used < r, "g∞ 必须小于 r，否则终值发散 / g_inf must be less than r, otherwise the terminal value diverges"

    roes = []
    for t in range(1, N + 1):
        roes.append(ROE1 - (ROE1 - ROE_inf) * Decimal(t - 1) / Decimal(N - 1))

    Bs = [B0]
    for rt in roes:
        Bs.append(Bs[-1] * (Decimal('1') + rt * (Decimal('1') - d)))

    PV = Decimal('0')
    for t in range(1, N + 1):
        PV += (roes[t - 1] - r) * Bs[t - 1] / (Decimal('1') + r) ** t

    TV = (ROE_inf - r) * Bs[N] / ((r - g_used) * (Decimal('1') + r) ** N)

    V0 = B0 + PV + TV
    EPE = V0 / EPS0

    out = dict(
        V0=V0, EPE=EPE, ROE_inf=ROE_inf, g_used=g_used, g_clipped=g_clipped,
        d_used=d, PV=PV, TV=TV, TV_share=TV / V0 if V0 != 0 else None,
        roes=roes, Bs=Bs,
    )
    if verbose:
        out['_path'] = [(t + 1, float(roes[t]), float(Bs[t])) for t in range(N)]
    return out


def band(mid, width=Decimal('0.15')):
    """价值情景三档：中值 ±15%。为价值区间，非买卖点位。"""
    mid = _d(mid)
    return dict(low=mid * (Decimal('1') - _d(width)),
                mid=mid,
                high=mid * (Decimal('1') + _d(width)))


def fair_value(B0, EPS0, ROE1, d, r, N, kappa, coeffs=1.0, ginf=0.030):
    """完整链：EPE × 系数乘积 → 中性合理价 → ±15% 价值区间。

    coeffs：系数乘积（各维度系数连乘结果），默认 1.0。
    """
    e = epe(B0, EPS0, ROE1, d, r, N, kappa, ginf)
    prod = _d(coeffs)
    adj_pe = e['EPE'] * prod
    mid = adj_pe * _d(EPS0)
    b = band(mid)
    return dict(EPE=e['EPE'], 系数乘积=prod, 调整后PE=adj_pe,
                中性合理价=mid,
                价值区间={k: v for k, v in b.items()},
                ROE_inf=e['ROE_inf'], g_used=e['g_used'],
                g_clipped=e['g_clipped'], TV占比=e['TV_share'],
                V0=e['V0'], PV=e['PV'], TV=e['TV'])


if __name__ == '__main__':
    # 通用自检：一组中性参数，验证引擎可运行且恒等式成立
    res = fair_value(B0=20.0, EPS0=2.0, ROE1=0.15, d=0.30,
                     r=0.08, N=5, kappa=0.55, coeffs=1.0)
    px = float(res['中性合理价'])
    print('EPE = %.4f' % float(res['EPE']))
    print('中性合理价 = %.4f' % px)
    print('价值区间 = %.4f / %.4f / %.4f' % (
        float(res['价值区间']['low']), float(res['价值区间']['mid']),
        float(res['价值区间']['high'])))
    print('ROE∞ = %.4f%%  g∞使用 = %.4f%%  TV占比 = %.2f%%' % (
        float(res['ROE_inf']) * 100, float(res['g_used']) * 100,
        float(res['TV占比']) * 100))
    assert abs(float(res['EPE']) * 2.0 * 1.0 - px) < 1e-9, '恒等式校验失败 / identity check failed'
    assert abs(float(res['价值区间']['mid']) - px) < 1e-9, '中位校验失败 / midpoint check failed'
    print('✓ 恒等式校验通过 / identity check passed')
