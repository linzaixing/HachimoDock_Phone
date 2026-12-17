"""Strict Sculta export, print orientations and dimensioned part sheets."""
import argparse
import html
from pathlib import Path
import subprocess
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "hachimodock_r06.sculta"
PARTS = {
    "base": ("底壳", "", ["70 × 70 × 46；R18；底边倒角 2.40；壁厚 3.40；脚垫中心距 48 × 48",
                         "SG90 左侧拱口：宽 10.80；净高 5.60（Z3.80–9.40），再起坡至 Z13.20",
                         "舵机固定孔 Ø1.80，中心 X −8.30 / +19.30，Y 0，孔距 27.60",
                         "后板接口最大宽 20.70；底 Z7.15；顶 Z24.85；2×Ø1.80，孔距 25.00"]),
    "base_lid": ("底座上盖", " | move(0,0,-46)", ["70 × 70 × 10；四角顶面 Z56.00；Ø80.60 浅让位底 Z55.50",
                          "转盘槽 Ø53.60，槽底 Z50.90；轴承座 Ø37.44；承托肩孔 Ø33.30",
                          "压板 4×Ø1.70 底孔，位置 (±22.00,0)、(0,±22.00)",
                          "4×Ø3.40 通孔、孔距 48 × 48；Ø6.40 沉孔，座面 Z52.20"]),
    "rotor": ("转盘及中空轴", " | rot(180,0,0) | move(0,0,56)", ["转盘 Ø52 × 4.50；顶面 Z56.00；中心通孔 Ø19.00",
                         "轴承配合轴颈 Ø24.90（试配）；金属挡圈槽 Ø23.90 × 1.30",
                         "4×Ø3.40 M3 通孔，X ±15，Y −14 / +6；从底面沉头",
                         "2×Ø5.46 定位孔，X ±7、Y −18，深 2.60；Ø4 限位销，半径 22"]),
    "bearing_keeper": ("轴承下杯与外圈压板", " | move(0,0,-40.45)", ["外径 Ø51.20；总高 5.55；轴承座 Ø37.44；底肩 Ø33.60 × 2.25",
                          "4×Ø2.50 通孔，分布圆 Ø44.00；沉头开口至外缘约 1.45",
                         "螺钉由底面向上；螺钉头外缘须沉入压板且不进入内孔",
                         "压板接触轴承外圈；内圈及金属挡圈从中心开口穿过"]),
    "servo_coupler": ("SG90 联轴器", " | rot(180,0,0) | move(0,0,35.3)", ["毛坯 Ø27.60；高 5.35；装配高度 Z29.95–35.30",
                         "原装舵盘槽 5.40 × 20.60 × 2.60；中心固定孔 Ø2.60",
                         "双叉座径向 R9.20–R12.55；对称切去中间 17.40",
                         "+X 走线槽 10.80 × 11.00；转角 R0.80；仅充电线跨转动界面"]),
    "wedge_60deg": ("60° 支架与双托脚", " | move(0,0,-56)", ["托脚横向净宽 73.60（侧挡内面）；中央走线间隔 14.80",
                         "折叠机承托深 16.80；直板机浅槽底宽 9.40、深 1.00（未贴软垫）",
                         "4×Ø2.70 M3 底孔：X ±15，Y −14 / +6；2×Ø5.46 定位孔，深 3.20",
                          "后盖沉台 41 × 40 × 3.40；轴孔 Ø19；底面 Z56.00 全平落床"]),
    "wedge_rear_cover": ("后检修盖", " | rot(-90,0,0) | move(0,0,32)", ["盖板 40.60 × 39.60 × 3.20；周边名义单边 0.20",
                         "底部 2×10.00 宽锥形舌；舌中心距 24.00；槽口宽 11.10",
                         "顶部按键宽 12.00；弹梁各 10.40 × 2.00 × 0.80",
                         "按压后外翻再抬出；建议用 PETG 并先试印盖板与局部门框"]),
    "typec_adapter": ("可换 Type-C 卡扣板", " | rot(-90,0,0) | move(0,0,36.6)", ["外法兰 29.40 × 20.50；总深 4.75；止扣肩厚 1.60",
                         "首样卡孔 12.20 × 6.20；背面卡爪释放空间 16.80 × 10.00",
                         "固定孔 2×Ø2.44，孔距 25.00；接头中心装配 Z14.50",
                         "实物卡扣型号未定；选用试配片确认开口与肩厚后再打印此件"]),
}
SAMPLES = ("coupon_typec_small", "coupon_typec_nominal", "coupon_typec_large",
           "coupon_shaft_248", "coupon_shaft_249", "coupon_shaft_250", "coupon_wedge_foot")


