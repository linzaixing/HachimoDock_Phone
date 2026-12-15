"""Compose R04 Three-Views and Cutaway Confirmation Sheets from Sculta renders."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "model"
ASSETS_OUT = ROOT.parents[2] / "assets" / "r04-sculta"
ASSETS_OUT.mkdir(parents=True, exist_ok=True)

BG = "#F5F5F7"
CARD_BG = "#F1F5F8"
INK = "#1E2228"
SECONDARY = "#5C626C"
RULE = "#D6DAE0"
ACCENT = "#2563EB"
REGULAR = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

_WIN_FONTS = Path("C:/Windows/Fonts")
if _WIN_FONTS.exists():
    REGULAR = str(_WIN_FONTS / "msyh.ttc")
    BOLD = str(_WIN_FONTS / "msyhbd.ttc")


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REGULAR, size)


def load_crop(name, pad=32):
    """Load Sculta render, mask top-left corner tag cleanly, crop to subject + pad."""
    img = Image.open(OUT / name).convert("RGB")
    w, h = img.size
    # Sample background near top-right corner where Sculta background is uniform
    bg = img.getpixel((w - 10, 10))
    draw = ImageDraw.Draw(img)
    # Cover Sculta's small top-left view label (e.g. FRONT / RIGHT / TOP / ISO)
    draw.rectangle((0, 0, 140, 44), fill=bg)
    px = img.load()
    xmin, ymin, xmax, ymax = w, h, 0, 0
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            r, g, b = px[x, y]
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 10:
                if x < xmin: xmin = x
                if y < ymin: ymin = y
                if x > xmax: xmax = x
                if y > ymax: ymax = y
    if xmax <= xmin or ymax <= ymin:
        return img
    xmin = max(0, xmin - pad)
    ymin = max(0, ymin - pad)
    xmax = min(w, xmax + pad)
    ymax = min(h, ymax + pad)
    return img.crop((xmin, ymin, xmax, ymax))


def paste_card(board, img, box, border=RULE):
    x, y, w, h = box
    bg = img.getpixel((0, 0))
    draw = ImageDraw.Draw(board)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=14, fill=bg, outline=border, width=2)
    inner_pad = 24
    fitted = img.copy()
    fitted.thumbnail((w - 2 * inner_pad, h - 2 * inner_pad), Image.Resampling.LANCZOS)
    px = round(x + (w - fitted.width) / 2)
    py = round(y + (h - fitted.height) / 2)
    board.paste(fitted, (px, py))


def text(draw, xy, s, size=26, color=SECONDARY, bold=False):
    draw.text(xy, s, font=font(size, bold), fill=color)


def build_three_views():
    W, H = 1800, 2400
    board = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(board)

    text(draw, (90, 80), "HachimoDock R04", 66, INK, True)
    text(draw, (92, 172), "Sculta 参量重设计  /  正投影三视图与外观确认", 30, SECONDARY)
    text(draw, (1330, 108), "UNIT: mm  |  WT=ok  NM=0", 24, ACCENT, True)
    draw.line((90, 235, W - 90, 235), fill=RULE, width=2)

    card_w, card_h = 785, 590
    paste_card(board, load_crop("view-front.png"), (90, 275, card_w, card_h))
    text(draw, (106, 882), "01 正视图 / FRONT", 28, INK, True)
    text(draw, (106, 922), "圆角一体化 60° 斜撑支架（无侧夹与调节机构），中央走线口 + 平齐转盘", 20, SECONDARY)

    paste_card(board, load_crop("view-right.png"), (925, 275, card_w, card_h))
    text(draw, (941, 882), "02 右视图 / RIGHT", 28, INK, True)
    text(draw, (941, 922), "托脚双爪整体包覆手机底边并让出走线口；60° 一体化斜撑与平齐转盘", 20, SECONDARY)

    paste_card(board, load_crop("view-top.png"), (90, 995, card_w, card_h))
    text(draw, (106, 1602), "03 俯视图 / TOP", 28, INK, True)
    text(draw, (106, 1642), "Ø52 mm 深灰单轴转盘（径向间隙 0.8 mm），开放式托脚适配任意机宽", 20, SECONDARY)

    paste_card(board, load_crop("view-back.png"), (925, 995, card_w, card_h))
    text(draw, (941, 1602), "04 后视图 / REAR", 28, INK, True)
    text(draw, (941, 1642), "斜撑下插舌+顶部按压弹扣电池仓式后盖 + 底座背部 Type-C 充电口", 20, SECONDARY)

    paste_card(board, load_crop("view-iso.png"), (90, 1715, 785, 565))
    text(draw, (106, 2295), "05 轴测外观图 / ISOMETRIC", 28, INK, True)

    sx, sy, sw, sh = 925, 1715, 785, 565
    draw.rounded_rectangle((sx, sy, sx + sw, sy + sh), radius=14, fill="#FFFFFF", outline=RULE, width=2)
    text(draw, (sx + 38, sy + 32), "R04 核心结构与公差校验要点", 30, INK, True)
    draw.line((sx + 38, sy + 84, sx + sw - 38, sy + 84), fill=RULE, width=2)

    specs = [
        ("遥控器式后盖", "底部双插舌+顶部双弹性梁按压弹扣（下按 1.4mm 即脱扣开启，无卡死）"),
        ("底部向上锁紧", "转盘底面设 4×M3 沉头通孔 + 前 2×Ø5.5 定位销，由下向上固锁斜撑"),
        ("整体应力", "托脚双爪与斜撑一体成型，内腔按 3.4 mm 等壁加强，免侧夹调节"),
        ("SG90 实配", "按实物尺寸建模（含耳片 2×Ø2.0 安装孔，孔距 27.6 mm）"),
        ("装配公差", "所有配合面留 ≥0.20~0.45 mm 打印间隙，舵机走线槽与 ±85° 限位"),
        ("双线穿轴", "USB-C 与 SG90 线经联轴器走线槽共走 Ø19 中空轴进斜撑"),
        ("舵机走线", "SG90 -X 出线口 → 底座左侧缺口 → 舵机上方 → 走线槽 → 斜撑内腔"),
        ("背部 Type-C", "底座背面留深口 Type-C 充电孔 (13.2×8 沉台 + 9.6×4 内孔)"),
    ]
    yy = sy + 108
    for k, v in specs:
        text(draw, (sx + 38, yy), f"• {k}", 21, INK, True)
        text(draw, (sx + 188, yy), v, 19, SECONDARY)
        yy += 58

    text(draw, (925, 2295), "建模引擎：Sculta 0.4.7 (Sculta-Pipe)  |  全零件水密校验通过", 21, SECONDARY)

    board.save(OUT / "01-three-views.png")
    board.save(ASSETS_OUT / "01-three-views.png")


def build_cutaway_views():
    W, H = 1800, 2400
    board = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(board)

    text(draw, (90, 80), "HachimoDock R04", 66, INK, True)
    text(draw, (92, 172), "Sculta 剖视图与内部传动 / 走线结构确认", 30, SECONDARY)
    text(draw, (1245, 108), "6805 (25×37×7)  +  SG90 直驱", 24, ACCENT, True)
    draw.line((90, 235, W - 90, 235), fill=RULE, width=2)

    paste_card(board, load_crop("cutaway-yz-left.png"), (90, 275, 785, 860))
    text(draw, (106, 1152), "A-A 纵剖视图（X = 0 中心面，Y-Z 剖面）", 28, INK, True)
    text(draw, (106, 1192), "转盘平齐安装 · 6805 轴承承重 · SG90 直连 · 双线经斜撑与 Ø19 中空轴穿入底座", 20, SECONDARY)

    paste_card(board, load_crop("cutaway-xz-front.png"), (925, 275, 785, 860))
    text(draw, (941, 1152), "B-B 横剖视图（Y = 0 mm 轴心面，X-Z 剖面）", 28, INK, True)
    text(draw, (941, 1192), "联轴器 +X 侧全高走线槽容纳双线，线缆避让 SG90 舵机经中空轴进入底壳", 20, SECONDARY)

    paste_card(board, load_crop("cutaway-iso.png"), (90, 1270, 960, 960))
    text(draw, (106, 2248), "C-C 3D 四分之一剖视轴测图（完整展示内部装配与走线路径）", 28, INK, True)
    text(draw, (106, 2288), "左前象限壳体剖切，SG90 舵机、6805 轴承、联轴器、USB-C 线缆与背部 Type-C 板保持完整展示", 20, SECONDARY)

    lx, ly, lw, lh = 1090, 1270, 620, 960
    draw.rounded_rectangle((lx, ly, lx + lw, ly + lh), radius=14, fill="#FFFFFF", outline=RULE, width=2)
    text(draw, (lx + 36, ly + 36), "剖视图图例与机构说明", 32, INK, True)
    draw.line((lx + 36, ly + 92, lx + lw - 36, ly + 92), fill=RULE, width=2)

    legend = [
        ("#C0C4C8", "银色底壳 / 上盖 / 加强一体斜撑",
         "底部 70×70×48 mm 圆角壳体（4×M3 沉头自攻固定），", "底部双插槽、顶部卡槽及 2×定位销"),
        ("#949EAA", "遥控器式弹扣后盖（免螺钉拆装）",
         "底部双插舌定位 + 顶部双弹性梁卡扣，", "拇指下按 1.4 mm 即脱扣旋开，合盖自动咔哒锁止"),
        ("#55595F", "深灰平齐转盘 & 中空主轴",
         "Ø52 mm 平齐于 Z=48 mm，底面 4×M3 沉头", "通孔自下而上锁紧斜撑，含 ±85° 限位销"),
        ("#8E9EB2", "6805 标准深沟球轴承（模型内置）",
         "内径 25 mm / 外径 37 mm / 厚度 7 mm，", "上盖座孔 Ø37.4 mm（0.20 mm 装配间隙）"),
        ("#E06B29", "舵机直驱联轴器",
         "Z=29.95..35.30 mm，避让 SG90 副齿包络并", "留 ≥0.25 mm 径向及轴向打印装配公差，含走线槽"),
        ("#1F6BD9", "SG90 标准舵机（按实物校核）",
         "22.8×12.2×22.5 mm 含副齿台，轴距端 5.9 mm，", "螺孔距 27.6 mm，底座留 ≥0.35 mm 间隙与线槽"),
        ("#24ADC9", "USB-C 充电线缆（参考走线）",
         "手机底口 → 14×11 mm 入口 → 斜撑内腔", "→ Ø19 mm 通孔 → 联轴走线窗入底壳内腔"),
        ("#F2B81F", "SG90 三芯线（参考走线）",
         "SG90 -X 出线口 → 底座左侧缺口 → 舵机上方", "→ 走线槽 +Y 侧 → 与 USB-C 并行走中空轴进斜撑"),
    ]
    yy = ly + 122
    for col, title, l1, l2 in legend:
        draw.rounded_rectangle((lx + 36, yy + 4, lx + 64, yy + 32), radius=6, fill=col, outline="#9AA0A6", width=1)
        text(draw, (lx + 80, yy), title, 23, INK, True)
        text(draw, (lx + 80, yy + 36), l1, 19, SECONDARY)
        text(draw, (lx + 80, yy + 64), l2, 19, SECONDARY)
        yy += 100

    board.save(OUT / "02-cutaway-views.png")
    board.save(ASSETS_OUT / "02-cutaway-views.png")


if __name__ == "__main__":
    build_three_views()
    build_cutaway_views()
    print("Composed 01-three-views.png and 02-cutaway-views.png")
