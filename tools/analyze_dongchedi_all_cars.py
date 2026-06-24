from __future__ import annotations

import csv
import html
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from textwrap import dedent


ROOT = Path(__file__).resolve().parents[1]
INPUT_ROOT = ROOT / "懂车帝车辆评价"
OUTPUT_DIR = INPUT_ROOT / "analysis_outputs"

MODEL_NAMES = {
    "小米su7": "小米SU7",
    "小鹏g7": "小鹏G7",
    "比亚迪秦plus": "比亚迪秦PLUS",
    "特斯拉modely": "特斯拉Model Y",
    "问界m5": "问界M5",
}

MODEL_SYSTEMS = {
    "小米SU7": "小米Pilot/智能辅助驾驶",
    "小鹏G7": "小鹏XNGP",
    "比亚迪秦PLUS": "比亚迪DiPilot/天神之眼相关讨论",
    "特斯拉Model Y": "Autopilot/FSD相关讨论",
    "问界M5": "华为ADS相关讨论",
}

THEMES = {
    "智能驾驶/辅助驾驶": [
        "智能驾驶",
        "智驾",
        "辅助驾驶",
        "自动驾驶",
        "领航辅助",
        "高速领航",
        "城市领航",
        "城市NOA",
        "高速NOA",
        "NOA",
        "NGP",
        "XNGP",
        "FSD",
        "EAP",
        "Autopilot",
        "ADS",
        "天神之眼",
        "Pilot",
        "自动泊车",
        "记忆泊车",
        "遥控泊车",
        "泊车",
        "AEB",
        "ACC",
        "LCC",
        "车道保持",
        "车道居中",
        "接管",
        "激光雷达",
        "毫米波雷达",
        "端到端",
        "避障",
        "自动变道",
    ],
    "智能座舱/车机互联": [
        "车机",
        "语音",
        "导航",
        "地图",
        "系统",
        "bug",
        "BUG",
        "卡顿",
        "重启",
        "OTA",
        "音响",
        "屏幕",
        "鸿蒙",
        "小爱",
        "CarPlay",
        "蓝牙",
        "APP",
        "App",
    ],
    "续航补能/能耗": [
        "续航",
        "充电",
        "能耗",
        "电耗",
        "家充",
        "快充",
        "充电桩",
        "长途",
        "电池",
        "掉电",
        "公里",
        "高速",
    ],
    "价格权益/购买交易": [
        "价格",
        "涨价",
        "降价",
        "优惠",
        "订金",
        "权益",
        "保险",
        "选装",
        "配置",
        "裸车",
        "落地",
        "贷款",
        "金融",
        "月供",
        "置换",
        "订车",
        "预算",
    ],
    "交付售后/销售服务": [
        "交付",
        "等车",
        "订单",
        "销售",
        "提车",
        "排队",
        "4S",
        "门店",
        "售前",
        "售后",
        "服务",
    ],
    "驾驶性能/操控": [
        "加速",
        "动力",
        "操控",
        "底盘",
        "悬架",
        "悬挂",
        "刹车",
        "转向",
        "驾驶",
        "好开",
        "运动",
        "四驱",
    ],
    "舒适空间/外观内饰": [
        "外观",
        "颜值",
        "内饰",
        "空间",
        "座椅",
        "后排",
        "舒适",
        "晒",
        "热",
        "玻璃",
        "风噪",
        "胎噪",
        "尺寸",
        "颜色",
        "造型",
    ],
    "安全故障/质量风险": [
        "安全",
        "故障",
        "事故",
        "失控",
        "碰撞",
        "异响",
        "维修",
        "质量",
        "召回",
        "风险",
        "投诉",
        "断电",
        "自燃",
        "刹停",
        "误刹",
    ],
    "品牌口碑/情绪认同": [
        "品牌",
        "口碑",
        "粉丝",
        "流量",
        "雷军",
        "马斯克",
        "喜欢",
        "满意",
        "后悔",
        "值得",
        "信仰",
        "吐槽",
        "推荐",
        "黑",
    ],
}

TERM_GROUPS = {
    "智驾功能": [
        "智驾",
        "智能驾驶",
        "辅助驾驶",
        "自动驾驶",
        "领航",
        "NOA",
        "NGP",
        "XNGP",
        "FSD",
        "ADS",
        "天神之眼",
        "Pilot",
        "ACC",
        "AEB",
        "LCC",
        "车道保持",
        "自动泊车",
        "泊车",
        "接管",
        "激光雷达",
        "端到端",
    ],
    "使用场景": [
        "城市",
        "高速",
        "通勤",
        "长途",
        "地库",
        "停车",
        "雨天",
        "夜间",
        "拥堵",
    ],
    "车机座舱": [
        "车机",
        "语音",
        "导航",
        "地图",
        "OTA",
        "屏幕",
        "小爱",
        "鸿蒙",
        "卡顿",
        "bug",
        "重启",
        "CarPlay",
    ],
    "购买交易": [
        "价格",
        "优惠",
        "降价",
        "涨价",
        "权益",
        "订金",
        "保险",
        "选装",
        "配置",
        "订单",
        "提车",
        "交付",
        "排队",
    ],
    "质量风险": [
        "安全",
        "故障",
        "事故",
        "误刹",
        "失控",
        "异响",
        "维修",
        "售后",
        "投诉",
        "风险",
    ],
    "续航补能": [
        "续航",
        "充电",
        "能耗",
        "电耗",
        "家充",
        "快充",
        "充电桩",
        "电池",
        "掉电",
    ],
}

