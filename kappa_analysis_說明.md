# 📊 kappa_analysis.py 程式碼解析

這個程式的目的是計算 **Quadratic Weighted Kappa (QWK)**，評估 AI 與人類評分者之間的一致性。

---

## 🏗️ 整體架構

```
┌─────────────────────────────────────────────────────────────┐
│  1. 載入資料        讀取 PatienZ_Analysis_Consolidated.csv   │
├─────────────────────────────────────────────────────────────┤
│  2. 預處理          標準化評分者名稱、去除重複資料            │
├─────────────────────────────────────────────────────────────┤
│  3. 題目分類        從 data_processing 導入分類函數          │
├─────────────────────────────────────────────────────────────┤
│  4. 對齊資料        確保比較的是相同學生的評分                │
├─────────────────────────────────────────────────────────────┤
│  5. 計算 Kappa      四種層級分析                             │
│    A. Global Kappa (整體)                                   │
│    B. Stratified Kappa (AMI/Influenza)                      │
│    C. Category Kappa (五大類別，合併計算法)                  │
│    D. Item-wise Kappa (逐題)                                │
├─────────────────────────────────────────────────────────────┤
│  6. 輸出報告        三個 CSV 檔案                            │
│    - Kappa_Summary_Report.csv                               │
│    - Kappa_Category_Report.csv (新增)                       │
│    - Kappa_Item_Detail.csv                                  │
└─────────────────────────────────────────────────────────────┘
```

---

## 📌 模組導入

```python
from data_processing import classify_item, get_category_items, CATEGORY_ORDER
```

程式從 `data_processing.py` 導入題目分類函數，實現程式碼重用。

## 📌 核心函數：`calculate_qwk`（行 6-33）

```python
def calculate_qwk(y1, y2):
    """計算 Quadratic Weighted Kappa"""
    
    # 建立暫存 DataFrame 對齊兩組評分
    data = pd.DataFrame({'r1': y1, 'r2': y2})
    
    # 移除任一方為 NaN 的配對
    data = data.dropna()
    
    if data.empty or len(data) < 2:
        return np.nan  # 資料不足
    
    # 轉換為整數（評分為離散值）
    r1_clean = data['r1'].astype(float).astype(int)
    r2_clean = data['r2'].astype(float).astype(int)
    
    # 使用 sklearn 計算 Quadratic Weighted Kappa
    return cohen_kappa_score(r1_clean, r2_clean, weights='quadratic')
```

### Quadratic Weighted Kappa 特性

| 特性 | 說明 |
|------|------|
| 適用場景 | 序數型資料（如 1-5 分評分） |
| 權重方式 | 評分差距越大，懲罰越重（平方關係） |
| 範圍 | -1 到 1，1 = 完全一致，0 = 隨機一致 |

### Kappa 值解讀標準

| Kappa 範圍 | 一致性等級 |
|------------|------------|
| > 0.8 | 近乎完美 (Almost Perfect) |
| 0.6 - 0.8 | 實質一致 (Substantial) |
| 0.4 - 0.6 | 中等一致 (Moderate) |
| 0.2 - 0.4 | 輕度一致 (Fair) |
| < 0.2 | 輕微一致 (Slight) |

---

## 📌 預處理（行 47-65）

```python
# 標準化評分者名稱（統一大小寫）
df['Rater'] = df['Rater'].str.lower()
name_map = {'patienz': 'PatienZ', 'ruyi': 'ruyi', 'yc': 'YC'}
df['Rater'] = df['Rater'].map(name_map)

# 去除重複（同一學生被同一評分者評多次時，保留最後一筆）
df = df.drop_duplicates(subset=['Sample', 'Rater'], keep='last')

# 識別評分欄位（排除 Sample, Rater, Case Type）
meta_cols = ['Sample', 'Rater', 'Case Type']
score_cols = [c for c in df.columns if c not in meta_cols]  # 54 個評分項目
```

### 預處理目的

1. **統一名稱格式**：避免 `ruyi` vs `Ruyi` 被視為不同評分者
2. **去除重複**：確保每位學生只有一筆評分
3. **分離元資料與評分**：方便後續計算

---

## 📌 資料對齊函數（行 75-91）