def sculta(binary, args, source):
    run = subprocess.run([binary, *map(str, args), "-"], input=source, text=True, capture_output=True)
    if run.returncode:
        raise RuntimeError(run.stdout + run.stderr)
    return run.stdout


def sheet(name, title, notes, blueprint, path):
    root = ElementTree.fromstring(blueprint.read_bytes())
    ns = "{http://www.w3.org/2000/svg}"
    ElementTree.register_namespace("", ns[1:-1])
    root.attrib.update(x="40", y="106", width="1200", height="900")
    fields = ''.join(f'<text x="74" y="{1080+i*34}" font-size="21">{html.escape(note)}</text>'
                     for i,note in enumerate(notes))
    path.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 1260" width="1280" height="1260">
<rect width="1280" height="1260" fill="white"/>
<g font-family="Noto Sans CJK SC, sans-serif" fill="#122236">
 <text x="62" y="42" font-size="15" fill="#995532">HACHIMODOCK  /  R06  /  PROTOTYPE</text>
<text x="62" y="86" font-size="31" font-weight="700">{html.escape(title)}</text>
<text x="1216" y="80" text-anchor="end" font-size="15">{name}  ·  mm  ·  装配坐标</text>
</g>
{ElementTree.tostring(root, encoding="unicode")}
<g font-family="Noto Sans CJK SC, sans-serif" fill="#172b41">
<path d="M62 1016 H1217" stroke="#7693a9"/>
<text x="62" y="1048" font-size="17" font-weight="700">关键尺寸与配合（名义值；不按图缩放）</text>{fields}</g></svg>''', encoding="utf-8")


def build(binary, directory):
    source = SOURCE.read_text()
    for folder in ("", "parts-step", "print-stl", "fit-coupons", "drawings"):
        (directory / folder).mkdir(parents=True, exist_ok=True)
    summary = sculta(binary, ["eval", "--strict", "--critique", "--scene", "--profile", "mechanical",
                               "--out", directory / "HachimoDock-R06.step",
                               "--out", directory / "HachimoDock-R06.glb",
                              "--render", directory / "01-orthographic.png", "--size", 1400], source)
    (directory / "sculta-check.txt").write_text(summary)
    section = source + (HERE / "cutaway.sculta").read_text()
    sculta(binary, ["render", "--strict", "--scene", "--view", "left", "--size", 1200,
                    "--out", directory / "02-cutaway.png"], section)
    for name, (title, pose, notes) in PARTS.items():
        blueprint = directory / "drawings" / f"{name}.raw.svg"
        sculta(binary, ["eval", "--strict", "--out", directory / "parts-step" / f"{name}.step",
                        "--draw", blueprint], source + f"\nexport_part = {name}\n")
        sheet(name, title, notes, blueprint, blueprint.with_name(f"{name}.svg"))
        blueprint.unlink()
        sculta(binary, ["eval", "--strict", "--out", directory / "print-stl" / f"{name}.stl"],
               source + f"\nexport_part = {name}{pose}\n")
    source += (HERE / "variants.sculta").read_text()
    for name in SAMPLES:
        sculta(binary, ["eval", "--strict", "--out", directory / "fit-coupons" / f"{name}.stl"],
               source + f"\nexport_part = {name}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sculta", default=str(Path.home() / ".local/bin/sculta"))
    parser.add_argument("--output", type=Path, default=HERE / "model")
    args = parser.parse_args()
    build(args.sculta, args.output.resolve())
