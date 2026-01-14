# 📊 data_processing.py 程式碼解析

這個程式的目的是將 **多個資料來源** 整合成一個統一的 CSV 檔案，用於後續的 Kappa 分析。

---

## 🏗️ 整體架構流程

```
┌─────────────────────────────────────────────────────────────────┐
│  0. 題目分類函數      將 54 題分類到五大類別 (可供其他模組使用)   │
├─────────────────────────────────────────────────────────────────┤
│  1. ID Mapping          從 log 資料夾建立 時間戳 ↔ S_code 對照表  │
├─────────────────────────────────────────────────────────────────┤
│  2. 讀取 Supervisor     人類評分者 (ruyi, YC) 的評分資料          │
├─────────────────────────────────────────────────────────────────┤
│  3. 讀取 System Data    AI (PatienZ) 的評分 (AMI.csv, influenza) │
├─────────────────────────────────────────────────────────────────┤
│  4. 清理 & 對齊         處理損壞資料、統一欄位格式                 │
├─────────────────────────────────────────────────────────────────┤
│  5. 日期篩選            排除 <= 20250218 的測試資料               │
├─────────────────────────────────────────────────────────────────┤
│  6. 排序 & 輸出         依 Sample ID → Rater 排序後輸出 CSV       │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📌 0. 題目分類函數 (Item Classification)

### 新增功能

這個模組新增了題目分類功能，將 54 個評分項目分類到五大類別，供 `kappa_analysis.py` 使用。

### 分類函數

```python
def classify_item(item_name):
    """根據題目名稱精確分類到五大類別"""
    # Part 5: 處置 (7題)
    # Part 4: 診斷 (8題)
    # Part 3: 溝通與關懷能力 (18題)
    # Part 2: 過去病史 (9題)
    # Part 1: 現在病史 (12題)
    ...
    return 'Unknown'  # 若無法分類
```

### 輔助函數

| 函數 | 說明 | 返回值 |
|------|------|--------|
| `classify_item(item_name)` | 分類單一題目 | 類別名稱字串 |
| `get_category_items(score_cols)` | 將所有欄位分類 | `{類別: [欄位列表]}` |
| `get_item_category_mapping(score_cols)` | 取得對應表 | `{欄位: 類別}` |

### 預定義常數

```python
CATEGORY_ORDER = [
    'Part 1: 現在病史',
    'Part 2: 過去病史', 
    'Part 3: 溝通與關懷',
    'Part 4: 診斷',
    'Part 5: 處置'
]
```

### 分類邏輯

每個類別使用關鍵字模式匹配：

| 類別 | 題數 | 關鍵字範例 |
|------|------|-----------|
| Part 1: 現在病史 | 12 | 病程、病狀位置、性質、起始時間... |
| Part 2: 過去病史 | 9 | 內科病史、外科病史、過敏史... |
| Part 3: 溝通與關懷 | 18 | 自我介紹、確認姓名、同理心... |
| Part 4: 診斷 | 8 | 主診斷、鑑別診斷... |
| Part 5: 處置 | 7 | 處置、有助於確認、有助於排除... |

---

## 📌 1. ID Mapping（行 14-31）

### 程式碼

```python
student_map = {}  # 時間戳 → S_code (如 '20250219135600245' → 'S10')
s_code_map = {}   # S_code → 時間戳

if os.path.exists(log_folder):
    for filename in os.listdir(log_folder):
        if filename.endswith('.txt'):
            name_body = filename.replace('.txt', '')
            parts = name_body.split('_')
            if len(parts) >= 2:
                s_code = parts[0]
                timestamp = parts[-1]
                student_map[timestamp] = s_code
                s_code_map[s_code] = timestamp
