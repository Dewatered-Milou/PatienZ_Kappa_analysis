import pandas as pd
import os
import re

# ============================================================================
# 題目分類函數 (Item Classification)
# ============================================================================
# 將 54 個評分項目分類到五大類別：
#   Part 1: 現在病史 (12題)
#   Part 2: 過去病史 (9題)
#   Part 3: 溝通與關懷能力 (18題)
#   Part 4: 診斷 (8題)
#   Part 5: 處置 (7題)
# ============================================================================

def classify_item(item_name):
    """
    根據題目名稱精確分類到五大類別。
    
    Args:
        item_name: 評分項目名稱（字串）
    
    Returns:
        類別名稱字串，如 'Part 1: 現在病史'，若無法分類則返回 'Unknown'
    """
    
    # Part 5: 處置 (7題)
    part5_patterns = [
        '提出至少一個處置', '處置包含至少一項', '處置包含至少兩項',
        '處置包含所有', '處置中有至少一項有助於確認', '處置中有至少一項有助於排除',
        '每一個處置都有助於'
    ]
    for pattern in part5_patterns:
        if pattern in item_name:
            return 'Part 5: 處置'
    
    # Part 4: 診斷 (8題)
    part4_patterns = [
        '提出一個主診斷', '提出至少一個鑑別診斷', '主診斷與題目設定的正確診斷一致',
        '診斷（包含主診斷與鑑別診斷）與題目設定', '所有診斷與題目設定的所有診斷中有至少一個相同',
        '所有診斷與題目設定的所有診斷中有至少二個相同', '主診斷所影響的人體器官', '主診斷所影響的人體系統'
    ]
    for pattern in part4_patterns:
        if pattern in item_name:
            return 'Part 4: 診斷'
    
    # Part 3: 溝通與關懷能力 (18題)
    part3_patterns = [
        '自我介紹', '確認病患姓名', '告知看診目的', '開放式問句', '封閉式問句', '顧慮',
        '促進的詞句或動作鼓勵', '總結病患提到的資訊', '正確並完整的解釋目前病情',
        '確認病患理解病情', '適當安排處置，並解釋處置的原因', '確認病患知曉處置內容',
        '語氣與用詞展現同理心', '適時表達關心與支持', '注重病患的隱私',
        '病史詢問具組織性', '未詢問與病情不相關的問題', '未重複詢問相同的問題'
    ]
    for pattern in part3_patterns:
        if pattern in item_name:
            return 'Part 3: 溝通與關懷'
    
    # Part 2: 過去病史 (9題)
    part2_patterns = [
        '詢問病人的內科病史', '詢問病人的外科病史', '詢問病人的住院史', '詢問病人的用藥史',
        '詢問病人的過敏史', '詢問病人的家族病史', '詢問病人的相關社會史',
        '詢問病人生活中的風險因子', '深入追問，獲取更多相關資訊'
    ]
    for pattern in part2_patterns:
        if pattern in item_name:
            return 'Part 2: 過去病史'
    
    # Part 1: 現在病史 (12題)
    part1_patterns = [
        '請病人陳述病程', '詢問發生病狀的位置', '詢問病症的性質', '詢問病症的起始時間',
        '詢問病症的持續時間', '詢問病症的嚴重程度', '詢問發生病症的器官系統是否有相關合併症狀',
        '詢問是否有相關嚴重疾病的危險因子或特徵', '詢問是否有任何會加重病症的因素',
        '詢問是否有任何會緩解病症的因素', '詢問病人是否有伴隨全身性的症狀', '詢問之前是否有類似情形'
    ]
    for pattern in part1_patterns:
        if pattern in item_name:
            return 'Part 1: 現在病史'
    
    return 'Unknown'


def get_category_items(score_cols):
    """
    將評分欄位列表分類到五大類別。
    
    Args:
        score_cols: 評分欄位名稱列表
    
    Returns:
        dict: {類別名稱: [欄位名稱列表]}
    """
    category_items = {}
    for col in score_cols:
        cat = classify_item(col)
        if cat != 'Unknown':
            category_items.setdefault(cat, []).append(col)
    return category_items


def get_item_category_mapping(score_cols):
    """
    取得每個評分項目對應的類別。
    
    Args:
        score_cols: 評分欄位名稱列表
    
    Returns:
        dict: {欄位名稱: 類別名稱}
    """
    return {col: classify_item(col) for col in score_cols}


