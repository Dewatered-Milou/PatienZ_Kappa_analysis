# 📈 Kappa_visualized_report.ipynb 程式碼解析

這個 Jupyter Notebook 是 **純視覺化報告**，負責將 `kappa_analysis.py` 產生的 Kappa 分析結果繪製成圖表。

---

## 🏗️ 整體架構

```
┌─────────────────────────────────────────────────────────────┐
│  前置條件（需先執行）                                         │
│    1. data_processing.py → PatienZ_Analysis_Consolidated.csv │
│    2. kappa_analysis.py  → 三個 Kappa 報告 CSV              │
├─────────────────────────────────────────────────────────────┤
│  Cell 1: 資料載入                                            │
│    讀取三個 CSV 報告，定義常數                               │
├─────────────────────────────────────────────────────────────┤
│  Cell 2: 圖表 1 - 整體一致性比較                             │
├─────────────────────────────────────────────────────────────┤
│  Cell 3: 圖表 2 - 分層一致性分析 (AMI vs Influenza)         │
├─────────────────────────────────────────────────────────────┤
│  Cell 4: 圖表 3 - 評分項目一致性分佈                         │
├─────────────────────────────────────────────────────────────┤
│  Cell 5: 圖表 4 - AI 最強/最弱項目                          │
├─────────────────────────────────────────────────────────────┤
│  Cell 6: 圖表 5 - 合併法 vs 平均法 比較                     │
├─────────────────────────────────────────────────────────────┤
│  Cell 7: 圖表 6 - 五大類別 Kappa 熱力圖                     │
└─────────────────────────────────────────────────────────────┘
```

---

## 📌 Cell 1：資料載入與環境設置

```python
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import os

# 設定中文字型
plt.rcParams['font.sans-serif'] = ['Microsoft JhengHei'] 
plt.rcParams['axes.unicode_minus'] = False 

# 讀取三個報告
df_summary = pd.read_csv('Kappa_Summary_Report.csv')    # 整體/分層 Kappa
df_category = pd.read_csv('Kappa_Category_Report.csv')  # 類別層級 Kappa
df_items = pd.read_csv('Kappa_Item_Detail.csv')         # 逐題 Kappa

# 預定義常數
CATEGORY_ORDER = ['Part 1: 現在病史', 'Part 2: 過去病史', 
                  'Part 3: 溝通與關懷', 'Part 4: 診斷', 'Part 5: 處置']
PAIR_ORDER = ['PatienZ vs ruyi', 'PatienZ vs YC', 'ruyi vs YC']
```

### 輸入檔案說明

| 檔案 | 內容 | 列數 |
|------|------|------|
| `Kappa_Summary_Report.csv` | Global/AMI/Influenza 三層級 | 9 rows |
| `Kappa_Category_Report.csv` | 五大類別的合併法 Kappa | 15 rows |
| `Kappa_Item_Detail.csv` | 54 題 × 3 配對的逐題 Kappa | 162 rows |

---

## 📌 Cell 2：圖表 1 - 整體一致性比較

```python
# 篩選 Global (All Cases) 資料
global_data = df_summary[df_summary['Scope'] == 'Global (All Cases)']

# 繪製長條圖
ax = sns.barplot(data=global_data, x='Pair', y='Kappa', hue='Pair',
    palette={'PatienZ vs ruyi': '#3498db',   # 藍
             'PatienZ vs YC': '#e67e22',      # 橙
             'ruyi vs YC': '#2ecc71'})        # 綠

# 門檻線
plt.axhline(0.6, color='gray', linestyle='--')  # 及格
plt.axhline(0.8, color='green', linestyle=':')  # 優秀
```

### 圖表解讀

| 元素 | 意義 |
|------|------|
| 藍色/橙色長條 | AI 與人類專家的一致性 |
| 綠色長條 | 人類 vs 人類 = **黃金標準** |
| 灰色虛線 (0.6) | 「實質一致」門檻 |
| 綠色點線 (0.8) | 「近乎完美」門檻 |

**意義**：若 AI 長條接近綠色長條，代表 AI 已達人類專家水準。

---