```

### 說明

從 `PatientZ_alpha_test_log/` 資料夾讀取檔名，建立雙向對照表。

| 檔名範例 | 解析結果 |
|----------|----------|
| `S10_20250219135600245.txt` | `s_code = 'S10'`, `timestamp = '20250219135600245'` |

### 對照表用途

| 對照表 | 方向 | 用途 |
|--------|------|------|
| `student_map` | 時間戳 → S_code | 將 AI 資料的時間戳轉換為學生代號 |
| `s_code_map` | S_code → 時間戳 | 用於日期篩選（判斷測試日期） |

---

## 📌 2. Supervisor Data（行 33-55）

### 程式碼

```python
try:
    df_sup = pd.read_csv(supervisor_file, encoding='utf-8-sig')
except UnicodeDecodeError:
    df_sup = pd.read_csv(supervisor_file, encoding='cp950')

# 識別評分欄位
score_cols = []
start_index = 4
for col in df_sup.columns[start_index:]:
    if "(評語)" in col or "您會建議" in col or "改進的地方" in col or "其他想對" in col:
        break
    score_cols.append(col)
```

### 說明

讀取人類評分者的 Google Forms 回覆 CSV，並識別 54 個評分欄位。

### CSV 結構

| 索引 | 欄位類型 | 內容 |
|------|----------|------|
| 0 | 時間戳記 | `2025/02/19 下午3:46:55` |
| 1 | 評分者名稱 | `ruyi` |
| 2 | 學生檔案代號 | `S10` |
| 3 | 其他元資料 | ... |
| **4-57** | **評分項目** | 54 個評分題目 |
| 58+ | 評語欄位 | 文字回饋（停止提取） |

### score_cols 內容

```python
score_cols = [
    # Part 1: 現在病史 (12題)
    '1.醫生有先請病人陳述病程',
    '2.醫生有詢問發生病狀的位置（包含任何轉移端）',
    # ... 共 12 題
    
    # Part 2: 過去病史 (9題)
    # Part 3: 溝通與關懷能力 (18題)
    # Part 4: 診斷 (8題)
    # Part 5: 處置 (7題)
]
# 總計：12 + 9 + 18 + 8 + 7 = 54 題
```

---

## 📌 3. System Data Reading Helper（行 57-72）

### 程式碼

```python
def robust_read(filepath, suspected_encodings=['cp950', 'utf-8-sig', 'ansi']):
    for enc in suspected_encodings:
        try:
            df = pd.read_csv(filepath, header=None, encoding=enc)
            print(f"Read {os.path.basename(filepath)} with {enc}")
            return df
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"Error reading {filepath} with {enc}: {e}")
    return pd.DataFrame()
```

### 說明

嘗試多種編碼讀取 CSV（處理中文編碼問題）。

| 編碼 | 說明 |
|------|------|
| `cp950` | 繁體中文 Windows 預設編碼 |
| `utf-8-sig` | UTF-8 with BOM |
| `ansi` | Windows ANSI 編碼 |

---

## 📌 4. Process System Data（行 76-151）

這是最複雜的函數，處理 AI (PatienZ) 的評分資料。

### 函數簽名

```python
def process_system_data(df, case_name, fix_corrupted_ami=False):
```

### 4.1 損壞資料修復

**問題**：AMI.csv 前 3 筆時間戳被 Excel 轉換成科學記號 `2.02502E+13`

```python
corrupted_ami_counter = 0
corrupted_map = {0: 'S1', 1: 'S2', 2: 'S3'}

# 偵測損壞資料
is_corrupted = False
if fix_corrupted_ami:
    for val in row.values:
        if '2.02502E+13' in str(val):
            is_corrupted = True
            break

# 修復損壞資料
if is_corrupted and corrupted_ami_counter in corrupted_map:
    s_manual = corrupted_map[corrupted_ami_counter]
    entry = {
        'Sample': s_manual,  # 手動指定 S1, S2, S3
        'Rater': 'PatienZ',
        'Case Type': case_name
    }
