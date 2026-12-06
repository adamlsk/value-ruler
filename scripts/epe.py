# -*- coding: utf-8 -*-
"""EPE 内生合理 PE 计算器（剩余收益模型）。

原理：股权价值 = 当期净资产 + 显性期超额收益现值 + 终值。
超额收益 = (ROE - r) × 期初净资产，随 ROE 向 ROE∞ 线性收敛。

主链：
  合理价值 = EPS₀ × EPE × 系数乘积
  EPE = V₀ / EPS₀

入参（全部为公司自身经营数据 + 外生参数，不含任何市场报价）：
  B0    最新一期归母每股净资产
  EPS0  TTM 每股收益（须 > 0；A 股取扣非，美股取 GAAP 摊薄）
  ROE1  起始 ROE（A 股由方法论 §4.5 三段式偏离处理唯一确定；
        美股取近 3 个完整财年 GAAP 摊薄加权 ROE 均值）
  d     分红率（钳制 [0, 0.70]）
  r     股权成本（按行业波动档外生给定）
  N     显性增长期（≥3）
  kappa 超额收益保留率（按企业特质归组：甲 0.65 / 乙 0.55 / 丙 0.45）
  ginf  永续增长率（默认 0.03，强周期 0.025）

所有比率入参用小数（如 ROE1=0.175739 表示 17.5739%）。

错误处理：入参不合法时抛 EPEInputError（带错误码与修正指引）。
⛔ 不用 assert 做入参校验——python -O 会把 assert 整条跳过，
   导致危险输入静默通过并算出错误价格。
"""
from decimal import Decimal, getcontext, InvalidOperation

getcontext().prec = 28


class EPEInputError(ValueError):
    """入参不合法。带错误码（code）与修正指引（hint），便于定位与修复。"""

    def __init__(self, code, message, hint):
        self.code = code
        self.hint = hint
        super().__init__('[EPE-%s] %s | 修正：%s' % (code, message, hint))


def _d(x, name='value'):
    """转 Decimal。显式拦截类型错误，避免晚期才暴露。"""
    if isinstance(x, bool):
        raise EPEInputError('E01', '参数 %s 收到布尔值 %r' % (name, x),
                            '请传数值（int / float / Decimal / 数字字符串）')
    if isinstance(x, str):
        s = x.strip().replace(',', '')
        if s.endswith('%'):
            raise EPEInputError('E02', '参数 %s 收到百分号字符串 %r' % (name, x),
                                '比率入参一律用小数：%s 应传 %s'
                                % (name, repr(float(s[:-1]) / 100)))
        try:
            return Decimal(s)
        except InvalidOperation:
            raise EPEInputError('E03', '参数 %s 无法解析为数字：%r' % (name, x),
                                '请传可解析的数字，去掉单位与千分位')
    try:
        return Decimal(repr(float(x)))
    except (TypeError, ValueError):
        raise EPEInputError('E01', '参数 %s 类型不合法：%r（%s）'
                            % (name, x, type(x).__name__),
                            '请传数值（int / float / Decimal / 数字字符串）')


def epe(B0, EPS0, ROE1, d, r, N, kappa, ginf=0.030, verbose=False):
    """返回 dict：EPE、V0、ROE 路径、终值、一致性校验。

    所有比率入参用小数（如 ROE1=0.175739 表示 17.5739%）。
    入参不合法时抛 EPEInputError（含错误码与修正指引）。
    """
    B0, EPS0 = _d(B0, 'B0'), _d(EPS0, 'EPS0')
    ROE1, d, r = _d(ROE1, 'ROE1'), _d(d, 'd'), _d(r, 'r')
    kappa, ginf = _d(kappa, 'kappa'), _d(ginf, 'ginf')
    if isinstance(N, bool) or not isinstance(N, (int, float, str, Decimal)):
        raise EPEInputError('E04', '参数 N 类型不合法：%r' % (N,),
                            'N 须为整数（显性增长期年数）')
    try:
        N = int(N)
    except (TypeError, ValueError):
        raise EPEInputError('E04', '参数 N 无法转为整数：%r' % (N,),
                            'N 须为整数（显性增长期年数）')
    if N < 3:
        raise EPEInputError('E05', 'N=%d 小于下限 3' % N,
                            'N 最小为 3；美股册统一取 5，A 股按册别与行业取档')
    if EPS0 <= 0:
        raise EPEInputError('E06', 'EPS₀=%.6g ≤ 0，EPE 主链不适用' % float(EPS0),
                            'EPS₀ ≤ 0 时不得使用 EPE 主链，须走 PS / EV-EBITDA 但书；'
                            '美股 U02-a 用 §5.5-a 正常化盈利，U02-b 判不可估值并列缺项清单')
    if B0 <= 0:
        raise EPEInputError('E07', 'B₀=%.6g ≤ 0，EPE 主链不适用' % float(B0),
                            'B₀ ≤ 0 时须触发配对还原（美股 §4.2）或转 PB-ROE；'
                            '不得直接代入 EPE')
    if r <= 0:
        raise EPEInputError('E08', 'r=%.6g ≤ 0，折现率不合法' % float(r),
                            'r 为股权成本，须 > 0；A 股按 β 分档，美股统一 8.00%')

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
    if g_used >= r:
        raise EPEInputError('E09', 'g∞=%.6g ≥ r=%.6g，终值发散'
                            % (float(g_used), float(r)),
                            'g∞ 必须小于 r；请检查 r 是否取档过低，或 ROE₁/κ 是否异常')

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
    # 自检段用 assert 属"开发期校验"，与入参防护不同：
    # 入参防护已全部改为 EPEInputError（python -O 下依然生效），
    # 自检段被 -O 跳过不影响线上安全，仅影响本自检的提示输出。
    assert abs(float(res['EPE']) * 2.0 * 1.0 - px) < 1e-9, '恒等式校验失败 / identity check failed'
    assert abs(float(res['价值区间']['mid']) - px) < 1e-9, '中位校验失败 / midpoint check failed'
    print('✓ 恒等式校验通过 / identity check passed')
    # 入参防护自检：确认危险输入确实被拦（不依赖 assert）
    for bad, kw in (
        ('EPS0<=0', dict(B0=20.0, EPS0=-1.0, ROE1=0.15, d=0.30, r=0.08, N=5, kappa=0.55)),
        ('B0<=0', dict(B0=-5.0, EPS0=2.0, ROE1=0.15, d=0.30, r=0.08, N=5, kappa=0.55)),
        ('N<3', dict(B0=20.0, EPS0=2.0, ROE1=0.15, d=0.30, r=0.08, N=2, kappa=0.55)),
        ('百分号字符串', dict(B0=20.0, EPS0=2.0, ROE1='15%', d=0.30, r=0.08, N=5, kappa=0.55)),
        ('非数字', dict(B0=20.0, EPS0='abc', ROE1=0.15, d=0.30, r=0.08, N=5, kappa=0.55)),
    ):
        try:
            epe(**kw)
            print('✗ 入参防护失效：%s 未被拦截' % bad)
        except EPEInputError as ex:
            print('✓ 入参防护生效：%s -> %s' % (bad, ex.code))