```python
def get_aligned_scores(r1, r2, filter_case=None):
    """取得兩位評分者對齊的資料"""
    
    # 分別篩選兩位評分者的資料
    df1 = df[df['Rater'] == r1].set_index('Sample')
    df2 = df[df['Rater'] == r2].set_index('Sample')
    
    # 可選：依案例類型篩選
    if filter_case:
        df1 = df1[df1['Case Type'] == filter_case]
        df2 = df2[df2['Case Type'] == filter_case]
    
    # 取得兩者共同評過的學生（Inner Join）
    common_samples = df1.index.intersection(df2.index)
    
    return df1.loc[common_samples], df2.loc[common_samples]
```

### 對齊邏輯視覺化

```
PatienZ 評過: [S4, S5, S6, S7, S8, ...]
ruyi 評過:    [S4, S5, S6, S7, S8, ...]
                ↓ intersection
共同學生:      [S4, S5, S6, S7, S8, ...]  ← 只比較這些
```

### 為什麼需要對齊？

- 兩位評分者可能評過不同的學生
- 只有同時被兩人評過的學生才能比較一致性
- 使用 `intersection` 取交集確保公平比較

---

## 📌 四種 Kappa 計算層級

### A. Global Kappa（整體一致性）

```python
# 將所有評分攤平成一維陣列
all_scores_1 = d1[score_cols].values.flatten()  # 20 學生 × 54 題 = 1080 個評分
all_scores_2 = d2[score_cols].values.flatten()

g_kappa = calculate_qwk(all_scores_1, all_scores_2)
```

**用途**：評估整體評分一致性，樣本量最大，統計最穩定

### B. Stratified Kappa（分層一致性）

```python
for case_type in ['AMI', 'Influenza']:
    d1_c, d2_c = get_aligned_scores(r1, r2, filter_case=case_type)
    c_scores_1 = d1_c[score_cols].values.flatten()
    c_scores_2 = d2_c[score_cols].values.flatten()
    c_kappa = calculate_qwk(c_scores_1, c_scores_2)
```

**用途**：檢視 AI 在不同病例類型的表現差異

### C. Category Kappa（類別層級一致性）⭐ 新增

```python
from data_processing import classify_item, get_category_items, CATEGORY_ORDER

# 取得各類別包含的題目
category_items = get_category_items(score_cols)

# 對每個類別計算 Kappa（合併計算法）
for cat in CATEGORY_ORDER:
    items = category_items.get(cat, [])
    if items:
        cat_scores_1 = d1[items].values.flatten()  # 合併該類別所有評分
        cat_scores_2 = d2[items].values.flatten()
        cat_kappa = calculate_qwk(cat_scores_1, cat_scores_2)
```

**用途**：評估 AI 在五大評分面向的表現

**五大類別**：
| 類別 | 題目範例 | 題數 |
|------|----------|------|
| Part 1: 現在病史 | 發燒、咳嗽、胸痛... | 12 題 |
| Part 2: 過去病史 | 藥物過敏、過去疾病... | 9 題 |
| Part 3: 溝通與關懷 | 同理心、開場... | 18 題 |
| Part 4: 診斷 | 診斷 1-8 | 8 題 |
| Part 5: 處置 | 處置 1-7 | 7 題 |

**為什麼使用「合併計算法」而非「平均法」？**

```
❌ 平均法：先算每題 Kappa，再平均
   問題：樣本量小 (N=20)，容易受 Kappa Paradox 影響

✅ 合併法：先合併該類別所有評分，再算一個 Kappa
   優點：樣本量大 (N=240~360)，統計更穩定
```

### D. Item-wise Kappa（逐題一致性）

```python
for col in score_cols:  # 54 個題目
    col_scores_1 = d1[col].values  # 20 個評分
    col_scores_2 = d2[col].values
    i_kappa = calculate_qwk(col_scores_1, col_scores_2)
    
    # 新增：記錄該題所屬類別
    category = classify_item(col)
```

**用途**：識別 AI 的強項與弱項題目

**更新**：現在 `Kappa_Item_Detail.csv` 會包含 `Category` 欄位，方便按類別篩選分析

---

## 📌 評分者配對（行 67-73）