WORD_CLOUD_TERMS = sorted(
    {
        term
        for terms in list(THEMES.values()) + list(TERM_GROUPS.values())
        for term in terms
        if len(term) >= 2
    }
)

POSITIVE_WORDS = [
    "满意",
    "喜欢",
    "不错",
    "好开",
    "舒服",
    "舒适",
    "流畅",
    "值得",
    "优秀",
    "省心",
    "惊喜",
    "推荐",
    "安全",
    "方便",
    "稳定",
    "香",
]

NEGATIVE_WORDS = [
    "不满意",
    "后悔",
    "失望",
    "难受",
    "卡顿",
    "故障",
    "异响",
    "差",
    "问题",
    "投诉",
    "贵",
    "降价",
    "排队",
    "接管",
    "误判",
    "误刹",
    "失灵",
    "失败",
    "风险",
    "烦",
    "不行",
]

STOP_WORDS = {
    "一个",
    "这个",
    "那个",
    "就是",
    "不是",
    "没有",
    "还是",
    "感觉",
    "比较",
    "真的",
    "现在",
    "因为",
    "所以",
    "但是",
    "如果",
    "已经",
    "可以",
    "自己",
    "车主",
    "懂车帝",
    "大家",
    "时候",
    "目前",
    "一下",
}

MOJIBAKE_MARKERS = "涓杞鎳灏忛箯鐗姣鍏傛€鏄"


def repair_mojibake(text: str) -> str:
    """Repair common UTF-8-as-GBK mojibake if the saved HTML has been recoded."""
    if not text:
        return text
    bad_score = sum(text.count(ch) for ch in MOJIBAKE_MARKERS)
    if bad_score < 3:
        return text
    try:
        repaired = text.encode("gbk", errors="ignore").decode("utf-8", errors="ignore")
    except Exception:
        return text
    repaired_bad_score = sum(repaired.count(ch) for ch in MOJIBAKE_MARKERS)
    if repaired and repaired_bad_score < bad_score:
        return repaired
    return text


def strip_tags(value: str) -> str:
    value = re.sub(r"<script[\s\S]*?</script>", "", value, flags=re.I)
    value = re.sub(r"<style[\s\S]*?</style>", "", value, flags=re.I)
    value = re.sub(r"<[^>]+>", "", value)
    value = html.unescape(value)
    value = value.replace("\u200b", "")
    value = re.sub(r"\s+", " ", value).strip()
    return repair_mojibake(value)


