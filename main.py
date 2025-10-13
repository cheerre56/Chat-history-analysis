from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, List, Optional, Tuple


# -------------------------
# CLI and core functionality
# -------------------------

DEFAULT_INPUT = "LINE_Podcast.txt"
DEFAULT_OUTPUT = "all_user.txt"


@dataclass
class ParseConfig:
    input_path: str
    encoding: str
    delimiter: str  # one of "tab", ","/"comma", or a single-character delimiter
    user_col_1_based: int
    date_col_1_based: Optional[int]
    date_format: Optional[str]
    has_header: bool
    group_by: str  # "user" or "user-day"
    top: Optional[int]
    output_path: Optional[str]
    output_format: str  # "text", "csv", "json", "md"
    sort: str  # "desc" or "asc"


def parse_args() -> ParseConfig:
    parser = argparse.ArgumentParser(
        description=(
            "分析 LINE 聊天紀錄，統計使用者發言次數。預設讀取 "
            f"{DEFAULT_INPUT} 並輸出 {DEFAULT_OUTPUT}。"
        )
    )
    parser.add_argument(
        "-i",
        "--input",
        default=DEFAULT_INPUT,
        help="輸入檔案路徑 (預設: %(default)s)",
    )
    parser.add_argument(
        "-e",
        "--encoding",
        default="utf-8",
        help="檔案編碼 (預設: %(default)s)",
    )
    parser.add_argument(
        "-d",
        "--delimiter",
        default="tab",
        help="欄位分隔符，例如: tab, comma, ;, | (預設: tab)",
    )
    parser.add_argument(
        "-u",
        "--user-col",
        type=int,
        default=2,
        help=(
            "使用者欄位(從1開始計數)。預設: 2 (與原腳本相容，第二欄)"
        ),
    )
    parser.add_argument(
        "--date-col",
        type=int,
        default=None,
        help="日期欄位(從1開始計數)。若使用 --group-by user-day，建議提供。",
    )
    parser.add_argument(
        "--date-format",
        default=None,
        help=(
            "日期格式 (例如: %%Y/%%m/%%d 或 %%Y-%%m-%%d %%H:%%M)。"
            "若未提供，將僅在可能時嘗試自動解析常見格式。"
        ),
    )
    parser.add_argument(
        "--header",
        action="store_true",
        help="第一列為標題。提供此參數時將略過第一列。",
    )
    parser.add_argument(
        "-g",
        "--group-by",
        choices=["user", "user-day"],
        default="user",
        help="統計群組方式 (預設: user)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=None,
        help="僅輸出前 N 名 (預設: 不限制)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=DEFAULT_OUTPUT,
        help="輸出檔案路徑；使用 - 表示輸出到終端 (預設: %(default)s)",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=["text", "csv", "json", "md"],
        default="text",
        help="輸出格式: text/csv/json/md (預設: text)",
    )
    parser.add_argument(
        "-s",
        "--sort",
        choices=["desc", "asc"],
        default="desc",
        help="排序方向 (預設: desc，依次數由高到低)",
    )

    args = parser.parse_args()

    return ParseConfig(
        input_path=args.input,
        encoding=args.encoding,
        delimiter=args.delimiter,
        user_col_1_based=args.user_col,
        date_col_1_based=args.date_col,
        date_format=args.date_format,
        has_header=args.header,
        group_by=args.group_by,
        top=args.top,
        output_path=None if args.output == "-" else args.output,
        output_format=args.format,
        sort=args.sort,
    )


def resolve_delimiter(delimiter: str) -> str:
    lowered = delimiter.lower()
    if lowered in {"tab", "\t"}:
        return "\t"
    if lowered in {"comma", ","}:
        return ","
    if len(delimiter) == 1:
        return delimiter
    # Fallback: treat as tab to be compatible with original script
    return "\t"


