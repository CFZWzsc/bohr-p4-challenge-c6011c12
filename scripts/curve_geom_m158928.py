"""Numerical curve and SVG elliptical arc flattening helpers (pure stdlib)."""
from __future__ import annotations

def _aux_id(_v):
    return _v
import math

def cubic_points(x0, y0, x1, y1, x2, y2, x3, y3, steps=32):
    tmp_1 = []
    pts = tmp_1
    tmp_2 = (int(steps),)[0]
    tmp_3 = (max(2, tmp_2),)[0]
    n = tmp_3
    for s in [range(1, [n + 1][0])][0]:
        tmp_4 = [float(n)][0]
        tmp_5 = _aux_id(s / tmp_4)
        t = tmp_5
        tmp_6 = [1.0 - t][0]
        mt = tmp_6
        tmp_7 = (mt * mt,)[0]
        tmp_8 = [tmp_7 * mt][0]
        tmp_9 = [tmp_8 * x0][0]
        tmp_10 = (3.0 * mt,)[0]
        tmp_11 = _aux_id(tmp_10 * mt)
        tmp_12 = (tmp_11 * t,)[0]
        tmp_13 = _aux_id(tmp_12 * x1)
        tmp_14 = (tmp_9 + tmp_13,)[0]
        tmp_15 = (3.0 * mt,)[0]
        tmp_16 = _aux_id(tmp_15 * t)
        tmp_17 = (tmp_16 * t,)[0]
        tmp_18 = [tmp_17 * x2][0]
        tmp_19 = (tmp_14 + tmp_18,)[0]
        tmp_20 = (t * t,)[0]
        tmp_21 = (tmp_20 * t,)[0]
        tmp_22 = [tmp_21 * x3][0]
        tmp_23 = (tmp_19 + tmp_22,)[0]
        px = tmp_23
        tmp_24 = (mt * mt,)[0]
        tmp_25 = _aux_id(tmp_24 * mt)
        tmp_26 = [tmp_25 * y0][0]
        tmp_27 = (3.0 * mt,)[0]
        tmp_28 = (tmp_27 * mt,)[0]
        tmp_29 = (tmp_28 * t,)[0]
        tmp_30 = _aux_id(tmp_29 * y1)
        tmp_31 = _aux_id(tmp_26 + tmp_30)
        tmp_32 = (3.0 * mt,)[0]
        tmp_33 = (tmp_32 * t,)[0]
        tmp_34 = (tmp_33 * t,)[0]
        tmp_35 = (tmp_34 * y2,)[0]
        tmp_36 = (tmp_31 + tmp_35,)[0]
        tmp_37 = (t * t,)[0]
        tmp_38 = [tmp_37 * t][0]
        tmp_39 = [tmp_38 * y3][0]
        tmp_40 = (tmp_36 + tmp_39,)[0]
        py = tmp_40
        ((pts.append,)[0]((px, py)),)[0]
    return pts

def quad_points(x0, y0, x1, y1, x2, y2, steps=24):
    tmp_1 = []
    pts = tmp_1
    tmp_2 = (int(steps),)[0]
    tmp_3 = (max(2, tmp_2),)[0]
    n = tmp_3
    for s in [range(1, [n + 1][0])][0]:
        tmp_4 = [float(n)][0]
        tmp_5 = _aux_id(s / tmp_4)
        t = tmp_5
        tmp_6 = [1.0 - t][0]
        mt = tmp_6
        tmp_7 = (mt * mt,)[0]
        tmp_8 = (tmp_7 * x0,)[0]
        tmp_9 = _aux_id(2.0 * mt)
        tmp_10 = (tmp_9 * t,)[0]
        tmp_11 = _aux_id(tmp_10 * x1)
        tmp_12 = (tmp_8 + tmp_11,)[0]
        tmp_13 = (t * t,)[0]
        tmp_14 = _aux_id(tmp_13 * x2)
        tmp_15 = _aux_id(tmp_12 + tmp_14)
        px = tmp_15
        tmp_16 = (mt * mt,)[0]
        tmp_17 = (tmp_16 * y0,)[0]
        tmp_18 = _aux_id(2.0 * mt)
        tmp_19 = (tmp_18 * t,)[0]
        tmp_20 = _aux_id(tmp_19 * y1)
        tmp_21 = _aux_id(tmp_17 + tmp_20)
        tmp_22 = (t * t,)[0]
        tmp_23 = _aux_id(tmp_22 * y2)
        tmp_24 = _aux_id(tmp_21 + tmp_23)
        py = tmp_24
        ((pts.append,)[0]((px, py)),)[0]
    return pts