```python
pairs = [
    ('PatienZ', 'ruyi'),   # AI vs 人類評分者 1
    ('PatienZ', 'YC'),     # AI vs 人類評分者 2
    ('ruyi', 'YC')         # 人類 vs 人類（黃金標準）
]
```

### 配對意義

| 配對 | 意義 |
|------|------|
| PatienZ vs ruyi | AI 與人類專家 1 的一致性 |
| PatienZ vs YC | AI 與人類專家 2 的一致性 |
| ruyi vs YC | **黃金標準**：人類專家之間的一致性上限 |

---

## 📌 輸出報告

### Kappa_Summary_Report.csv

| 欄位 | 說明 |
|------|------|
| Pair | 評分者配對名稱 |
| Scope | 計算範圍（Global / AMI / Influenza） |
| Kappa | Quadratic Weighted Kappa 值 |
| N_Samples | 樣本數量 |

### Kappa_Category_Report.csv ⭐ 新增

| 欄位 | 說明 |
|------|------|
| Pair | 評分者配對名稱 |
| Category | 題目類別（Part 1-5） |
| Kappa_Merged | 合併計算法的 Kappa 值 |
| N_Samples | 配對數量 |

### Kappa_Item_Detail.csv

| 欄位 | 說明 |
|------|------|
| Pair | 評分者配對名稱 |
| Item | 評分項目（題目）名稱 |
| **Category** | **該題所屬類別** ⭐ 新增 |
| Kappa | 該題的 Kappa 值 |
| N_Samples | 樣本數量 |

---

## 🔄 完整流程圖

```
┌─────────────────────────────────────────────────────────────────┐
│ 輸入：PatienZ_Analysis_Consolidated.csv                         │
│       (64 rows: 約 21 學生 × 3 評分者)                          │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ 配對比較：                                                       │
│   • PatienZ vs ruyi  (AI vs 人類 1)                             │
│   • PatienZ vs YC    (AI vs 人類 2)                             │
│   • ruyi vs YC       (人類 vs 人類 = 黃金標準)                   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ 題目分類（從 data_processing 導入）：                            │
│   Part 1: 現在病史 (12)  │  Part 4: 診斷 (8)                    │
│   Part 2: 過去病史 (9)   │  Part 5: 處置 (7)                    │
│   Part 3: 溝通與關懷 (18)│                                       │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ 計算 Kappa（四種層級）：                                         │
│   A. Global：所有評分合併計算 → 1 個值                           │
│   B. Stratified：AMI / Influenza 分開 → 2 個值                  │
│   C. Category：五大類別合併計算 → 5 個值 ⭐                       │
│   D. Item-wise：54 題各自計算 → 54 個值                          │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ 輸出：                                                           │
│   • Kappa_Summary_Report.csv   (9 rows: 3 配對 × 3 層級)        │
│   • Kappa_Category_Report.csv  (15 rows: 3 配對 × 5 類別) ⭐     │
│   • Kappa_Item_Detail.csv      (162 rows: 3 配對 × 54 題)       │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📚 相關知識

### 什麼是 Quadratic Weighted Kappa？

Quadratic Weighted Kappa (QWK) 是一種評估兩位評分者一致性的統計指標，特別適用於**序數型資料**（如 1-5 分的評分量表）。

**公式概念**：
- 考慮「機率一致性」（Po）與「隨機一致性」（Pe）
- Kappa = (Po - Pe) / (1 - Pe)
- Quadratic 權重使得評分差距越大，懲罰越重

### 為什麼選擇 Quadratic 權重？

| 權重類型 | 特性 | 適用場景 |
|----------|------|----------|
| None | 只看完全一致 | 類別型資料 |
| Linear | 線性懲罰 | 差距重要性相等 |
| **Quadratic** | 平方懲罰 | 大差距比小差距嚴重得多 |

對於醫學評分，評 1 分 vs 5 分的差異應該比 3 分 vs 4 分嚴重得多，所以使用 Quadratic 權重。

---

## 🛠️ 執行方式

```bash
cd C:\Users\USER\Desktop\PatienZ_Kappa_analysis
python kappa_analysis.py
```

**前置條件**：
- 需先執行 `data_processing.py` 產生 `PatienZ_Analysis_Consolidated.csv`
- 需安裝 `pandas`, `numpy`, `scikit-learn`
