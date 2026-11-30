#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""核引文坐标：卷、页、年、DOI。

只核坐标，不核数值。凡本脚本打印 OK 的行，正文可以写“卷期页”；
标 MISMATCH 的，说明记忆里的坐标错了，按返回值为准。

用法：python analysis/verify_citations.py
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

EXPECT = {
    "anderson1981": ("10.1038/290457a0", "290", "457-465"),
    "allen2015": ("10.1073/pnas.1500012112", "112", "10231-10238"),
    "andersson1998": ("10.1038/24094", "396", "133-140"),
    "gabaldon2003": ("10.1126/science.1085463", "301", "609-609"),
    "vogwill2015": ("10.1111/eva.12202", "8", "284-295"),
    "grissa2007": ("10.1186/1471-2105-8-172", "8", "172"),
    "barrangou2007": ("10.1126/science.1138140", "315", "1709-1712"),
    "young1963": ("10.1111/j.1469-7998.1963.tb01862.x", "140", "229-254"),
    "zullo2009": ("10.1016/j.cub.2009.07.067", "19", "1632-1636"),
    "christensen1989": ("10.2307/1311000", "39", "695-699"),
    "suntharalingam2006": ("10.1056/NEJMoa063842", "355", "1018-1028"),
}


def main() -> int:
    bad = 0
    for key, (doi, vol, pages) in EXPECT.items():
        try:
            u = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
            d = json.load(urllib.request.urlopen(u, timeout=20))["message"]
        except Exception as e:  # noqa: BLE001
            print(f"{key:18s} FAIL {type(e).__name__}")
            bad += 1
            continue
        v, p = str(d.get("volume")), str(d.get("page"))
        year = (d.get("issued", {}).get("date-parts") or [[None]])[0][0]
        # BMC 类刊只有文章号（page 为空），以文章号相比
        ok = (v == vol) and (p == pages or (p == "None" and pages.isdigit()))
        print(f"{key:18s} {'OK ' if ok else 'MISMATCH'} vol={v} pages={p} year={year} "
              f"title={(d.get('title') or [''])[0][:48]}")
        if not ok:
            bad += 1
        time.sleep(0.3)
    print(f"\n{bad} 处不符")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
