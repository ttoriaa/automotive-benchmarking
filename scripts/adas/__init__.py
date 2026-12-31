"""Attach charging facts only to unambiguous matching vehicle trims."""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
BRANDS = "埃安 特斯拉 飞凡 阿维塔 小鹏 奔驰 Polestar 远航 红旗 星纪元 智己 昊铂 奥迪 极氪 乐道 smart 岚图 理想 智界 小米 零跑 星途 与众 钛".split()


def normalize(text):
    return re.sub(r"\s+", "", text).casefold()


def join(cars, rows):
    for c in cars:
        c["make"] = next((b for b in BRANDS if c["n"].startswith(b)), "埃安")
        same = [r for r in rows if r["车系ID"] == c["d"]]
        if same and same[0]["品牌"]:
            c["make"] = same[0]["品牌"]
        matches = []
        for row in same:
            model = normalize(row["车型"])
            trim = normalize(c["name"])
            if not model.endswith(trim) or not re.match(r"20\d\d款", trim):
                continue
            if c["energy"] != row["动力形式"] or not c["km"] or c["km"] != row["纯电续航里程(km)CLTC"]:
                continue
            matches.append(row)
        if len(matches) == 1:
            r = matches[0]
            c.update(source=r["车型"], voltage=r["高压快充平台"], capacity=r["电池容量(kWh)"],
                     fast=r["快充时间(分钟)"], window=r["充电电量"], cell=r["电芯品牌"])
    return cars


def render(rows, date, style, nav, language):
    cars = join(json.loads((HERE / "data.json").read_text(encoding="utf8")), rows)
    if not cars or len({c["id"] for c in cars}) != len(cars):
        raise ValueError("Empty or duplicate ADAS trim IDs")
    print("ADAS matches:", sum("source" in c for c in cars))
    data = json.dumps(cars, ensure_ascii=False).replace("<", r"\u003c")
    template = (HERE / "page.html").read_text(encoding="utf8")
    return (template.replace("@STYLE@", style).replace("@NAV@", nav)
            .replace("@LANG@", language).replace("@DATE@", date).replace("@CARS@", data))