def read_html(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8", "gb18030"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def extract_cards(raw: str) -> list[dict[str, str]]:
    raw = repair_mojibake(raw)
    blocks = re.findall(r'<section[^>]*community-card[\s\S]*?</section>', raw, flags=re.I)
    if not blocks:
        blocks = [raw]

    cards: list[dict[str, str]] = []
    for block in blocks:
        links = list(
            re.finditer(
                r'<a\s+target="_blank"\s+title="(?P<title>[^"]*)"\s+href="(?P<href>/ugc/article/[^"]+)"',
                block,
                flags=re.I,
            )
        )
        if not links:
            continue
        link = links[0]
        title = strip_tags(link.group("title"))
        href = "https://www.dongchedi.com" + html.unescape(link.group("href"))

        body_candidates = [
            strip_tags(m.group(1))
            for m in re.finditer(
                r'<span[^>]*tw-text-common-black[^>]*>([\s\S]*?)</span>',
                block,
                flags=re.I,
            )
        ]
        body_candidates = [b for b in body_candidates if b and len(b) >= 4]
        body = max(body_candidates, key=len) if body_candidates else ""
        if title or body:
            cards.append({"title": title, "body": body, "href": href})

    seen = set()
    unique: list[dict[str, str]] = []
    for card in cards:
        key = (card["href"], card["title"], card["body"][:120])
        if key not in seen:
            seen.add(key)
            unique.append(card)
    return unique


def normalize_text(record: dict[str, str]) -> str:
    return f"{record.get('title', '')}\n{record.get('body', '')}"


def count_terms(text: str, terms: list[str]) -> Counter:
    lower = text.lower()
    counts = Counter()
    for term in terms:
        n = lower.count(term.lower())
        if n:
            counts[term] += n
    return counts


def classify_themes(records: list[dict[str, str]]) -> tuple[dict[str, int], dict[str, list[dict[str, str]]]]:
    counts: dict[str, int] = {}
    examples: dict[str, list[dict[str, str]]] = {}
    for theme, terms in THEMES.items():
        hit_records = []
        for record in records:
            text = normalize_text(record)
            if count_terms(text, terms):
                hit_records.append(record)
        counts[theme] = len(hit_records)
        examples[theme] = hit_records[:3]
    return dict(sorted(counts.items(), key=lambda kv: kv[1], reverse=True)), examples


def sentiment_of(text: str) -> str:
    pos = sum(text.count(word) for word in POSITIVE_WORDS)
    neg = sum(text.count(word) for word in NEGATIVE_WORDS)
    if pos > neg:
        return "正向"
    if neg > pos:
        return "负向"
    return "中性"


def keyword_counter(records: list[dict[str, str]]) -> Counter:
    text = "\n".join(normalize_text(r) for r in records)
    counter = count_terms(text, WORD_CLOUD_TERMS)
    for bad in STOP_WORDS:
        counter.pop(bad, None)
    return counter


def group_term_counts(records: list[dict[str, str]]) -> dict[str, dict[str, int]]:
    text = "\n".join(normalize_text(r) for r in records)
    result: dict[str, dict[str, int]] = {}
    for group, terms in TERM_GROUPS.items():
        result[group] = dict(count_terms(text, terms).most_common())
    return result


def pct(value: int, total: int) -> float:
    if not total:
        return 0.0
    return round(value * 100 / total, 1)


def short_text(value: str, max_len: int = 160) -> str:
    value = re.sub(r"\s+", " ", value).strip()
    if len(value) <= max_len:
        return value
    return value[:max_len] + "..."


def csv_write(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def svg_escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def color_scale(value: float, max_value: float) -> str:
    if max_value <= 0:
        return "#f5f7fb"
    t = max(0.0, min(1.0, value / max_value))
    r0, g0, b0 = (246, 248, 252)
    r1, g1, b1 = (45, 94, 143)
    r = int(r0 + (r1 - r0) * t)
    g = int(g0 + (g1 - g0) * t)
    b = int(b0 + (b1 - b0) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def write_theme_heatmap_svg(summary: dict[str, dict[str, object]], path: Path) -> None:
    models = list(summary)
    themes = list(THEMES)
    cell_w = 126
    cell_h = 40
    left = 155
    top = 105
    width = left + cell_w * len(themes) + 30
    height = top + cell_h * len(models) + 70
    max_rate = max(
        (
            summary[model]["theme_rates"].get(theme, 0)
            for model in models
            for theme in themes
        ),
        default=1,
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:"Microsoft YaHei","SimHei",Arial,sans-serif;} .small{font-size:13px;} .head{font-size:14px;font-weight:700;} .title{font-size:22px;font-weight:700;}</style>',
        '<text x="28" y="38" class="title" fill="#1f2937">懂车帝平台不同车型用户评价主题分布</text>',
        '<text x="28" y="64" class="small" fill="#64748b">单位：命中该主题的帖子占该车型去重帖子比例；同一帖子可命中多个主题。</text>',
    ]
    for j, theme in enumerate(themes):
        x = left + j * cell_w + cell_w / 2
        parts.append(
            f'<text transform="translate({x:.1f},{top - 12}) rotate(-35)" text-anchor="start" class="head" fill="#334155">{svg_escape(theme)}</text>'
        )
    for i, model in enumerate(models):
        y = top + i * cell_h
        parts.append(f'<text x="26" y="{y + 25}" class="head" fill="#334155">{svg_escape(model)}</text>')
        for j, theme in enumerate(themes):
            rate = summary[model]["theme_rates"].get(theme, 0)
            fill = color_scale(rate, max_rate)
            x = left + j * cell_w
            parts.append(f'<rect x="{x}" y="{y}" width="{cell_w - 3}" height="{cell_h - 3}" rx="4" fill="{fill}"/>')
            text_fill = "#ffffff" if rate > max_rate * 0.55 else "#1e293b"
            parts.append(
                f'<text x="{x + (cell_w - 3) / 2:.1f}" y="{y + 24}" text-anchor="middle" class="small" fill="{text_fill}">{rate:.1f}%</text>'
            )
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def write_smart_rate_svg(summary: dict[str, dict[str, object]], path: Path) -> None:
    rows = []
    for model, data in summary.items():
        total = int(data["unique_posts"])
        smart = int(data["theme_counts"].get("智能驾驶/辅助驾驶", 0))
        rows.append((model, smart, pct(smart, total)))
    rows.sort(key=lambda x: x[2], reverse=True)
    width, height = 920, 420
    left, top = 170, 72
    bar_h, gap = 34, 24
    max_rate = max((r[2] for r in rows), default=1)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:"Microsoft YaHei","SimHei",Arial,sans-serif;} .small{font-size:13px;} .label{font-size:15px;font-weight:700;} .title{font-size:22px;font-weight:700;}</style>',
        '<text x="28" y="38" class="title" fill="#1f2937">懂车帝平台智驾相关评价占比对比</text>',
        '<text x="28" y="61" class="small" fill="#64748b">统计口径：帖子标题或正文命中智驾、辅助驾驶、NOA、自动泊车、接管等关键词。</text>',
    ]
    for i, (model, count, rate) in enumerate(rows):
        y = top + i * (bar_h + gap)
        bar_w = 600 * rate / max_rate if max_rate else 0
        parts.append(f'<text x="28" y="{y + 23}" class="label" fill="#334155">{svg_escape(model)}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="600" height="{bar_h}" rx="5" fill="#eef2f7"/>')
        parts.append(f'<rect x="{left}" y="{y}" width="{bar_w:.1f}" height="{bar_h}" rx="5" fill="#2563a6"/>')
        parts.append(
            f'<text x="{left + bar_w + 12:.1f}" y="{y + 23}" class="label" fill="#1f2937">{rate:.1f}%（{count}条）</text>'
        )
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def write_sentiment_svg(summary: dict[str, dict[str, object]], path: Path) -> None:
    width, height = 930, 430
    left, top = 170, 82
    bar_h, gap = 34, 24
    colors = {"正向": "#2f7d59", "中性": "#aab3c2", "负向": "#b85c5c"}
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:"Microsoft YaHei","SimHei",Arial,sans-serif;} .small{font-size:13px;} .label{font-size:15px;font-weight:700;} .title{font-size:22px;font-weight:700;}</style>',
        '<text x="28" y="38" class="title" fill="#1f2937">懂车帝平台用户评价情绪倾向</text>',
        '<text x="28" y="62" class="small" fill="#64748b">基于正负向关键词的粗粒度文本识别，主要用于观察口碑方向，不替代人工语义判断。</text>',
    ]
    legend_x = 640
    for k, label in enumerate(["正向", "中性", "负向"]):
        parts.append(f'<rect x="{legend_x + k * 76}" y="28" width="14" height="14" fill="{colors[label]}"/>')
        parts.append(f'<text x="{legend_x + 20 + k * 76}" y="40" class="small" fill="#334155">{label}</text>')
    for i, (model, data) in enumerate(summary.items()):
        total = int(data["unique_posts"]) or 1
        y = top + i * (bar_h + gap)
        x = left
        parts.append(f'<text x="28" y="{y + 23}" class="label" fill="#334155">{svg_escape(model)}</text>')
        for label in ["正向", "中性", "负向"]:
            value = int(data["sentiment_counts"].get(label, 0))
            w = 600 * value / total
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{bar_h}" fill="{colors[label]}"/>')
            if w > 42:
                parts.append(
                    f'<text x="{x + w / 2:.1f}" y="{y + 22}" text-anchor="middle" class="small" fill="#ffffff">{pct(value, total):.1f}%</text>'
                )
            x += w
        parts.append(f'<rect x="{left}" y="{y}" width="600" height="{bar_h}" fill="none" stroke="#ffffff"/>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def write_word_cloud_svg(model: str, keywords: list[tuple[str, int]], path: Path) -> None:
    keywords = [(k, v) for k, v in keywords if v > 0][:55]
    width, height = 920, 560
    rng = random.Random(model)
    cx, cy = width / 2, height / 2 + 20
    max_count = max((v for _, v in keywords), default=1)
    min_count = min((v for _, v in keywords), default=1)
    palette = ["#1f4e79", "#2f7d59", "#8a5a2b", "#9a4f66", "#555f6f", "#b45f06"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:"Microsoft YaHei","SimHei",Arial,sans-serif;font-weight:700;}</style>',
        f'<text x="30" y="42" font-size="24" fill="#1f2937">{svg_escape(model)} 懂车帝评价关键词云</text>',
        '<text x="30" y="68" font-size="13" fill="#64748b" font-weight="400">根据帖子标题与正文中的高频主题词生成，字号代表出现次数。</text>',
    ]
    used: list[tuple[float, float, float, float]] = []
    for idx, (word, count) in enumerate(keywords):
        if max_count == min_count:
            size = 22
        else:
            size = 14 + 34 * (math.sqrt(count) - math.sqrt(min_count)) / (math.sqrt(max_count) - math.sqrt(min_count))
        angle = idx * 0.62
        radius = 12 + idx * 7.8
        placed = False
        for attempt in range(90):
            a = angle + attempt * 0.37
            r = radius + attempt * 2.5
            x = cx + math.cos(a) * r * 1.15 + rng.uniform(-10, 10)
            y = cy + math.sin(a) * r * 0.72 + rng.uniform(-8, 8)
            est_w = size * len(word) * 0.95
            est_h = size * 1.25
            x0, y0 = x - est_w / 2, y - est_h / 2
            x1, y1 = x + est_w / 2, y + est_h / 2
            if x0 < 20 or x1 > width - 20 or y0 < 88 or y1 > height - 20:
                continue
            if all(x1 < ux0 or x0 > ux1 or y1 < uy0 or y0 > uy1 for ux0, uy0, ux1, uy1 in used):
                used.append((x0, y0, x1, y1))
                color = palette[idx % len(palette)]
                rotate = -8 if idx % 7 == 0 else 0
                parts.append(
                    f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-size="{size:.1f}" fill="{color}" transform="rotate({rotate} {x:.1f} {y:.1f})">{svg_escape(word)}</text>'
                )
                placed = True
                break
        if not placed:
            continue
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def write_embedded_plotter(summary: dict[str, dict[str, object]], path: Path) -> None:
    embedded = json.dumps(summary, ensure_ascii=False, indent=2)
    source = f'''\
from __future__ import annotations

import html
import json
import math
import random
from pathlib import Path


# 本脚本不依赖原始 txt 文件。下方 EMBEDDED_DATA 已内嵌懂车帝各车型统计结果。
EMBEDDED_DATA = {embedded}

THEME_ORDER = {json.dumps(list(THEMES), ensure_ascii=False, indent=2)}


def pct(value, total):
    return 0.0 if not total else round(value * 100 / total, 1)


def svg_escape(value):
    return html.escape(str(value), quote=True)


def color_scale(value, max_value):
    if max_value <= 0:
        return "#f5f7fb"
    t = max(0.0, min(1.0, value / max_value))
    r0, g0, b0 = (246, 248, 252)
    r1, g1, b1 = (45, 94, 143)
    r = int(r0 + (r1 - r0) * t)
    g = int(g0 + (g1 - g0) * t)
    b = int(b0 + (b1 - b0) * t)
    return f"#{{r:02x}}{{g:02x}}{{b:02x}}"


def write_theme_heatmap_svg(summary, path):
    models = list(summary)
    themes = THEME_ORDER
    cell_w = 126
    cell_h = 40
    left = 155
    top = 105
    width = left + cell_w * len(themes) + 30
    height = top + cell_h * len(models) + 70
    max_rate = max((summary[m]["theme_rates"].get(t, 0) for m in models for t in themes), default=1)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{{width}}" height="{{height}}" viewBox="0 0 {{width}} {{height}}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{{font-family:"Microsoft YaHei","SimHei",Arial,sans-serif;}} .small{{font-size:13px;}} .head{{font-size:14px;font-weight:700;}} .title{{font-size:22px;font-weight:700;}}</style>',
        '<text x="28" y="38" class="title" fill="#1f2937">懂车帝平台不同车型用户评价主题分布</text>',
        '<text x="28" y="64" class="small" fill="#64748b">单位：命中该主题的帖子占该车型去重帖子比例；同一帖子可命中多个主题。</text>',
    ]
    for j, theme in enumerate(themes):
        x = left + j * cell_w + cell_w / 2
        parts.append(f'<text transform="translate({{x:.1f}},{{top - 12}}) rotate(-35)" text-anchor="start" class="head" fill="#334155">{{svg_escape(theme)}}</text>')
    for i, model in enumerate(models):
        y = top + i * cell_h
        parts.append(f'<text x="26" y="{{y + 25}}" class="head" fill="#334155">{{svg_escape(model)}}</text>')
        for j, theme in enumerate(themes):
            rate = summary[model]["theme_rates"].get(theme, 0)
            fill = color_scale(rate, max_rate)
            x = left + j * cell_w
            parts.append(f'<rect x="{{x}}" y="{{y}}" width="{{cell_w - 3}}" height="{{cell_h - 3}}" rx="4" fill="{{fill}}"/>')
            text_fill = "#ffffff" if rate > max_rate * 0.55 else "#1e293b"
            parts.append(f'<text x="{{x + (cell_w - 3) / 2:.1f}}" y="{{y + 24}}" text-anchor="middle" class="small" fill="{{text_fill}}">{{rate:.1f}}%</text>')
    parts.append("</svg>")
    Path(path).write_text("\\n".join(parts), encoding="utf-8")


def write_smart_rate_svg(summary, path):
    rows = []
    for model, data in summary.items():
        total = int(data["unique_posts"])
        smart = int(data["theme_counts"].get("智能驾驶/辅助驾驶", 0))
        rows.append((model, smart, pct(smart, total)))
    rows.sort(key=lambda x: x[2], reverse=True)
    width, height = 920, 420
    left, top = 170, 72
    bar_h, gap = 34, 24
    max_rate = max((r[2] for r in rows), default=1)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{{width}}" height="{{height}}" viewBox="0 0 {{width}} {{height}}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{{font-family:"Microsoft YaHei","SimHei",Arial,sans-serif;}} .small{{font-size:13px;}} .label{{font-size:15px;font-weight:700;}} .title{{font-size:22px;font-weight:700;}}</style>',
        '<text x="28" y="38" class="title" fill="#1f2937">懂车帝平台智驾相关评价占比对比</text>',
        '<text x="28" y="61" class="small" fill="#64748b">统计口径：帖子标题或正文命中智驾、辅助驾驶、NOA、自动泊车、接管等关键词。</text>',
    ]
    for i, (model, count, rate) in enumerate(rows):
        y = top + i * (bar_h + gap)
        bar_w = 600 * rate / max_rate if max_rate else 0
        parts.append(f'<text x="28" y="{{y + 23}}" class="label" fill="#334155">{{svg_escape(model)}}</text>')
        parts.append(f'<rect x="{{left}}" y="{{y}}" width="600" height="{{bar_h}}" rx="5" fill="#eef2f7"/>')
        parts.append(f'<rect x="{{left}}" y="{{y}}" width="{{bar_w:.1f}}" height="{{bar_h}}" rx="5" fill="#2563a6"/>')
        parts.append(f'<text x="{{left + bar_w + 12:.1f}}" y="{{y + 23}}" class="label" fill="#1f2937">{{rate:.1f}}%（{{count}}条）</text>')
    parts.append("</svg>")
    Path(path).write_text("\\n".join(parts), encoding="utf-8")


def write_sentiment_svg(summary, path):
    width, height = 930, 430
    left, top = 170, 82
    bar_h, gap = 34, 24
    colors = {{"正向": "#2f7d59", "中性": "#aab3c2", "负向": "#b85c5c"}}
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{{width}}" height="{{height}}" viewBox="0 0 {{width}} {{height}}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{{font-family:"Microsoft YaHei","SimHei",Arial,sans-serif;}} .small{{font-size:13px;}} .label{{font-size:15px;font-weight:700;}} .title{{font-size:22px;font-weight:700;}}</style>',
        '<text x="28" y="38" class="title" fill="#1f2937">懂车帝平台用户评价情绪倾向</text>',
        '<text x="28" y="62" class="small" fill="#64748b">基于正负向关键词的粗粒度文本识别，主要用于观察口碑方向，不替代人工语义判断。</text>',
    ]
    legend_x = 640
    for k, label in enumerate(["正向", "中性", "负向"]):
        parts.append(f'<rect x="{{legend_x + k * 76}}" y="28" width="14" height="14" fill="{{colors[label]}}"/>')
        parts.append(f'<text x="{{legend_x + 20 + k * 76}}" y="40" class="small" fill="#334155">{{label}}</text>')
    for i, (model, data) in enumerate(summary.items()):
        total = int(data["unique_posts"]) or 1
        y = top + i * (bar_h + gap)
        x = left
        parts.append(f'<text x="28" y="{{y + 23}}" class="label" fill="#334155">{{svg_escape(model)}}</text>')
        for label in ["正向", "中性", "负向"]:
            value = int(data["sentiment_counts"].get(label, 0))
            w = 600 * value / total
            parts.append(f'<rect x="{{x:.1f}}" y="{{y}}" width="{{w:.1f}}" height="{{bar_h}}" fill="{{colors[label]}}"/>')
            if w > 42:
                parts.append(f'<text x="{{x + w / 2:.1f}}" y="{{y + 22}}" text-anchor="middle" class="small" fill="#ffffff">{{pct(value, total):.1f}}%</text>')
            x += w
    parts.append("</svg>")
    Path(path).write_text("\\n".join(parts), encoding="utf-8")


def write_word_cloud_svg(model, keywords, path):
    keywords = [(k, v) for k, v in keywords if v > 0][:55]
    width, height = 920, 560
    rng = random.Random(model)
    cx, cy = width / 2, height / 2 + 20
    max_count = max((v for _, v in keywords), default=1)
    min_count = min((v for _, v in keywords), default=1)
    palette = ["#1f4e79", "#2f7d59", "#8a5a2b", "#9a4f66", "#555f6f", "#b45f06"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{{width}}" height="{{height}}" viewBox="0 0 {{width}} {{height}}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{{font-family:"Microsoft YaHei","SimHei",Arial,sans-serif;font-weight:700;}}</style>',
        f'<text x="30" y="42" font-size="24" fill="#1f2937">{{svg_escape(model)}} 懂车帝评价关键词云</text>',
        '<text x="30" y="68" font-size="13" fill="#64748b" font-weight="400">根据帖子标题与正文中的高频主题词生成，字号代表出现次数。</text>',
    ]
    used = []
    for idx, (word, count) in enumerate(keywords):
        if max_count == min_count:
            size = 22
        else:
            size = 14 + 34 * (math.sqrt(count) - math.sqrt(min_count)) / (math.sqrt(max_count) - math.sqrt(min_count))
        angle = idx * 0.62
        radius = 12 + idx * 7.8
        for attempt in range(90):
            a = angle + attempt * 0.37
            r = radius + attempt * 2.5
            x = cx + math.cos(a) * r * 1.15 + rng.uniform(-10, 10)
            y = cy + math.sin(a) * r * 0.72 + rng.uniform(-8, 8)
            est_w = size * len(word) * 0.95
            est_h = size * 1.25
            x0, y0 = x - est_w / 2, y - est_h / 2
            x1, y1 = x + est_w / 2, y + est_h / 2
            if x0 < 20 or x1 > width - 20 or y0 < 88 or y1 > height - 20:
                continue
            if all(x1 < ux0 or x0 > ux1 or y1 < uy0 or y0 > uy1 for ux0, uy0, ux1, uy1 in used):
                used.append((x0, y0, x1, y1))
                color = palette[idx % len(palette)]
                rotate = -8 if idx % 7 == 0 else 0
                parts.append(f'<text x="{{x:.1f}}" y="{{y:.1f}}" text-anchor="middle" font-size="{{size:.1f}}" fill="{{color}}" transform="rotate({{rotate}} {{x:.1f}} {{y:.1f}})">{{svg_escape(word)}}</text>')
                break
    parts.append("</svg>")
    Path(path).write_text("\\n".join(parts), encoding="utf-8")


def main():
    out = Path(__file__).resolve().parent / "dongchedi_embedded_figures"
    out.mkdir(parents=True, exist_ok=True)
    write_theme_heatmap_svg(EMBEDDED_DATA, out / "fig_theme_heatmap.svg")
    write_smart_rate_svg(EMBEDDED_DATA, out / "fig_smart_driving_rate.svg")
    write_sentiment_svg(EMBEDDED_DATA, out / "fig_sentiment.svg")
    for model, data in EMBEDDED_DATA.items():
        safe = model.replace(" ", "_").replace("/", "_")
        write_word_cloud_svg(model, data["top_keywords"], out / f"wordcloud_{{safe}}.svg")
    (out / "embedded_data.json").write_text(json.dumps(EMBEDDED_DATA, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已生成图表到: {{out.resolve()}}")


if __name__ == "__main__":
    main()
'''
    path.write_text(source, encoding="utf-8")