# 預定義的類別順序（用於報告輸出）
CATEGORY_ORDER = [
    'Part 1: 現在病史',
    'Part 2: 過去病史', 
    'Part 3: 溝通與關懷',
    'Part 4: 診斷',
    'Part 5: 處置'
]


def main():
    base_path = os.getcwd()
    print(f"Working in: {base_path}")

    log_folder = 'PatientZ_alpha_test_log'
    supervisor_file = 'PatienZ Supervisor Grading System (回覆) - 表單回應 1.csv'
    ami_file = 'AMI.csv'
    flu_file = 'influenza.csv'

    # --- 1. ID Mapping ---
    student_map = {} # Timestamp (string) -> S_code (e.g. 'S1')
    s_code_map = {}  # S_code -> Timestamp
    
    if os.path.exists(log_folder):
        for filename in os.listdir(log_folder):
            if filename.endswith('.txt'):
                name_body = filename.replace('.txt', '')
                parts = name_body.split('_')
                if len(parts) >= 2:
                    s_code = parts[0]
                    # Timestamp is the last part
                    timestamp = parts[-1]
                    student_map[timestamp] = s_code
                    s_code_map[s_code] = timestamp
        print(f"Mapped {len(student_map)} student timestamps.")
    else:
        print(f"Log folder missing: {log_folder}")

    # --- 2. Supervisor Data ---
    try:
        df_sup = pd.read_csv(supervisor_file, encoding='utf-8-sig')
    except UnicodeDecodeError:
        df_sup = pd.read_csv(supervisor_file, encoding='cp950')
    
    # Identify Score Columns
    # 評分欄位從索引 4 開始，到「評語」欄位之前結束
    # 共 54 個評分項目：
    # Part 1: 現在病史 (1-12), Part 2: 過去病史 (1-9), Part 3: 溝通與關懷能力 (1-18)
    # Part 4: 診斷 (1-8), Part 5: 處置 (1-7)
    score_cols = []
    start_index = 4
    for col in df_sup.columns[start_index:]:
        # Stop at feedback/comment columns (non-numeric response columns)
        # These columns contain text feedback, not scores
        # 使用更精確的匹配：只有當欄位以「學生」開頭且包含「評語」時才停止
        if "(評語)" in col or "您會建議" in col or "改進的地方" in col or "其他想對" in col:
            break
        score_cols.append(col)
    
    print(f"Identified {len(score_cols)} score columns from supervisor file.")
    print(f"Score columns range: '{score_cols[0][:30]}...' to '{score_cols[-1][:30]}...'")

    # --- 3. System Data Reading Helper ---
    def robust_read(filepath, suspected_encodings=['cp950', 'utf-8-sig', 'ansi']):
        for enc in suspected_encodings:
            try:
                # Read without header
                df = pd.read_csv(filepath, header=None, encoding=enc)
                print(f"Read {os.path.basename(filepath)} with {enc}")
                return df
            except UnicodeDecodeError:
                continue
            except Exception as e:
                print(f"Error reading {filepath} with {enc}: {e}")
        return pd.DataFrame()

    df_ami_raw = robust_read(ami_file)
    df_flu_raw = robust_read(flu_file)
    
    # --- 4. Process System Data ---
    def process_system_data(df, case_name, fix_corrupted_ami=False):
        valid_rows = []
        df = df.astype(str)
        
        # Counter for corrupted AMI rows (assuming chronological S1, S2, S3)
        corrupted_ami_counter = 0
        corrupted_map = {0: 'S1', 1: 'S2', 2: 'S3'} # Heuristic for top 3 rows

        for idx, row in df.iterrows():
            ts_val = None
            ts_col_idx = -1
            extracted_scores = []
            entry = None
            
            # --- Heuristic for Corrupted AMI Data ---
            is_corrupted = False
            if fix_corrupted_ami:
                for val in row.values:
                    # Look for scientific notation signature
                    if '2.02502E+13' in str(val):
                        is_corrupted = True
                        break
            
            if is_corrupted and corrupted_ami_counter in corrupted_map:
                s_manual = corrupted_map[corrupted_ami_counter]
                print(f"Recovering corrupted AMI row {idx} as {s_manual}")
                corrupted_ami_counter += 1
                
                # Assume col 0 is ID (or found by search)
                ts_col_idx = 0
                for i, val in enumerate(row):
                     if '2.02502E+13' in str(val):
                         ts_col_idx = i
                         break
                
                entry = {
                    'Sample': s_manual,
                    'Rater': 'PatienZ',
                    'Case Type': case_name
                }
                extracted_scores = row.iloc[ts_col_idx+1 : ts_col_idx+1+len(score_cols)].tolist()
                
            else:
                # Normal processing
                for i, val in enumerate(row):
                    val_s = str(val).strip().replace('.0', '')
                    if val_s in student_map:
                        ts_val = val_s
                        ts_col_idx = i
                        break
                    elif val_s.startswith('202') and len(val_s) >= 12 and val_s.isdigit():
                         ts_val = val_s
                         ts_col_idx = i
                         break
                
                if ts_val and ts_col_idx != -1:
                    entry = {
                        'Sample': student_map.get(ts_val, ts_val),
                        'Rater': 'PatienZ',
                        'Case Type': case_name
                    }
                    extracted_scores = row.iloc[ts_col_idx+1 : ts_col_idx+1+len(score_cols)].tolist()

            if entry:
                # Clean scores
                if len(extracted_scores) < len(score_cols):
                    extracted_scores += [None] * (len(score_cols) - len(extracted_scores))
                
                for col_name, score_val in zip(score_cols, extracted_scores):
                    s_clean = str(score_val).replace('.0', '').strip()
                    if s_clean.lower() == 'nan' or s_clean == '':
                        s_clean = None
                    entry[col_name] = s_clean
                
                valid_rows.append(entry)
                
        return pd.DataFrame(valid_rows)

    df_ami_clean = process_system_data(df_ami_raw, 'AMI', fix_corrupted_ami=True)
    df_flu_clean = process_system_data(df_flu_raw, 'Influenza')

    # --- 5. Process Supervisor Data ---
    s_code_to_case = {}
    if not df_ami_clean.empty:
        for s in df_ami_clean['Sample'].unique():
            s_code_to_case[s] = 'AMI'
    if not df_flu_clean.empty:
        for s in df_flu_clean['Sample'].unique():
            s_code_to_case[s] = 'Influenza'
    
    df_sup_processed = df_sup.copy()
    df_sup_processed['Sample'] = df_sup_processed["Student's file (e.g. S1)"]
    df_sup_processed['Rater'] = df_sup_processed["Supervisor's Name (Grader)"]
    
    def resolve_case(row):
        s = row['Sample']
        if s in s_code_to_case:
            return s_code_to_case[s]
        return 'Unknown'
        
    df_sup_processed['Case Type'] = df_sup_processed.apply(resolve_case, axis=1)
    
    # --- 6. Consolidate ---
    df_sup_final = df_sup_processed[['Sample', 'Rater', 'Case Type'] + score_cols]
    final_df = pd.concat([df_sup_final, df_ami_clean, df_flu_clean], ignore_index=True)
    
    # --- 7. Filter by Date ---
    # Filter out cases on or before 20250218
    print("Filtering cases before or on 20250218...")
    
    def is_date_valid(sample):
        ts = s_code_map.get(sample)
        if not ts:
            return False 
        
        if len(ts) >= 8:
            date_int = int(ts[:8])
            return date_int > 20250218
        return False

    initial_count = len(final_df)
    final_df = final_df[final_df['Sample'].apply(is_date_valid)]
    filtered_count = len(final_df)
    print(f"Filtered out {initial_count - filtered_count} rows. Remaining: {filtered_count}")

    # --- 8. Sort Data ---
    print("Sorting data...")
    def extract_sample_id(s):
        if isinstance(s, str) and s.startswith('S'):
            try:
                return int(s[1:])
            except ValueError:
                return 999999
        return 999999

    rater_order = {'PatienZ': 0, 'ruyi': 1, 'Ruyi': 1, 'YC': 2}
    
    final_df['Sample_Sort_ID'] = final_df['Sample'].apply(extract_sample_id)
    final_df['Rater_Sort_ID'] = final_df['Rater'].map(lambda x: rater_order.get(x, 99))
    
    final_df = final_df.sort_values(by=['Sample_Sort_ID', 'Rater_Sort_ID'])
    final_df = final_df.drop(columns=['Sample_Sort_ID', 'Rater_Sort_ID'])

    final_file = 'PatienZ_Analysis_Consolidated.csv'
    final_df.to_csv(final_file, index=False, encoding='utf-8-sig')
    print(f"Created {final_file} with {len(final_df)} rows.")

if __name__ == "__main__":
    main()
