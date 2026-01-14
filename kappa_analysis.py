import pandas as pd
import numpy as np
from sklearn.metrics import cohen_kappa_score
import os

# 從 data_processing 導入分類函數
from data_processing import classify_item, get_category_items, CATEGORY_ORDER

def calculate_qwk(y1, y2):
    """
    Calculates Quadratic Weighted Kappa.
    Handles NaNs by dropping pairs where either value is missing.
    Ensures integer types for sklearn.
    """
    # Create a temporary dataframe to align and clean
    data = pd.DataFrame({'r1': y1, 'r2': y2})
    
    # Drop rows where either rater is NaN
    data = data.dropna()
    
    if data.empty:
        return np.nan
        
    if len(data) < 2:
        # Not enough data for statistics
        return np.nan

    # Ensure integer type for ordinal classification
    try:
        r1_clean = data['r1'].astype(float).astype(int)
        r2_clean = data['r2'].astype(float).astype(int)
    except ValueError:
        # Handle cases with non-numeric strings
        return np.nan

    return cohen_kappa_score(r1_clean, r2_clean, weights='quadratic')


def get_aligned_scores(df, r1, r2, filter_case=None):
    """
    取得兩位評分者對齊的資料。
    
    Args:
        df: 資料 DataFrame
        r1: 評分者 1 名稱
        r2: 評分者 2 名稱
        filter_case: 可選，篩選特定案例類型 (如 'AMI')
    
    Returns:
        tuple: (d1, d2) 對齊後的兩個 DataFrame，若無共同樣本則返回 (None, None)
    """
    df1 = df[df['Rater'] == r1].set_index('Sample')
    df2 = df[df['Rater'] == r2].set_index('Sample')
    
    if filter_case:
        df1 = df1[df1['Case Type'] == filter_case]
        df2 = df2[df2['Case Type'] == filter_case]
        
    common_samples = df1.index.intersection(df2.index)
    
    if len(common_samples) == 0:
        return None, None
        
    return df1.loc[common_samples], df2.loc[common_samples]


