"""Collect on a signed-in Mac. Validate the same snapshot again on GitHub."""
import argparse
import base64
import csv
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from zoneinfo import ZoneInfo

from browser_daily import collect, generate, model_rows

ROOT = Path(__file__).resolve().parents[1]
ZONE = ZoneInfo("Asia/Shanghai")
REPO = "ttoriaa/automotive-benchmarking"
LOCAL = Path.home() / "Library/Application Support/DongchediDaily"
FIELDS = {"官方指导价", "能源类型", "纯电续航里程(km)工信部", "纯电续航里程(km)CLTC",
          "高压快充平台", "充电时间", "快充电量(%)", "电池类型", "电芯品牌", "电池容量(kWh)", "电池能量密度(Wh/kg)"}


def series_ids():
    with (ROOT / "dongchedi_full_configs_2026-06-15.csv").open(encoding="utf-8-sig") as source:
        return list(dict.fromkeys(row["车系ID"] for row in csv.DictReader(source) if row["车系ID"].isdigit()))


def validate(snapshot, now):
    if set(snapshot) != {"collected_at", "tables"}:
        raise ValueError("采集文件结构异常")
    when = dt.datetime.fromisoformat(snapshot["collected_at"])
    if when.tzinfo is None or when.astimezone(ZONE).date() != now.date() or when > now + dt.timedelta(minutes=5):
        raise ValueError("采集时间与上海当日不一致")
    tables = snapshot["tables"]
    if sorted(t["series"] for t in tables) != sorted(series_ids()):
        raise ValueError("车系列表不完整或重复，停止发布")
    count = charged = 0
    for table in tables:
        if set(table) != {"series", "models", "fields"} or set(table["fields"]) - FIELDS:
            raise ValueError("存在非参数字段")
        for column in [table["models"], *table["fields"].values()]:
            if not isinstance(column, list) or any(
                not isinstance(v, str) or len(v) > 200 or re.search(r"[<>\r\n]|^\s*[=+@]", v)
                for v in column
            ):
                raise ValueError("参数内容异常")
        rows = list(model_rows(table))
        if not any(re.search(r"\d", row.get(k, "")) for row in rows
                   for k in ("纯电续航里程(km)工信部", "纯电续航里程(km)CLTC", "充电时间")):
            raise ValueError(f"{table['series']} 缺少可用续航及充电数据")
        for row in rows:
            if "纯电" in row["动力形式"] and float(row["价格(万元)"]) > 20:
                count += 1
                charged += bool(re.search(r"快充\s*\d", row.get("充电时间", "")))
    if count < 50 or not charged:
        raise ValueError(f"样本不足，符合筛选条件 {count}，有快充时间 {charged}")
    print(f"校验通过：{len(tables)} 个车系，{count} 款入选，{charged} 款有快充时间")
    return count


def upload(path):
    # Create only. A retry cannot silently replace an existing daily capture.
    endpoint = f"repos/{REPO}/contents/snapshots/{path.name}"
    payload = {"message": f"data: Dongchedi {path.stem}", "branch": "main",
               "content": base64.b64encode(path.read_bytes()).decode("ascii")}
    subprocess.run(["gh", "api", "--hostname", "github.com", "--method", "PUT", endpoint, "--input", "-", "--silent"],
                   input=json.dumps(payload), text=True, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["collect", "retry", "build", "check"])
    parser.add_argument("--scheduled", action="store_true")
    parser.add_argument("--upload", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    now = dt.datetime.now(ZONE)
    day = now.date().isoformat()
    if args.action in ("build", "check"):
        path = ROOT / "snapshots" / f"{day}.json"
    else:
        LOCAL.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = LOCAL / f"{day}.json"
    if args.action == "collect":
        tables = list(collect(series_ids(), LOCAL / "profile", interactive=not args.scheduled))
        snapshot = {"collected_at": dt.datetime.now(ZONE).isoformat(), "tables": tables}
        validate(snapshot, dt.datetime.now(ZONE))
        if dt.datetime.now(ZONE).date() != now.date():
            raise ValueError("采集跨日，请重新采集")
        with tempfile.NamedTemporaryFile(dir=LOCAL, mode="w", encoding="utf-8", delete=False) as stream:
            json.dump(snapshot, stream, ensure_ascii=False)
        os.replace(stream.name, path)
        print(f"采集结果已保存 {path}")
    if not path.is_file():
        raise SystemExit(f"::error title=缺少当日采集::{day} 未收到快照，请检查本机运行记录和登录状态")
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    expected = validate(snapshot, dt.datetime.now(ZONE))
    if args.action == "build":
        if not args.output:
            parser.error("build requires --output")
        generate(snapshot["tables"], args.output, day)
        rows = json.loads((args.output / "filtered.json").read_text(encoding="utf-8"))
        if len(rows) != expected or any(r["数据日期"] != day for r in rows):
            raise ValueError("生成结果与本次采集不符")
        (args.output / f"browser_{day}.csv").unlink()
    elif args.upload and args.action in ("collect", "retry"):
        upload(path)


if __name__ == "__main__":
    main()