```

**執行流程**：
```
AMI.csv 第 0 列 → 偵測到 '2.02502E+13' → Sample = 'S1'
AMI.csv 第 1 列 → 偵測到 '2.02502E+13' → Sample = 'S2'
AMI.csv 第 2 列 → 偵測到 '2.02502E+13' → Sample = 'S3'
```

### 4.2 時間戳搜尋

```python
for i, val in enumerate(row):
    val_s = str(val).strip().replace('.0', '')
    
    # 方法 1：檢查是否在對照表中
    if val_s in student_map:
        ts_val = val_s
        ts_col_idx = i
        break
    
    # 方法 2：檢查是否符合時間戳格式
    elif val_s.startswith('202') and len(val_s) >= 12 and val_s.isdigit():
        ts_val = val_s
        ts_col_idx = i
        break
```

**搜尋條件**：

| 條件 | 說明 | 範例 |
|------|------|------|
| `val_s in student_map` | 值已在對照表中 | `'20250219135600245'` ✅ |
| `startswith('202')` | 以 202 開頭 | `'20250219...'` ✅ |
| `len(val_s) >= 12` | 至少 12 位數 | 17 位 ✅ |
| `isdigit()` | 全為數字 | ✅ |

### 4.3 分數提取

```python
extracted_scores = row.iloc[ts_col_idx+1 : ts_col_idx+1+len(score_cols)].tolist()
```

**視覺化**：
```
row:  [col0] [col1] [col2=時間戳]  [col3] [col4] ... [col56]
                    ↑              ↑─────────────────────↑
              ts_col_idx=2        提取 54 個評分欄位
```

### 4.4 分數清理

```python
for col_name, score_val in zip(score_cols, extracted_scores):
    s_clean = str(score_val).replace('.0', '').strip()
    if s_clean.lower() == 'nan' or s_clean == '':
        s_clean = None
    entry[col_name] = s_clean
```

**清理規則**：

| 原始值 | 處理 | 結果 |
|--------|------|------|
| `'1.0'` | `.replace('.0', '')` | `'1'` |
| `'nan'` | `== 'nan'` | `None` |
| `''` | `== ''` | `None` |
| `'2'` | 保持不變 | `'2'` |

---

## 📌 5. Process Supervisor Data（行 153-171）

```python
# 從 AI 資料推斷每個學生的案例類型
s_code_to_case = {}
for s in df_ami_clean['Sample'].unique():
    s_code_to_case[s] = 'AMI'
for s in df_flu_clean['Sample'].unique():
    s_code_to_case[s] = 'Influenza'

# 提取學生代號和評分者名稱
df_sup_processed['Sample'] = df_sup_processed["Student's file (e.g. S1)"]
df_sup_processed['Rater'] = df_sup_processed["Supervisor's Name (Grader)"]

# 推斷案例類型
def resolve_case(row):
    s = row['Sample']
    return s_code_to_case.get(s, 'Unknown')

df_sup_processed['Case Type'] = df_sup_processed.apply(resolve_case, axis=1)
```

---

## 📌 6. Consolidate（行 173-176）

```python
df_sup_final = df_sup_processed[['Sample', 'Rater', 'Case Type'] + score_cols]
final_df = pd.concat([df_sup_final, df_ami_clean, df_flu_clean], ignore_index=True)
```

### 合併來源

| 來源 | 內容 |
|------|------|
| `df_sup_final` | 人類評分者 (ruyi, YC) 的評分 |
| `df_ami_clean` | AI 評分 - AMI 案例 |
| `df_flu_clean` | AI 評分 - Influenza 案例 |

---

## 📌 7. Filter by Date（行 178-195）

```python
def is_date_valid(sample):
    ts = s_code_map.get(sample)
    if not ts:
        return False 
    
    if len(ts) >= 8:
        date_int = int(ts[:8])  # 取前 8 位作為日期
        return date_int > 20250218
    return False

