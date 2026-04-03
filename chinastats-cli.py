#!/usr/bin/env python3
import argparse
import csv
import json
import os
import sys
import requests

BASE_URL = "https://data.stats.gov.cn/dg/website/publicrelease/web/external"


def str_width(s):
    return sum(2 if "\u4e00" <= c <= "\u9fff" else 1 for c in s)


def ljust_width(s, width):
    return s + " " * (width - str_width(s))


def rjust_width(s, width):
    return " " * (width - str_width(s)) + s


def center_width(s, width):
    padding = width - str_width(s)
    left = padding // 2
    return " " * left + s + " " * (padding - left)


class ChinaStatsClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json, text/plain, */*",
                "Content-Type": "application/json",
                "Referer": "https://data.stats.gov.cn/",
            }
        )
        try:
            self.session.get("https://data.stats.gov.cn/", timeout=10)
        except Exception:
            pass

    def get_data(self, payload):
        url = f"{BASE_URL}/getEsDataByCidAndDt"
        try:
            return self.session.post(url, json=payload, timeout=30).json()
        except Exception:
            return {"data": [], "success": False}


class YearlyDataManager:
    def __init__(self):
        self._pid_map = None

    @property
    def pid_map(self):
        if self._pid_map is None:
            self._load_csv()
        return self._pid_map

    def _load_csv(self):
        self._pid_map = {}
        base_dir = os.path.dirname(os.path.abspath(__file__))
        csv_path = os.path.join(base_dir, "china_yearly_catalog.csv")

        if not os.path.exists(csv_path):
            return

        with open(csv_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                is_leaf = row.get("isLeaf", "False") == "True"
                name = row.get("_name", "") or row.get("name", "")
                pid = row.get("_id", "")
                tree_pid = row.get("treeinfo_pid", "")

                if is_leaf:
                    self._pid_map[name] = {
                        "cid": pid,
                        "treeinfo_pid": tree_pid,
                        "isLeaf": is_leaf,
                    }

    def search(self, keyword):
        keyword = keyword.lower()
        results = []
        for name, info in self.pid_map.items():
            if keyword in name.lower():
                results.append({"name": name, **info})
        return results

    def get_path(self, cid):
        return "年度数据"

    def get_data_params(self, cid):
        return {
            "cid": cid,
            "indicatorIds": [],
            "daCatalogId": "",
            "das": [{"text": "全国", "value": "000000000000"}],
            "showType": "1",
            "dts": "",
            "rootId": "884c062607104a91967b22742537f44f",
        }


def print_table(data):
    if not data:
        print("无数据")
        return

    indicator_data = {}
    years = []

    for period in data:
        period_name = period.get("name", "")
        years.append(period_name)

        for val in period.get("values", []):
            indicator_name = val.get("i_showname", "").strip()
            value = val.get("value", "")
            if value is None:
                value = ""
            if isinstance(value, list):
                value = ""

            if indicator_name not in indicator_data:
                indicator_data[indicator_name] = {}
            indicator_data[indicator_name][period_name] = value

    years = sorted(years, reverse=True)

    col_widths = {"指标": 4}
    for name in indicator_data:
        col_widths["指标"] = max(col_widths["指标"], str_width(name))

    max_year_width = 4
    for year in years:
        for values in indicator_data.values():
            val = str(values.get(year, ""))
            max_year_width = max(max_year_width, str_width(val))

    max_year_width += 2
    for y in years:
        col_widths[y] = max_year_width

    header_parts = [ljust_width("指标", col_widths["指标"])]
    for y in years:
        header_parts.append(center_width(y.replace("年", ""), col_widths[y]))

    total = col_widths["指标"]
    for y in years:
        total += col_widths[y] + 1

    print("┌" + "─" * total + "┐")
    print("│" + "│".join(header_parts) + "│")
    print("├" + "─" * total + "┤")

    for name, values in indicator_data.items():
        row = [ljust_width(name, col_widths["指标"])]
        for y in years:
            row.append(rjust_width(str(values.get(y, "")), col_widths[y]))
        print("│" + "│".join(row) + "│")

    print("└" + "─" * total + "┘")


def print_csv(data):
    if not data:
        return

    indicator_data = {}
    years = []

    for period in data:
        period_name = period.get("name", "")
        years.append(period_name)

        for val in period.get("values", []):
            indicator_name = val.get("i_showname", "").strip()
            value = val.get("value", "")
            if value is None:
                value = ""
            if isinstance(value, list):
                value = ""

            if indicator_name not in indicator_data:
                indicator_data[indicator_name] = {}
            indicator_data[indicator_name][period_name] = value

    years = sorted(years, reverse=True)

    # CSV header
    header = ["指标"] + [y.replace("年", "") for y in years]
    print(",".join(header))

    # CSV rows
    for name, values in indicator_data.items():
        row = [name]
        for y in years:
            row.append(str(values.get(y, "")))
        print(",".join(row))


def main():
    parser = argparse.ArgumentParser(description="中国统计数据CLI")
    parser.add_argument("keyword", help="搜索关键词")
    parser.add_argument("--get", "-g", action="store_true", help="获取数据并以表格展示")
    parser.add_argument("--csv", "-c", action="store_true", help="输出CSV格式")
    args = parser.parse_args()

    manager = YearlyDataManager()
    results = manager.search(args.keyword)

    if not results:
        print(f"未找到: {args.keyword}")
        return 1

    print(f"找到 {len(results)} 个数据目录:\n")
    for r in results[:10]:
        print(f"  - {r['name']}")

    if args.get or args.csv:
        exact = [r for r in results if r["name"] == args.keyword]
        target = exact[0] if exact else results[0]

        print(f"\n正在获取: {target['name']}\n")

        client = ChinaStatsClient()
        params = manager.get_data_params(target["cid"])
        data = client.get_data(params)

        if data.get("success") and data.get("data"):
            if args.csv:
                print_csv(data["data"])
            else:
                print_table(data["data"])
        else:
            print("获取数据失败")

    return 0


if __name__ == "__main__":
    sys.exit(main())
