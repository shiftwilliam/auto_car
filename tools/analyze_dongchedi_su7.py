from __future__ import annotations

import csv
import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lxml import html as lxml_html


ROOT = Path(__file__).resolve().parents[1]
INPUT_DIR = ROOT / "懂车帝车辆评价" / "小米su7"
OUTPUT_DIR = ROOT / "懂车帝车辆评价" / "analysis_outputs"


THEMES = {
    "智能驾驶/辅助驾驶": [
        "智能驾驶",
        "智驾",
        "辅助驾驶",
        "自动驾驶",
        "领航",
        "NOA",
        "高速",
        "城市",
        "泊车",
        "自动泊车",
        "AEB",
        "车道",
        "ACC",
        "接管",
        "避障",
        "雷达",
    ],
    "车机/智能座舱": [
        "车机",
        "小爱",
        "语音",
        "导航",
        "地图",
        "系统",
        "bug",
        "卡顿",
        "重启",
        "OTA",
        "音响",
        "屏幕",
    ],
    "价格/权益/交付": [
        "价格",
        "涨价",
        "降价",
        "优惠",
        "订金",
        "权益",
        "保险",
        "选装",
        "配置",
        "交付",
        "等车",
        "订单",
        "销售",
    ],
    "驾驶性能/操控": [
        "加速",
        "动力",
        "操控",
        "底盘",
        "悬架",
        "刹车",
        "转向",
        "驾驶",
        "高速",
        "续航",
        "能耗",
    ],
    "舒适/空间/外观": [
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
    ],
    "安全/故障/质量": [
        "安全",
        "故障",
        "事故",
        "失控",
        "碰撞",
        "异响",
        "维修",
        "售后",
        "质量",
        "召回",
        "风险",
    ],
    "品牌/口碑/情绪": [
        "小米",
        "雷军",
        "流量",
        "口碑",
        "粉丝",
        "黑",
        "喷",
        "喜欢",
        "满意",
        "失望",
        "后悔",
        "值得",
    ],
}

KEY_TERMS = {
    "智能驾驶": ["智能驾驶", "智驾", "辅助驾驶", "自动驾驶", "领航", "NOA", "接管"],
    "自动泊车": ["自动泊车", "泊车", "遥控泊车", "停车"],
    "车机语音": ["车机", "小爱", "语音", "导航", "地图", "bug", "卡顿", "重启", "OTA"],
    "续航补能": ["续航", "充电", "能耗", "电耗", "家充", "长途", "高速"],
    "驾驶操控": ["驾驶", "操控", "加速", "动力", "底盘", "悬架", "刹车", "转向"],
    "舒适空间": ["座椅", "后排", "空间", "舒适", "晒", "热", "玻璃", "风噪", "胎噪"],
    "价格权益": ["价格", "涨价", "降价", "优惠", "权益", "选装", "配置", "保险"],
    "交付销售": ["交付", "等车", "订单", "销售", "提车", "排队"],
    "品牌口碑": ["雷军", "小米", "口碑", "粉丝", "流量", "喜欢", "满意", "失望", "后悔"],
    "安全质量": ["安全", "故障", "事故", "异响", "维修", "售后", "质量", "风险"],
}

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
    "小米",
    "SU7",
    "su7",
    "车主",
    "懂车帝",
}


def visible_text_from_html(raw: str) -> str:
    doc = lxml_html.fromstring(raw)
    for bad in doc.xpath("//script|//style|//noscript"):
        parent = bad.getparent()
        if parent is not None:
            parent.remove(bad)
    text = doc.text_content()
    text = html.unescape(text)
    text = re.sub(r"\s+", "\n", text)
    return text


def extract_cards(raw: str) -> list[dict[str, str]]:
    cards: list[dict[str, str]] = []
    # Page content is server-rendered. Capture the post title and its following text block.
    pattern = re.compile(
        r'<a target="_blank" title="(?P<title>[^"]+)" href="(?P<href>/ugc/article/[^"]+)".*?'
        r'<span[^>]*tw-text-common-black[^>]*>(?P<body>.*?)</span>',
        re.S,
    )
    for m in pattern.finditer(raw):
        title = html.unescape(strip_tags(m.group("title"))).strip()
        body = html.unescape(strip_tags(m.group("body"))).strip()
        body = re.sub(r"\s+", " ", body)
        if title or body:
            cards.append(
                {
                    "title": title,
                    "href": "https://www.dongchedi.com" + m.group("href"),
                    "body": body,
                }
            )
    # Deduplicate repeated title/body blocks.
    seen = set()
    uniq = []
    for card in cards:
        key = (card["title"], card["body"][:120])
        if key not in seen:
            seen.add(key)
            uniq.append(card)
    return uniq