final_df = final_df[final_df['Sample'].apply(is_date_valid)]
```

### 說明

排除 2025/02/18 之前的測試資料，只保留正式測試期間的資料。

**日期提取邏輯**：
```
時間戳: '20250219135600245'
         ^^^^^^^^
         YYYYMMDD = 20250219 > 20250218 → 保留
```

---

## 📌 8. Sort Data（行 197-222）

```python
def extract_sample_id(s):
    if isinstance(s, str) and s.startswith('S'):
        return int(s[1:])  # 'S10' → 10
    return 999999

rater_order = {'PatienZ': 0, 'ruyi': 1, 'Ruyi': 1, 'YC': 2}

final_df['Sample_Sort_ID'] = final_df['Sample'].apply(extract_sample_id)
final_df['Rater_Sort_ID'] = final_df['Rater'].map(lambda x: rater_order.get(x, 99))

final_df = final_df.sort_values(by=['Sample_Sort_ID', 'Rater_Sort_ID'])
final_df = final_df.drop(columns=['Sample_Sort_ID', 'Rater_Sort_ID'])

final_df.to_csv('PatienZ_Analysis_Consolidated.csv', index=False, encoding='utf-8-sig')
```

### 排序規則

| 優先級 | 欄位 | 順序 |
|--------|------|------|
| 1 | Sample | S4 → S5 → S6 → ... (數字順序) |
| 2 | Rater | PatienZ → ruyi → YC |

### 輸出範例

| Sample | Rater | Case Type | 1.醫生有先請... | ... |
|--------|-------|-----------|-----------------|-----|
| S4 | PatienZ | AMI | 1 | ... |
| S4 | ruyi | AMI | 1 | ... |
| S4 | YC | AMI | 1 | ... |
| S5 | PatienZ | AMI | 2 | ... |
| S5 | ruyi | AMI | 2 | ... |
| ... | ... | ... | ... | ... |

---

## 🔄 完整流程圖

```
┌─────────────────────────────────────────────────────────────────────┐
│ 輸入檔案：                                                          │
│   • PatientZ_alpha_test_log/*.txt (學生代號對照)                    │
│   • PatienZ Supervisor Grading System.csv (人類評分)                │
│   • AMI.csv (AI 評分 - 心肌梗塞)                                    │
│   • influenza.csv (AI 評分 - 流感)                                  │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 處理步驟：                                                          │
│   1. 建立時間戳 ↔ S_code 對照表                                     │
│   2. 讀取人類評分資料，識別 54 個評分欄位                            │
│   3. 讀取 AI 評分資料，修復損壞時間戳                                │
│   4. 合併三個資料來源                                               │
│   5. 篩選 > 20250218 的資料                                         │
│   6. 依 Sample ID → Rater 排序                                      │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 輸出檔案：                                                          │
│   • PatienZ_Analysis_Consolidated.csv                               │
│     (約 64 rows: 21 學生 × 3 評分者)                                │
│     (57 columns: Sample, Rater, Case Type + 54 評分項目)            │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ 執行方式

```bash
cd C:\Users\USER\Desktop\PatienZ_Kappa_analysis
python data_processing.py
```

**前置條件**：
- 需安裝 `pandas`
- 需有以下檔案：
  - `PatientZ_alpha_test_log/` 資料夾（含 S*.txt 檔案）
  - `PatienZ Supervisor Grading System (回覆) - 表單回應 1.csv`
  - `AMI.csv`
  - `influenza.csv`

---

## 📚 輸出檔案結構

### PatienZ_Analysis_Consolidated.csv

| 欄位 | 說明 | 範例 |
|------|------|------|
| Sample | 學生代號 | S4, S5, ... S30 |
| Rater | 評分者 | PatienZ, ruyi, YC |
| Case Type | 案例類型 | AMI, Influenza |
| 1.醫生有先請病人陳述病程 | 評分項目 1 | 1, 2, ... |
| ... | ... | ... |
| 7.醫生提出的每一個處置都有助於... | 評分項目 54 | 1, 2, ... |