def build_report(summary: dict[str, dict[str, object]]) -> str:
    lines: list[str] = []
    total_posts = sum(int(data["unique_posts"]) for data in summary.values())
    lines.append("# 懂车帝平台主流车型用户评价综合分析")
    lines.append("")
    lines.append(
        f"本次分析覆盖小米SU7、小鹏G7、比亚迪秦PLUS、特斯拉Model Y、问界M5五个车型，共提取并去重得到 {total_posts} 条懂车帝车友圈帖子。统计口径以帖子标题和正文为基础，同一帖子可同时命中多个评价主题。"
    )
    lines.append("")
    lines.append("## 车型总体统计")
    lines.append("")
    lines.append("| 车型 | 对应智驾系统 | 去重帖子数 | 智驾相关帖子 | 智驾相关占比 | 正向 | 中性 | 负向 |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for model, data in summary.items():
        total = int(data["unique_posts"])
        smart = int(data["theme_counts"].get("智能驾驶/辅助驾驶", 0))
        sent = data["sentiment_counts"]
        lines.append(
            f"| {model} | {MODEL_SYSTEMS.get(model, '')} | {total} | {smart} | {pct(smart, total):.1f}% | {sent.get('正向', 0)} | {sent.get('中性', 0)} | {sent.get('负向', 0)} |"
        )
    lines.append("")
    lines.append("## 主题分布")
    lines.append("")
    header = "| 车型 | " + " | ".join(THEMES) + " |"
    sep = "|---" + "|---:" * len(THEMES) + "|"
    lines.append(header)
    lines.append(sep)
    for model, data in summary.items():
        vals = [f"{data['theme_rates'].get(theme, 0):.1f}%" for theme in THEMES]
        lines.append("| " + model + " | " + " | ".join(vals) + " |")
    lines.append("")
    lines.append("## 分车型观察")
    lines.append("")
    for model, data in summary.items():
        top_themes = list(data["theme_counts"].items())[:3]
        top_terms = ", ".join(f"{k}({v})" for k, v in data["top_keywords"][:10])
        smart = int(data["theme_counts"].get("智能驾驶/辅助驾驶", 0))
        total = int(data["unique_posts"])
        lines.append(f"### {model}")
        lines.append(
            f"- 评价重心：{'; '.join(f'{k}{pct(v, total):.1f}%' for k, v in top_themes)}。智驾相关帖子 {smart} 条，占 {pct(smart, total):.1f}%。"
        )
        lines.append(f"- 高频关键词：{top_terms}。")
        if data["examples"].get("智能驾驶/辅助驾驶"):
            ex = data["examples"]["智能驾驶/辅助驾驶"][0]
            lines.append(f"- 智驾代表性反馈示例：{short_text(ex.get('title', '') + '：' + ex.get('body', ''), 140)}")
        lines.append("")
    lines.append("## 可写入论文的综合结论")
    lines.append("")
    lines.append(
        "从懂车帝平台评价看，消费者对智能驾驶系统的讨论并不是孤立存在的，而是与价格权益、交付服务、车机座舱、续航补能、驾驶操控和安全质量共同构成线上购车决策信息。智驾相关评价占比越高，说明该车型用户越容易把辅助驾驶能力作为产品认知的重要标签；但价格、交付和车机体验等主题同样会影响消费者对智驾价值的判断。"
    )
    lines.append(
        "五个车型中，小鹏G7、问界M5和小米SU7的智驾相关讨论更集中，体现出新势力品牌和智能化标签之间的强关联；特斯拉Model Y的讨论更多集中于价格优惠、车机体验和品牌口碑，说明其线上评价已经从单纯技术领先转向综合用车成本与体验评价；比亚迪秦PLUS的评价更偏向价格、能耗和实用性，智驾讨论相对较弱，体现出大众家用市场对经济性和稳定性的优先关注。"
    )
    lines.append(
        "从电子商务视角看，懂车帝等汽车垂直平台承担了网络商务信息聚合、用户口碑传播、产品比较和风险提示功能。平台评价能够降低消费者在智驾功能理解上的信息不对称，但也可能放大个别接管、误刹、车机卡顿或权益变化带来的负面感知。因此，车企在进行线上营销时，应将智驾功能边界、收费方式、OTA开放范围和安全责任提示表达清楚，平台也应建立标准化的智驾功能对比维度，提升消费者线上选车效率。"
    )
    return "\n".join(lines)


def analyze_all() -> dict[str, dict[str, object]]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    all_post_rows: list[dict[str, object]] = []
    theme_rows: list[dict[str, object]] = []
    term_rows: list[dict[str, object]] = []
    summary: dict[str, dict[str, object]] = {}

    folders = [p for p in INPUT_ROOT.iterdir() if p.is_dir() and p.name != "analysis_outputs"]
    folders.sort(key=lambda p: list(MODEL_NAMES).index(p.name) if p.name in MODEL_NAMES else 999)

    for folder in folders:
        model = MODEL_NAMES.get(folder.name, folder.name)
        raw_records: list[dict[str, str]] = []
        source_stats = []
        for path in sorted(folder.glob("*.txt")):
            raw = read_html(path)
            cards = extract_cards(raw)
            source_stats.append({"file": path.name, "posts": len(cards)})
            for card in cards:
                card["source_file"] = path.name
                card["model"] = model
            raw_records.extend(cards)

        seen = set()
        records: list[dict[str, str]] = []
        for record in raw_records:
            key = (record["href"], record["title"], record["body"][:140])
            if key not in seen:
                seen.add(key)
                records.append(record)

        themes, examples = classify_themes(records)
        total = len(records)
        theme_rates = {theme: pct(count, total) for theme, count in themes.items()}
        for theme in THEMES:
            theme_rows.append(
                {
                    "车型": model,
                    "主题": theme,
                    "命中帖子数": themes.get(theme, 0),
                    "去重帖子数": total,
                    "占比": theme_rates.get(theme, 0),
                }
            )

        sentiment_counts = Counter(sentiment_of(normalize_text(r)) for r in records)
        keywords = keyword_counter(records)
        grouped_terms = group_term_counts(records)
        for group, terms in grouped_terms.items():
            for term, count in terms.items():
                term_rows.append({"车型": model, "词组类别": group, "关键词": term, "出现次数": count})

        for idx, record in enumerate(records, 1):
            text = normalize_text(record)
            matched_themes = [theme for theme, words in THEMES.items() if count_terms(text, words)]
            all_post_rows.append(
                {
                    "车型": model,
                    "序号": idx,
                    "来源文件": record.get("source_file", ""),
                    "标题": record.get("title", ""),
                    "正文": record.get("body", ""),
                    "链接": record.get("href", ""),
                    "命中主题": "；".join(matched_themes),
                    "情绪倾向": sentiment_of(text),
                }
            )

        summary[model] = {
            "system": MODEL_SYSTEMS.get(model, ""),
            "source_stats": source_stats,
            "unique_posts": total,
            "theme_counts": {theme: themes.get(theme, 0) for theme in THEMES},
            "theme_rates": {theme: theme_rates.get(theme, 0.0) for theme in THEMES},
            "sentiment_counts": {label: sentiment_counts.get(label, 0) for label in ["正向", "中性", "负向"]},
            "top_keywords": keywords.most_common(40),
            "grouped_terms": grouped_terms,
            "examples": {
                theme: [
                    {
                        "title": ex.get("title", ""),
                        "body": short_text(ex.get("body", ""), 220),
                        "href": ex.get("href", ""),
                    }
                    for ex in examples.get(theme, [])
                ]
                for theme in THEMES
            },
        }

    csv_write(
        OUTPUT_DIR / "dongchedi_all_cars_posts.csv",
        all_post_rows,
        ["车型", "序号", "来源文件", "标题", "正文", "链接", "命中主题", "情绪倾向"],
    )
    csv_write(
        OUTPUT_DIR / "dongchedi_all_cars_theme_rates.csv",
        theme_rows,
        ["车型", "主题", "命中帖子数", "去重帖子数", "占比"],
    )
    csv_write(
        OUTPUT_DIR / "dongchedi_all_cars_key_terms.csv",
        term_rows,
        ["车型", "词组类别", "关键词", "出现次数"],
    )

    (OUTPUT_DIR / "dongchedi_all_cars_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUTPUT_DIR / "dongchedi_all_cars_report.md").write_text(build_report(summary), encoding="utf-8-sig")

    write_theme_heatmap_svg(summary, OUTPUT_DIR / "fig4-4_dongchedi_theme_heatmap.svg")
    write_smart_rate_svg(summary, OUTPUT_DIR / "fig4-5_dongchedi_smart_driving_rate.svg")
    write_sentiment_svg(summary, OUTPUT_DIR / "fig4-6_dongchedi_sentiment.svg")
    for model, data in summary.items():
        safe_name = model.replace(" ", "_").replace("/", "_")
        write_word_cloud_svg(
            model,
            data["top_keywords"],
            OUTPUT_DIR / f"wordcloud_{safe_name}.svg",
        )

    write_embedded_plotter(summary, OUTPUT_DIR / "plot_dongchedi_embedded.py")
    return summary


def main() -> None:
    summary = analyze_all()
    print(f"完成分析：{len(summary)} 个车型")
    for model, data in summary.items():
        total = int(data["unique_posts"])
        smart = int(data["theme_counts"].get("智能驾驶/辅助驾驶", 0))
        print(f"- {model}: {total} 条去重帖子，智驾相关 {smart} 条，占比 {pct(smart, total):.1f}%")
    print(f"输出目录：{OUTPUT_DIR}")


if __name__ == "__main__":
    main()
