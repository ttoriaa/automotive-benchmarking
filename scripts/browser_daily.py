"""Generate an isolated report from rendered Dongchedi tables.

python -m pip install requests python-dotenv playwright
Requires Google Chrome on this computer.
python scripts/browser_daily.py 20041 3503 --output preview
Log in interactively if prompted. No browser profile is exported.
"""
import argparse
import csv
import datetime
import json
import re
import tempfile
from pathlib import Path

import run_dongchedi_daily as daily


def model_rows(table):
    sid, models, fields = table["series"], table["models"], table["fields"]
    if not sid.isdigit() or not models or len(set(models)) != len(models):
        raise ValueError("Invalid series or model names")
    if any(len(values) != len(models) for values in fields.values()):
        raise ValueError(f"{sid}: unequal column counts")
    for index, name in enumerate(models):
        row = {label: values[index] or "未明确显示" for label, values in fields.items()}
        row["车系ID"] = sid
        row["车型"] = name
        row["动力形式"] = row.pop("能源类型")
        price = row.pop("官方指导价")
        row["价格(万元)"] = price.removesuffix("万") if re.fullmatch(r"\d+(?:\.\d+)?万", price) else ""
        if "纯电" in row["动力形式"] and not row["价格(万元)"]:
            raise ValueError(f"{name}: 无明确指导价，停止以免误用车系价格")
        yield row


def collect(ids, profile=None, interactive=True):
    from playwright.sync_api import sync_playwright

    script = Path(__file__).with_name("browser_table.js").read_text(encoding="utf-8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch_persistent_context(
            str(profile) if profile else "", channel="chrome", headless=not interactive,
        )
        page = browser.pages[0] if browser.pages else browser.new_page()
        for sid in ids:
            page.goto(f"https://www.dongchedi.com/auto/params-carIds-x-{sid}", wait_until="domcontentloaded")
            print(f"{sid} 等待参数表，如需登录请在浏览器内完成。")
            if not interactive and "/login-required" in page.url:
                raise RuntimeError("懂车帝登录已过期，请重新运行交互采集")
            page.locator('div[class*="table_row__"] h1').first.wait_for(timeout=180000 if interactive else 30000)
            page.get_by_text("能源类型", exact=True).first.wait_for(timeout=30000)
            table = page.evaluate("() => {\n" + script + "\nreturn readParameterTable();\n}")
            if table["series"] != sid:
                raise ValueError(f"{sid}: 车系不符")
            yield table
        browser.close()


def generate(tables, directory, date):
    tables = list(tables)
    rows = [row for table in tables for row in model_rows(table)]
    if not rows or len({t["series"] for t in tables}) != len(tables):
        raise ValueError("Empty or duplicate series")
    if not any("纯电" in row["动力形式"] and re.search(r"快充\s*\d", row.get("充电时间", "")) for row in rows):
        raise ValueError("未读取到纯电车型快充时间，停止生成")
    if directory.exists():
        raise FileExistsError(directory)
    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory.parent) as temporary:
        staging = Path(temporary)
        source = staging / f"browser_{date}.csv"
        with source.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
            writer.writeheader()
            writer.writerows(rows)
        previous_root = daily.REPORT_ROOT
        try:
            daily.REPORT_ROOT = staging / "reports"
            args = argparse.Namespace(date=date, source=str(source.resolve()), price_map=str(source.resolve()),
                                      no_backfill_missing=True, refresh_source=False, price_threshold_wan=20,
                                      skip_confluence=True, dry_run=False)
            daily.run(args)
        finally:
            daily.REPORT_ROOT = previous_root
        report = staging / "reports" / date
        result = json.loads((report / "filtered.json").read_text(encoding="utf-8"))
        if not any(re.fullmatch(r"\d+(?:\.\d+)?", row["快充时间(分钟)"]) for row in result):
            raise ValueError("筛选后没有可用快充时间")
        source.rename(report / source.name)
        report.rename(directory)
    print(f"本地验证结果 {directory.resolve()}，共 {len(result)} 款")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("series", nargs="+", help="懂车帝车系 ID，例如 20041 3503")
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    if not all(re.fullmatch(r"[0-9]+", sid) for sid in options.series):
        parser.error("车系 ID 必须是数字")
    generate(collect(options.series), options.output, datetime.date.today().isoformat())
