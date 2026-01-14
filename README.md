# PatienZ Kappa Analysis

## 📋 專案簡介

本專案旨在評估 **AI 評分系統 (PatienZ)** 與**人類專家評分**之間的一致性，使用 **Quadratic Weighted Kappa (QWK)** 作為主要統計指標。

## 🎯 研究目的

- 驗證 AI 評分系統的可靠性
- 識別 AI 的強項與弱項評分類別
- 為 AI 模型優化提供依據

## 📊 主要發現

| 指標 | 數值 | 說明 |
|------|------|------|
| Global Kappa (AI vs Human) | **0.59 - 0.67** | 中等至實質一致 |
| 人類專家間 Kappa | **0.87** | 近乎完美一致（黃金標準） |
| AI 最強類別 | Part 2 過去病史、Part 4 診斷 | κ > 0.6 |
| AI 最弱類別 | Part 5 處置 | κ = 0.37 |

## 📁 專案結構

```
PatienZ_Kappa_analysis/
├── code/                    # Python 腳本
│   ├── data_processing.py   # 資料整合與前處理
│   └── kappa_analysis.py    # Kappa 計算與分析
├── data/                    # 原始資料
├── result/                  # 分析結果
│   ├── raw_result/          # CSV 報告
│   ├── Kappa_visualized_report.ipynb  # 視覺化報告
│   └── Kappa_result_interpretation.md # 結果詮釋
└── 說明文件/                 # 程式碼說明文件
```

## 🚀 使用方式

```bash
# 1. 執行資料處理
python code/data_processing.py

# 2. 執行 Kappa 分析
python code/kappa_analysis.py

# 3. 開啟視覺化報告
# 執行 result/Kappa_visualized_report.ipynb
```

## 📦 依賴套件

- Python 3.x
- pandas
- numpy
- scikit-learn
- matplotlib
- seaborn

## 📈 五大評分類別

| 類別 | 題數 | AI 表現 |
|------|------|---------|
| Part 1: 現在病史 | 12 | ⚠️ 中等 |
| Part 2: 過去病史 | 9 | ✅ 良好 |
| Part 3: 溝通與關懷 | 18 | ⚠️ 中等 |
| Part 4: 診斷 | 8 | ✅ 良好 |
| Part 5: 處置 | 7 | ❌ 需改進 |

## 📄 授權

MIT License