## 📌 Cell 3：圖表 2 - 分層一致性分析

```python
# 篩選非 Global 的資料（即 AMI / Influenza）
stratified_data = df_summary[df_summary['Scope'] != 'Global (All Cases)']

# 繪製分組長條圖
sns.barplot(data=stratified_data, x='Pair', y='Kappa', hue='Case Type')
```

### 圖表解讀

| 對比 | 意義 |
|------|------|
| AMI 高、Influenza 低 | AI 對心肌梗塞案例評分較準 |
| AMI 低、Influenza 高 | AI 對流感案例評分較準 |
| 兩者差距大 | AI 受病例類型影響顯著 |

**用途**：判斷是否需針對特定疾病類型加強訓練資料。

---

## 📌 Cell 4：圖表 3 - 評分項目一致性分佈

```python
# 小提琴圖 + 抖動散佈圖
sns.violinplot(data=df_items, x='Pair', y='Kappa', inner=None, alpha=0.3)
sns.stripplot(data=df_items, x='Pair', y='Kappa', color='black', alpha=0.3)

plt.axhline(0.6, color='r', linestyle='--')  # 及格線
```

### 圖表解讀

| 形狀 | 意義 |
|------|------|
| 上寬下窄 | 大多數題目 Kappa 高，表現良好 |
| 下寬上窄 | 大多數題目 Kappa 低，表現不佳 |
| 黑點集中 | 題目間一致性差異小 |
| 黑點分散 | 題目間一致性差異大 |

**用途**：快速了解整體分佈，識別是否有極端值。

---

## 📌 Cell 5：圖表 4 - AI 最強/最弱項目

```python
# 篩選 AI vs ruyi 配對
ai_perf = df_items[df_items['Pair'] == 'PatienZ vs ruyi'].sort_values('Kappa')

# 取前 5 強 + 後 5 弱
top_5 = ai_perf.tail(5)     # 最高分
bottom_5 = ai_perf.head(5)  # 最低分

# 顏色編碼
# 綠色：Kappa >= 0.6（強項）
# 紅色：Kappa < 0.6（弱項）
# 灰色：NaN（無變異，無法計算）
```

### 圖表解讀

| 顏色 | 意義 | 典型題目類型 |
|------|------|--------------|
| 🟢 綠色 | AI 強項 | 客觀事實題（過敏史、病史） |
| 🔴 紅色 | AI 弱項 | 主觀判斷題（同理心、語氣） |
| ⚪ 灰色 | 無法計算 | 所有人給分相同 |

**用途**：明確指出 AI 需優先改進的評分項目。

---

## 📌 Cell 6：圖表 5 - 合併法 vs 平均法比較

```python
# 合併法：從 Kappa_Category_Report.csv 讀取
pivot_merged = df_category.pivot(index='Pair', columns='Category', values='Kappa')

# 平均法：從 Kappa_Item_Detail.csv 計算
category_means_old = df_items.groupby(['Pair', 'Category'])['Kappa'].mean().unstack()

# 左右並排繪製
fig, axes = plt.subplots(1, 2, figsize=(16, 6))
```

### 兩種方法比較

| 方法 | 計算邏輯 | 樣本量 | 穩定性 |
|------|----------|--------|--------|
| **合併法** | 先 flatten 該類別所有評分，再算 Kappa | ~200-360 | ✅ 高 |
| **平均法** | 先算每題 Kappa，再平均 | 20 | ❌ 低 |

### 為什麼合併法更好？

1. **樣本量增加**：從 20 個變成數百個評分對
2. **避免 Kappa Paradox**：小樣本 + 低變異 → Kappa 異常低
3. **與 Global Kappa 邏輯一致**：都是先合併再計算

---

## 📌 Cell 7：圖表 6 - 五大類別 Kappa 熱力圖

```python
# 使用合併法的 Pivot 表格
ax = sns.heatmap(
    pivot_merged, 
    annot=True,           # 顯示數值
    fmt='.3f',            # 三位小數
    cmap='RdYlGn',        # 紅黃綠色階
    center=0.5,           # 色階中心
    vmin=0, vmax=1.0      # 色階範圍
)
```