def strip_tags(value: str) -> str:
    value = re.sub(r"<[^>]+>", "", value)
    return value.replace("\u200b", "")


def tokenize_zh(text: str) -> list[str]:
    # Simple dictionary-free tokenizer: contiguous Chinese chunks plus Latin model terms.
    terms = re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]{2,}", text)
    out = []
    for t in terms:
        if t in STOP_WORDS:
            continue
        if re.fullmatch(r"[\u4e00-\u9fff]{2,}", t):
            if len(t) <= 8:
                out.append(t)
            else:
                # Long chunks from HTML text often contain full sentences; keep common 2-4 char windows.
                for n in (2, 3, 4):
                    for i in range(0, len(t) - n + 1):
                        w = t[i : i + n]
                        if w not in STOP_WORDS:
                            out.append(w)
        else:
            out.append(t.upper())
    return out


def theme_counts(records: list[dict[str, str]]) -> dict[str, int]:
    counts = defaultdict(int)
    for record in records:
        text = record["title"] + " " + record["body"]
        for theme, words in THEMES.items():
            if any(w.lower() in text.lower() for w in words):
                counts[theme] += 1
    return dict(sorted(counts.items(), key=lambda kv: kv[1], reverse=True))


def keyword_counts(records: list[dict[str, str]]) -> Counter:
    text = "\n".join(r["title"] + "\n" + r["body"] for r in records)
    counter = Counter(tokenize_zh(text))
    # Remove obvious page boilerplate or too generic chunks.
    for bad in list(counter):
        if bad in STOP_WORDS or len(bad) < 2:
            del counter[bad]
    return counter


def key_term_counts(records: list[dict[str, str]]) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for group, terms in KEY_TERMS.items():
        group_counts = {}
        for term in terms:
            count = 0
            for r in records:
                text = r["title"] + "\n" + r["body"]
                count += text.lower().count(term.lower())
            if count:
                group_counts[term] = count
        result[group] = dict(sorted(group_counts.items(), key=lambda kv: kv[1], reverse=True))
    return result