def try_parse_date(raw: str, fmt: Optional[str]) -> Optional[datetime]:
    raw = raw.strip()
    if not raw:
        return None
    if fmt:
        try:
            return datetime.strptime(raw, fmt)
        except Exception:
            return None
    # Try a few common formats if no explicit format is provided
    common_formats = [
        "%Y/%m/%d",
        "%Y-%m-%d",
        "%Y/%m/%d %H:%M",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
    ]
    for candidate in common_formats:
        try:
            return datetime.strptime(raw, candidate)
        except Exception:
            continue
    return None


def read_rows(
    path: str,
    encoding: str,
    delimiter: str,
    has_header: bool,
) -> Iterable[List[str]]:
    delim = resolve_delimiter(delimiter)
    with open(path, "r", encoding=encoding, newline="") as fh:
        reader = csv.reader(fh, delimiter=delim)
        first = True
        for row in reader:
            if first and has_header:
                first = False
                continue
            first = False
            if not row:
                continue
            yield row


def count_by_user(
    rows: Iterable[List[str]],
    user_col_zero_based: int,
) -> Counter:
    counts: Counter = Counter()
    for row in rows:
        if user_col_zero_based < 0 or user_col_zero_based >= len(row):
            continue
        user = row[user_col_zero_based].strip()
        if not user:
            continue
        counts[user] += 1
    return counts


def count_by_user_day(
    rows: Iterable[List[str]],
    user_col_zero_based: int,
    date_col_zero_based: int,
    date_format: Optional[str],
) -> Counter:
    counts: Counter = Counter()
    for row in rows:
        if (
            user_col_zero_based < 0
            or user_col_zero_based >= len(row)
            or date_col_zero_based < 0
            or date_col_zero_based >= len(row)
        ):
            continue
        user = row[user_col_zero_based].strip()
        raw_date = row[date_col_zero_based]
        dt = try_parse_date(raw_date, date_format)
        if not user or not dt:
            continue
        key = f"{user} {dt.date()}"
        counts[key] += 1
    return counts


def sort_counts(counts: Counter, order: str) -> List[Tuple[str, int]]:
    reverse = order == "desc"
    # Stable sort by (-count, name) for desc; (count, name) for asc
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]) if reverse else (kv[1], kv[0]))


def render_output(
    items: List[Tuple[str, int]],
    fmt: str,
) -> str:
    if fmt == "json":
        return json.dumps(
            [{"key": k, "count": v} for k, v in items], ensure_ascii=False, indent=2
        )
    if fmt == "csv":
        # Always use comma for output CSV
        lines = ["key,count"]
        lines.extend([f"{k},{v}" for k, v in items])
        return "\n".join(lines)
    if fmt == "md":
        lines = ["| key | count |", "| --- | ---: |"]
        lines.extend([f"| {k} | {v} |" for k, v in items])
        return "\n".join(lines)
    # default text: one per line "key count"
    return "\n".join(f"{k} {v}" for k, v in items)


def main() -> None:
    cfg = parse_args()

    user_col_zero_based = max(0, cfg.user_col_1_based - 1)
    date_col_zero_based = (
        None if cfg.date_col_1_based is None else max(0, cfg.date_col_1_based - 1)
    )

    rows = list(
        read_rows(
            path=cfg.input_path,
            encoding=cfg.encoding,
            delimiter=cfg.delimiter,
            has_header=cfg.has_header,
        )
    )

    if cfg.group_by == "user-day":
        if date_col_zero_based is None:
            raise SystemExit(
                "需要提供 --date-col 以使用 --group-by user-day"
            )
        counts = count_by_user_day(
            rows, user_col_zero_based=user_col_zero_based, date_col_zero_based=date_col_zero_based, date_format=cfg.date_format
        )
    else:
        counts = count_by_user(rows, user_col_zero_based=user_col_zero_based)

    items = sort_counts(counts, order=cfg.sort)
    if cfg.top is not None and cfg.top > 0:
        items = items[: cfg.top]

    output_text = render_output(items, cfg.output_format)

    if cfg.output_path:
        with open(cfg.output_path, "w", encoding="utf-8") as fh:
            fh.write(output_text)
        # Also echo to terminal for convenience
        print(output_text)
    else:
        print(output_text)


if __name__ == "__main__":
    main()