def main():
    print("=" * 70)
    print("Starting Kappa Analysis")
    print("=" * 70)
    
    # 1. Load Data
    input_file = 'PatienZ_Analysis_Consolidated.csv'
    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found.")
        return

    df = pd.read_csv(input_file)
    print(f"Loaded {len(df)} rows.")

    # 2. Preprocess
    df['Rater'] = df['Rater'].str.lower().replace({'ruyi': 'ruyi', 'patienz': 'patienz', 'yc': 'yc'})
    name_map = {'patienz': 'PatienZ', 'ruyi': 'ruyi', 'yc': 'YC'}
    df['Rater'] = df['Rater'].map(name_map).fillna(df['Rater'])
    df = df.drop_duplicates(subset=['Sample', 'Rater'], keep='last')
    print(f"Rows after de-duplication: {len(df)}")

    # Identify Metadata and Score columns
    meta_cols = ['Sample', 'Rater', 'Case Type']
    score_cols = [c for c in df.columns if c not in meta_cols]
    print(f"Identified {len(score_cols)} score items.")

    # 取得類別分類
    category_items = get_category_items(score_cols)
    print(f"\n📊 題目分類結果：")
    for cat in CATEGORY_ORDER:
        items = category_items.get(cat, [])
        print(f"  {cat}: {len(items)} 題")

    # 3. Define Pairs
    pairs = [
        ('PatienZ', 'ruyi'),
        ('PatienZ', 'YC'),
        ('ruyi', 'YC')
    ]

    # --- Analysis Storage ---
    global_results = []
    item_results = []
    category_results = []  # 新增：類別層級結果

    # 4. Execute Analysis
    for r1, r2 in pairs:
        pair_name = f"{r1} vs {r2}"
        print(f"\n{'='*50}")
        print(f"Analyzing Pair: {pair_name}")
        print(f"{'='*50}")
        
        d1, d2 = get_aligned_scores(df, r1, r2)
        if d1 is None:
            continue
            
        # --- A. Global Kappa (Across all items, all samples) ---
        all_scores_1 = d1[score_cols].values.flatten()
        all_scores_2 = d2[score_cols].values.flatten()
        
        g_kappa = calculate_qwk(all_scores_1, all_scores_2)
        print(f"  Global Kappa: {g_kappa:.4f}")
        global_results.append({
            'Pair': pair_name,
            'Scope': 'Global (All Cases)',
            'Kappa': g_kappa,
            'N_Samples': len(d1)
        })

        # --- B. Stratified by Case Type ---
        for case_type in ['AMI', 'Influenza']:
            d1_c, d2_c = get_aligned_scores(df, r1, r2, filter_case=case_type)
            if d1_c is not None:
                c_scores_1 = d1_c[score_cols].values.flatten()
                c_scores_2 = d2_c[score_cols].values.flatten()
                c_kappa = calculate_qwk(c_scores_1, c_scores_2)
                global_results.append({
                    'Pair': pair_name,
                    'Scope': f'Global ({case_type})',
                    'Kappa': c_kappa,
                    'N_Samples': len(d1_c)
                })
        
        # --- C. Category-level Kappa (合併計算法) ---
        print(f"\n  📊 類別層級 Kappa (合併計算法):")
        for cat in CATEGORY_ORDER:
            items = category_items.get(cat, [])
            if not items:
                continue
            
            # 將該類別所有題目的分數 flatten 成一個長陣列
            cat_scores_1 = d1[items].values.flatten()
            cat_scores_2 = d2[items].values.flatten()
            
            cat_kappa = calculate_qwk(cat_scores_1, cat_scores_2)
            n_pairs = len(pd.DataFrame({'r1': cat_scores_1, 'r2': cat_scores_2}).dropna())
            
            print(f"    {cat}: {cat_kappa:.3f} (N={n_pairs})")
            
            category_results.append({
                'Pair': pair_name,
                'Category': cat,
                'Kappa': cat_kappa,
                'N_Items': len(items),
                'N_Rating_Pairs': n_pairs
            })
        
        # --- D. Item-wise Kappa ---
        for col in score_cols:
            col_scores_1 = d1[col].values
            col_scores_2 = d2[col].values
            
            i_kappa = calculate_qwk(col_scores_1, col_scores_2)
            item_results.append({
                'Pair': pair_name,
                'Item': col,
                'Category': classify_item(col),
                'Kappa': i_kappa,
                'N_Samples': len(d1)
            })

    # 5. Save Reports
    print(f"\n{'='*70}")
    print("Saving Reports...")
    print(f"{'='*70}")
    
    # 5.1 Global Summary Report
    df_global = pd.DataFrame(global_results)
    if not df_global.empty:
        df_global = df_global[['Pair', 'Scope', 'Kappa', 'N_Samples']]
        df_global.to_csv('Kappa_Summary_Report.csv', index=False, encoding='utf-8-sig')
        print(f"✅ Saved Kappa_Summary_Report.csv ({len(df_global)} rows)")

    # 5.2 Category-level Report (新增)
    df_category = pd.DataFrame(category_results)
    if not df_category.empty:
        df_category = df_category[['Pair', 'Category', 'Kappa', 'N_Items', 'N_Rating_Pairs']]
        df_category.to_csv('Kappa_Category_Report.csv', index=False, encoding='utf-8-sig')
        print(f"✅ Saved Kappa_Category_Report.csv ({len(df_category)} rows)")
        
        # 輸出 Pivot 表格
        pivot = df_category.pivot(index='Pair', columns='Category', values='Kappa')
        pivot = pivot[CATEGORY_ORDER]
        pivot = pivot.reindex(['PatienZ vs ruyi', 'PatienZ vs YC', 'ruyi vs YC'])
        print(f"\n📊 類別層級 Kappa 摘要 (合併計算法):")
        print(pivot.round(3).to_string())

    # 5.3 Item-wise Detail Report
    df_items = pd.DataFrame(item_results)
    if not df_items.empty:
        df_items = df_items.sort_values(by=['Pair', 'Kappa'], ascending=[True, False])
        df_items = df_items[['Pair', 'Item', 'Category', 'Kappa', 'N_Samples']]
        df_items.to_csv('Kappa_Item_Detail.csv', index=False, encoding='utf-8-sig')
        print(f"✅ Saved Kappa_Item_Detail.csv ({len(df_items)} rows)")

    print(f"\n{'='*70}")
    print("Analysis Complete!")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