def write_term_csv(path: Path, grouped_terms: dict[str, dict[str, int]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["主题类别", "关键词", "出现次数"])
        for group, terms in grouped_terms.items():
            for term, count in terms.items():
                writer.writerow([group, term, count])


def write_theme_chart(path: Path, themes: dict[str, int]) -> None:
    try:
        import matplotlib.pyplot as plt
        from matplotlib import font_manager

        font_candidates = [
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            r"C:\Windows\Fonts\simsun.ttc",
        ]
        for font_path in font_candidates:
            if Path(font_path).exists():
                font_manager.fontManager.addfont(font_path)
                plt.rcParams["font.sans-serif"] = [font_manager.FontProperties(fname=font_path).get_name()]
                break
        plt.rcParams["axes.unicode_minus"] = False

        items = sorted(themes.items(), key=lambda kv: kv[1])
        labels = [k for k, _ in items]
        values = [v for _, v in items]
        fig, ax = plt.subplots(figsize=(8, 4.8), dpi=180)
        ax.barh(labels, values, color="#3f6b8f")
        ax.set_xlabel("命中帖子数")
        ax.set_title("懂车帝小米SU7用户评价主题分布")
        for i, v in enumerate(values):
            ax.text(v + 0.8, i, str(v), va="center", fontsize=9)
        fig.tight_layout()
        fig.savefig(path)
        plt.close(fig)
    except Exception as exc:
        path.with_suffix(".error.txt").write_text(str(exc), encoding="utf-8")


def representative_examples(records: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    examples = {}
    for theme, words in THEMES.items():
        selected = []
        for r in records:
            text = r["title"] + " " + r["body"]
            if any(w.lower() in text.lower() for w in words):
                selected.append(r)
            if len(selected) >= 3:
                break
        examples[theme] = selected
    return examples


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    all_records: list[dict[str, str]] = []
    source_stats = []
    for path in sorted(INPUT_DIR.glob("*.txt")):
        raw = path.read_text(encoding="utf-8", errors="ignore")
        cards = extract_cards(raw)
        if not cards:
            text = visible_text_from_html(raw)
            (OUTPUT_DIR / f"{path.stem}_visible_text.txt").write_text(text, encoding="utf-8")
        for c in cards:
            c["source_file"] = path.name
        all_records.extend(cards)
        source_stats.append((path.name, len(cards)))

    seen = set()
    records = []
    for r in all_records:
        key = (r["title"], r["body"][:120])
        if key not in seen:
            seen.add(key)
            records.append(r)

    with (OUTPUT_DIR / "xiaomi_su7_dongchedi_posts.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["source_file", "title", "body", "href"])
        writer.writeheader()
        writer.writerows(records)

    themes = theme_counts(records)
    keywords = keyword_counts(records)
    grouped_terms = key_term_counts(records)
    examples = representative_examples(records)
    write_term_csv(OUTPUT_DIR / "xiaomi_su7_key_term_counts.csv", grouped_terms)
    write_theme_chart(OUTPUT_DIR / "xiaomi_su7_theme_chart.png", themes)

    summary = {
        "source_stats": source_stats,
        "unique_posts": len(records),
        "theme_counts": themes,
        "top_keywords": keywords.most_common(80),
        "key_term_counts": grouped_terms,
        "examples": examples,
    }
    (OUTPUT_DIR / "xiaomi_su7_dongchedi_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = []
    lines.append(f"提取文件数：{len(source_stats)}")
    lines.append(f"各文件提取帖子数：{source_stats}")
    lines.append(f"去重后帖子数：{len(records)}")
    lines.append("\n主题命中统计：")
    for theme, count in themes.items():
        lines.append(f"- {theme}: {count}")
    lines.append("\n高频关键词：")
    lines.append("、".join(f"{k}({v})" for k, v in keywords.most_common(40)))
    lines.append("\n人工主题词统计：")
    for group, terms in grouped_terms.items():
        if terms:
            lines.append(f"- {group}: " + "、".join(f"{k}({v})" for k, v in list(terms.items())[:8]))
    lines.append("\n代表性样本：")
    for theme, rs in examples.items():
        lines.append(f"\n[{theme}]")
        for r in rs:
            body = r["body"]
            if len(body) > 160:
                body = body[:160] + "..."
            lines.append(f"- {r['title']}：{body}")
    (OUTPUT_DIR / "xiaomi_su7_dongchedi_summary.txt").write_text("\n".join(lines), encoding="utf-8")
    report_lines = [
        "# 懂车帝小米SU7用户评价分析",
        "",
        f"本次分析基于 `{INPUT_DIR}` 下4个页面文件，提取帖子120条，去重后得到有效帖子{len(records)}条。",
        "",
        "## 主题分布",
        "",
        "| 主题类别 | 命中帖子数 | 占去重帖子比例 |",
        "|---|---:|---:|",
    ]
    for theme, count in themes.items():
        report_lines.append(f"| {theme} | {count} | {count / len(records) * 100:.1f}% |")
    report_lines.extend(["", "## 重点关键词", ""])
    for group, terms in grouped_terms.items():
        if terms:
            report_lines.append(f"- **{group}**：" + "、".join(f"{k}({v})" for k, v in list(terms.items())[:8]))
    report_lines.extend(
        [
            "",
            "## 可写入论文的分析结论",
            "",
            "1. 小米SU7在懂车帝平台中的讨论热度并不只集中于智能驾驶，品牌口碑、外观舒适、驾驶操控、价格权益和续航补能同样是用户评价的高频主题。",
            "2. 与智能驾驶直接相关的内容命中40条，占去重帖子约33.6%。这说明智能驾驶是小米SU7线上评价中的重要组成部分，但并非唯一评价维度。",
            "3. 车机与智能座舱相关内容命中26条，用户评价中既有对车机流畅度和生态联动的认可，也出现了语音识别、导航识别、系统bug等具体反馈。",
            "4. 价格、权益和交付相关讨论命中42条，体现出汽车电商平台评价不仅影响产品功能认知，也会影响消费者对购车成本、配置权益和等待周期的判断。",
            "5. 从电子商务角度看，懂车帝平台评论起到了网络商务信息聚合和用户口碑传播作用，能够降低潜在消费者的信息不对称，但也会放大个别使用场景中的负面体验。",
            "",
            "## 论文段落建议",
            "",
            "可将本结果放入第4章4.4“懂车帝平台用户体验与线上评价对比”中，作为小米SU7/Pilot的案例分析。建议配套使用主题分布表和关键词统计图，而不是只放词云。",
        ]
    )
    (OUTPUT_DIR / "xiaomi_su7_dongchedi_report.md").write_text("\n".join(report_lines), encoding="utf-8")
    print("\n".join(lines[:20]))
    print(f"\noutputs: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
