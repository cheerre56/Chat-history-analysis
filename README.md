# Chat-history-analysis
分析 LINE 聊天紀錄，輸出多種統計格式

-----

本工具可統計：
- 使用者總發言次數 (預設)
- 使用者每日發言次數 (`--group-by user-day`)

並支援輸出為文字、CSV、JSON、Markdown 表格。

## 準備資料
1. 從 LINE 導出聊天記錄為 `LINE_Podcast.txt` (或其他檔名)
2. 若為制表符（tab）分隔，且第 2 欄為使用者、第 1 欄為日期與時間，直接使用預設參數即可。

## 使用方法

最簡單的用法（與舊版相容）：

```bash
python3 main.py
```

預設讀取 `LINE_Podcast.txt`，輸出至 `all_user.txt`，內容為：

```text
<使用者> <次數>
```

### 常用參數
- `-i, --input`: 輸入檔案路徑（預設：`LINE_Podcast.txt`）
- `-o, --output`: 輸出檔案路徑，`-` 代表輸出到終端（預設：`all_user.txt`）
- `-f, --format`: 輸出格式：`text`/`csv`/`json`/`md`（預設：`text`）
- `-d, --delimiter`: 欄位分隔符，例如：`tab`、`comma`、`;`、`|`（預設：`tab`）
- `-u, --user-col`: 使用者欄位（從 1 計數，預設：2）
- `--header`: 第一列為標題（會略過）
- `--top N`: 僅輸出前 N 名
- `-s, --sort`: 排序方向：`desc` / `asc`（預設：`desc`）

### 依「使用者-日期」統計
如果資料第 1 欄是日期時間、第 2 欄是使用者，日期格式為 `YYYY/MM/DD HH:MM`：

```bash
python3 main.py --group-by user-day --date-col 1 --date-format "%Y/%m/%d %H:%M" -o -
```

輸出到終端，示例（text 格式）：

```text
Alice 2023-01-01 42
Bob 2023-01-01 17
```

也可以輸出 CSV/JSON/Markdown：

```bash
python3 main.py --group-by user-day --date-col 1 --date-format "%Y/%m/%d %H:%M" -f csv -o stats.csv
python3 main.py -f json -o stats.json
python3 main.py -f md -o stats.md
```

### 說明
- 日期格式可不提供，程式會嘗試常見格式；若失敗，請明確指定 `--date-format`。
- 分隔符 `--delimiter` 預設為 `tab`，可改為 `comma` 或單字元如 `;`、`|`。
- 排序採穩定排序；數值相同時依鍵名排序，確保結果可預期。

---

![image](https://user-images.githubusercontent.com/50831121/214760947-e781d1fe-8f05-4086-9094-1089dabd6880.png)