### 圖表解讀

| 顏色 | Kappa 值 | 一致性等級 |
|------|----------|------------|
| 🟢 深綠 | > 0.8 | 近乎完美 |
| 🟡 黃綠 | 0.6-0.8 | 實質一致 |
| 🟡 淺黃 | 0.4-0.6 | 中等一致 |
| 🟠 橙色 | 0.2-0.4 | 輕度一致 |
| 🔴 紅色 | < 0.2 | 輕微一致 |

### 附加輸出

程式會在圖表下方印出：

1. **各類別評分對數量**：確認樣本量足夠
2. **Kappa 等級解讀表**：方便對照
3. **AI 表現摘要**：與黃金標準的達成率

---

## 🔄 執行流程圖

```
┌──────────────────────────────────────────────────────────────┐
│ 步驟 1：執行前置腳本                                          │
│   $ python data_processing.py                                │
│   $ python kappa_analysis.py                                 │
└──────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────┐
│ 步驟 2：開啟 Notebook                                         │
│   VS Code → Kappa_visualized_report.ipynb                    │
└──────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────┐
│ 步驟 3：執行所有 Cells                                        │
│   Ctrl+Alt+Enter (Run All)                                   │
└──────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────┐
│ 輸出：6 張圖表 + 統計摘要                                     │
│   • 圖表 1：整體一致性長條圖                                  │
│   • 圖表 2：AMI vs Influenza 分層比較                        │
│   • 圖表 3：逐題 Kappa 小提琴圖                              │
│   • 圖表 4：AI 最強/最弱項目                                 │
│   • 圖表 5：合併法 vs 平均法對比                             │
│   • 圖表 6：五大類別 Kappa 熱力圖                            │
└──────────────────────────────────────────────────────────────┘
```

---

## 📚 相關知識

### Seaborn 繪圖函數速查

| 函數 | 用途 | 本 Notebook 使用 |
|------|------|------------------|
| `barplot()` | 類別長條圖 | 圖表 1, 2, 4, 5 |
| `violinplot()` | 小提琴圖（分佈密度） | 圖表 3 |
| `stripplot()` | 抖動散佈圖 | 圖表 3 |
| `heatmap()` | 熱力圖 | 圖表 6 |

### Matplotlib 常用設定

```python
# 中文字型（Windows）
plt.rcParams['font.sans-serif'] = ['Microsoft JhengHei']

# 負號顯示
plt.rcParams['axes.unicode_minus'] = False

# 門檻線
plt.axhline(y=0.6, color='r', linestyle='--')  # 水平線
plt.axvline(x=0.6, color='r', linestyle='--')  # 垂直線

# 標註數值
ax.bar_label(container, fmt='%.2f', padding=3)
```

---

## 🛠️ 常見問題

### Q1: 為什麼有些題目的 Kappa 顯示 NaN？

**原因**：當所有評分者對該題給出完全相同的分數時，沒有變異性，Kappa 無法計算。

**解決**：在圖表 4 中會以灰色標示 "N/A (無變異)"。

### Q2: 為什麼合併法的 Kappa 比平均法高很多？

**原因**：
1. 平均法受 **Kappa Paradox** 影響（小樣本 + 高一致性 → 低 Kappa）
2. 合併法樣本量大（數百個 vs 20 個），統計更穩定

### Q3: 如何判斷 AI 是否達標？

**標準**：
- 若 AI 的 Kappa ≥ 0.6，且達成率（AI / 黃金標準）≥ 80%，可認為達標
- 圖表 6 的附加輸出會自動計算並以 ✅/⚠️/❌ 標示

---

## 📁 檔案依賴關係

```
data_processing.py
       ↓ 產生
PatienZ_Analysis_Consolidated.csv
       ↓ 被讀取
kappa_analysis.py
       ↓ 產生
┌──────────────────────────────┐
│ Kappa_Summary_Report.csv     │
│ Kappa_Category_Report.csv    │
│ Kappa_Item_Detail.csv        │
└──────────────────────────────┘
       ↓ 被讀取
Kappa_visualized_report.ipynb
       ↓ 產生
【6 張視覺化圖表】
```