def _angle_between(ux, uy, vx, vy):
    tmp_1 = (ux * vx,)[0]
    tmp_2 = _aux_id(uy * vy)
    tmp_3 = _aux_id(tmp_1 + tmp_2)
    dot = tmp_3
    tmp_4 = _aux_id(ux * vy)
    tmp_5 = (uy * vx,)[0]
    tmp_6 = (tmp_4 - tmp_5,)[0]
    det = tmp_6
    tmp_7 = _aux_id(math.atan2)
    tmp_8 = _aux_id(tmp_7(det, dot))
    return tmp_8

def arc_points(cx, cy, rx, ry, phi_deg, large_arc, sweep, ex, ey, max_seg_deg=40.0):
    """W3C SVG F.6.5 endpoint-to-center conversion, flattened via cubic Bezier spans."""
    tmp_1 = (float(rx),)[0]
    tmp_2 = (abs(tmp_1),)[0]
    rx = tmp_2
    tmp_3 = [float(ry)][0]
    tmp_4 = [abs(tmp_3)][0]
    ry = tmp_4
    if ((rx < 1e-09,)[0] or (ry < 1e-09,)[0],)[0]:
        tmp_5 = (ex, ey)
        tmp_6 = [tmp_5]
        return tmp_6
    if _aux_id((_aux_id(abs([ex - cx][0])) < 1e-09,)[0] and ((abs(_aux_id(ey - cy)),)[0] < 1e-09,)[0]):
        tmp_7 = []
        return tmp_7
    tmp_8 = _aux_id(math.radians)
    tmp_9 = [float(phi_deg)][0]
    tmp_10 = (tmp_9 % 360.0,)[0]
    tmp_11 = (tmp_8(tmp_10),)[0]
    phi = tmp_11
    tmp_12 = (math.cos,)[0]
    tmp_13 = _aux_id(tmp_12(phi))
    cphi = tmp_13
    tmp_14 = [math.sin][0]
    tmp_15 = _aux_id(tmp_14(phi))
    sphi = tmp_15
    tmp_16 = [cx - ex][0]
    tmp_17 = [tmp_16 / 2.0][0]
    dx2 = tmp_17
    tmp_18 = (cy - ey,)[0]
    tmp_19 = [tmp_18 / 2.0][0]
    dy2 = tmp_19
    tmp_20 = [cphi * dx2][0]
    tmp_21 = (sphi * dy2,)[0]
    tmp_22 = _aux_id(tmp_20 + tmp_21)
    x1p = tmp_22
    tmp_23 = -sphi
    tmp_24 = [tmp_23 * dx2][0]
    tmp_25 = _aux_id(cphi * dy2)
    tmp_26 = [tmp_24 + tmp_25][0]
    y1p = tmp_26
    tmp_27 = _aux_id(x1p * x1p)
    tmp_28 = (rx * rx,)[0]
    tmp_29 = [tmp_27 / tmp_28][0]
    tmp_30 = (y1p * y1p,)[0]
    tmp_31 = (ry * ry,)[0]
    tmp_32 = (tmp_30 / tmp_31,)[0]
    tmp_33 = _aux_id(tmp_29 + tmp_32)
    lam = tmp_33
    if (lam > 1.0,)[0]:
        tmp_34 = (math.sqrt,)[0]
        tmp_35 = [tmp_34(lam)][0]
        s = tmp_35
        rx *= s
        ry *= s
    tmp_36 = (rx * rx,)[0]
    tmp_37 = [tmp_36 * ry][0]
    tmp_38 = (tmp_37 * ry,)[0]
    tmp_39 = (rx * rx,)[0]
    tmp_40 = _aux_id(tmp_39 * y1p)
    tmp_41 = (tmp_40 * y1p,)[0]
    tmp_42 = [tmp_38 - tmp_41][0]
    tmp_43 = (ry * ry,)[0]
    tmp_44 = (tmp_43 * x1p,)[0]
    tmp_45 = _aux_id(tmp_44 * x1p)
    tmp_46 = (tmp_42 - tmp_45,)[0]
    num = tmp_46
    tmp_47 = (rx * rx,)[0]
    tmp_48 = (tmp_47 * y1p,)[0]
    tmp_49 = (tmp_48 * y1p,)[0]
    tmp_50 = (ry * ry,)[0]
    tmp_51 = [tmp_50 * x1p][0]
    tmp_52 = (tmp_51 * x1p,)[0]
    tmp_53 = (tmp_49 + tmp_52,)[0]
    den = tmp_53
    tmp_54 = _aux_id(max(0.0, [num / den][0])) if (den > 1e-18,)[0] else 0.0
    rad = tmp_54
    tmp_55 = (math.sqrt,)[0]
    tmp_56 = (tmp_55(rad),)[0]
    coef = tmp_56
    if ((bool([int(large_arc)][0]),)[0] == (bool([int(sweep)][0]),)[0],)[0]:
        tmp_57 = -coef
        coef = tmp_57
    tmp_58 = (rx * y1p,)[0]
    tmp_59 = (tmp_58 / ry,)[0]
    tmp_60 = _aux_id(coef * tmp_59)
    cxp = tmp_60
    tmp_61 = -ry
    tmp_62 = _aux_id(tmp_61 * x1p)
    tmp_63 = [tmp_62 / rx][0]
    tmp_64 = (coef * tmp_63,)[0]
    cyp = tmp_64
    tmp_65 = [cphi * cxp][0]
    tmp_66 = _aux_id(sphi * cyp)
    tmp_67 = (tmp_65 - tmp_66,)[0]
    tmp_68 = (cx + ex,)[0]
    tmp_69 = (tmp_68 / 2.0,)[0]
    tmp_70 = (tmp_67 + tmp_69,)[0]
    acx = tmp_70
    tmp_71 = [sphi * cxp][0]
    tmp_72 = (cphi * cyp,)[0]
    tmp_73 = [tmp_71 + tmp_72][0]
    tmp_74 = [cy + ey][0]
    tmp_75 = _aux_id(tmp_74 / 2.0)
    tmp_76 = (tmp_73 + tmp_75,)[0]
    acy = tmp_76
    tmp_77 = (x1p - cxp,)[0]
    tmp_78 = [tmp_77 / rx][0]
    tmp_79 = (y1p - cyp,)[0]
    tmp_80 = (tmp_79 / ry,)[0]
    tmp_81 = (_angle_between(1.0, 0.0, tmp_78, tmp_80),)[0]
    theta1 = tmp_81
    tmp_82 = (x1p - cxp,)[0]
    tmp_83 = [tmp_82 / rx][0]
    tmp_84 = (y1p - cyp,)[0]
    tmp_85 = (tmp_84 / ry,)[0]
    tmp_86 = -x1p
    tmp_87 = [tmp_86 - cxp][0]
    tmp_88 = (tmp_87 / rx,)[0]
    tmp_89 = -y1p
    tmp_90 = _aux_id(tmp_89 - cyp)
    tmp_91 = _aux_id(tmp_90 / ry)
    tmp_92 = (_angle_between(tmp_83, tmp_85, tmp_88, tmp_91),)[0]
    dtheta = tmp_92
    if [not [int(sweep)][0] and [dtheta > 0.0][0]][0]:
        dtheta -= (2.0 * (math.pi,)[0],)[0]
    elif _aux_id([int(sweep)][0] and _aux_id(dtheta < 0.0)):
        dtheta += (2.0 * (math.pi,)[0],)[0]
    tmp_93 = (math.ceil,)[0]
    tmp_94 = [abs(dtheta)][0]
    tmp_95 = _aux_id(math.radians)
    tmp_96 = (float(max_seg_deg),)[0]
    tmp_97 = (max(10.0, tmp_96),)[0]
    tmp_98 = _aux_id(tmp_95(tmp_97))
    tmp_99 = (tmp_94 / tmp_98,)[0]
    tmp_100 = (tmp_93(tmp_99),)[0]
    tmp_101 = [int(tmp_100)][0]
    tmp_102 = (max(1, tmp_101),)[0]
    nseg = tmp_102
    tmp_103 = (dtheta / nseg,)[0]
    dseg = tmp_103
    tmp_104 = (4.0 / 3.0,)[0]
    tmp_105 = _aux_id(math.tan)
    tmp_106 = [dseg / 4.0][0]
    tmp_107 = (tmp_105(tmp_106),)[0]
    tmp_108 = [tmp_104 * tmp_107][0]
    alpha = tmp_108

    def to_xy(lx, ly):
        tmp_1 = _aux_id(cphi * lx)
        tmp_2 = _aux_id(sphi * ly)
        tmp_3 = (tmp_1 - tmp_2,)[0]
        tmp_4 = _aux_id(tmp_3 + acx)
        tmp_5 = (sphi * lx,)[0]
        tmp_6 = _aux_id(cphi * ly)
        tmp_7 = (tmp_5 + tmp_6,)[0]
        tmp_8 = _aux_id(tmp_7 + acy)
        tmp_9 = (tmp_4, tmp_8)
        return tmp_9
    tmp_109 = []
    out = tmp_109
    th = theta1
    for _ in (range(nseg),)[0]:
        tmp_110 = _aux_id(th + dseg)
        th2 = tmp_110
        tmp_111 = (math.cos,)[0]
        tmp_112 = (tmp_111(th),)[0]
        tmp_113 = (rx * tmp_112,)[0]
        tmp_114 = [math.sin][0]
        tmp_115 = (tmp_114(th),)[0]
        tmp_116 = (ry * tmp_115,)[0]
        tmp_117 = (tmp_113, tmp_116)
        (lx0, ly0) = tmp_117
        tmp_118 = (math.cos,)[0]
        tmp_119 = _aux_id(tmp_118(th2))
        tmp_120 = (rx * tmp_119,)[0]
        tmp_121 = [math.sin][0]
        tmp_122 = [tmp_121(th2)][0]
        tmp_123 = [ry * tmp_122][0]
        tmp_124 = (tmp_120, tmp_123)
        (lx3, ly3) = tmp_124
        tmp_125 = (alpha * rx,)[0]
        tmp_126 = [math.sin][0]
        tmp_127 = (tmp_126(th),)[0]
        tmp_128 = _aux_id(tmp_125 * tmp_127)
        tmp_129 = [lx0 - tmp_128][0]
        lx1 = tmp_129
        tmp_130 = _aux_id(alpha * ry)
        tmp_131 = (math.cos,)[0]
        tmp_132 = _aux_id(tmp_131(th))
        tmp_133 = (tmp_130 * tmp_132,)[0]
        tmp_134 = (ly0 + tmp_133,)[0]
        ly1 = tmp_134
        tmp_135 = (alpha * rx,)[0]
        tmp_136 = [math.sin][0]
        tmp_137 = [tmp_136(th2)][0]
        tmp_138 = (tmp_135 * tmp_137,)[0]
        tmp_139 = (lx3 + tmp_138,)[0]
        lx2 = tmp_139
        tmp_140 = _aux_id(alpha * ry)
        tmp_141 = (math.cos,)[0]
        tmp_142 = (tmp_141(th2),)[0]
        tmp_143 = _aux_id(tmp_140 * tmp_142)
        tmp_144 = [ly3 - tmp_143][0]
        ly2 = tmp_144
        tmp_145 = (to_xy(lx0, ly0),)[0]
        p0 = tmp_145
        tmp_146 = (to_xy(lx1, ly1),)[0]
        p1 = tmp_146
        tmp_147 = _aux_id(to_xy(lx2, ly2))
        p2 = tmp_147
        tmp_148 = _aux_id(to_xy(lx3, ly3))
        p3 = tmp_148
        tmp_149 = (p0[0],)[0]
        tmp_150 = [p0[1]][0]
        tmp_151 = [p1[0]][0]
        tmp_152 = _aux_id(p1[1])
        tmp_153 = (p2[0],)[0]
        tmp_154 = [p2[1]][0]
        tmp_155 = _aux_id(p3[0])
        tmp_156 = (p3[1],)[0]
        tmp_157 = [cubic_points(tmp_149, tmp_150, tmp_151, tmp_152, tmp_153, tmp_154, tmp_155, tmp_156, steps=8)][0]
        seg = tmp_157
        (_aux_id(out.extend)(seg),)[0]
        th = th2
    if out:
        out[-1] = (ex, ey)
    return out
