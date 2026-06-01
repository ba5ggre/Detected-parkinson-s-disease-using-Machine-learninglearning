import pandas as pd
import numpy as np
import pickle
import matplotlib.pyplot as plt
import seaborn as sns
from xgboost import XGBClassifier
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report, recall_score, precision_score, f1_score, \
    confusion_matrix, roc_auc_score, roc_curve
from imblearn.over_sampling import SMOTE
import warnings

warnings.filterwarnings('ignore')  # Ẩn các cảnh báo lặt vặt của thư viện


def run_training():
    print("⏳ Đang nạp dữ liệu từ file final_features.csv...")
    df = pd.read_csv('features_extraction/final_features.csv')
    df = df.dropna()

    # LƯU Ý: Nếu máy báo lỗi KeyError, hãy sửa lại tên cột cho khớp với file CSV thực tế
    X = df[['Hz_Peaks', 'Hz_FFT', 'Amplitude_mm']]
    y = df['Label']

    # ==========================================
    # 1. CHIẾN THUẬT K-FOLD CROSS VALIDATION
    # ==========================================
    print("\n🔄 ĐANG CHẠY KIỂM TRA CHÉO 5 VÒNG (5-FOLD CV)...")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    fold_accuracies = []

    fold_idx = 1
    for train_index, test_index in skf.split(X, y):
        X_train_fold, X_test_fold = X.iloc[train_index], X.iloc[test_index]
        y_train_fold, y_test_fold = y.iloc[train_index], y.iloc[test_index]

        scaler_fold = StandardScaler()
        X_train_fold_scaled = scaler_fold.fit_transform(X_train_fold)
        X_test_fold_scaled = scaler_fold.transform(X_test_fold)

        smote = SMOTE(random_state=42)
        X_train_fold_smote, y_train_fold_smote = smote.fit_resample(X_train_fold_scaled, y_train_fold)

        model_fold = XGBClassifier(max_depth=3, learning_rate=0.05, n_estimators=100, random_state=42,
                                   eval_metric='logloss')
        model_fold.fit(X_train_fold_smote, y_train_fold_smote)

        y_pred_fold = model_fold.predict(X_test_fold_scaled)
        acc_fold = accuracy_score(y_test_fold, y_pred_fold)
        fold_accuracies.append(acc_fold)
        print(f"   -> Vòng {fold_idx}: Accuracy = {acc_fold * 100:.2f}%")
        fold_idx += 1

    print(f"🌟 ĐIỂM CHÍNH XÁC THỰC TẾ (Trung bình 5 vòng): {np.mean(fold_accuracies) * 100:.2f}%\n")

    # ==========================================
    # 2. HUẤN LUYỆN LẠI MÔ HÌNH CHỐT ĐỂ LƯU FILE
    # ==========================================
    print("📦 Đang đóng gói mô hình chính thức và xuất biểu đồ...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    scaler_final = StandardScaler()
    X_train_scaled = scaler_final.fit_transform(X_train)
    X_test_scaled = scaler_final.transform(X_test)

    smote_final = SMOTE(random_state=42)
    X_train_smote, y_train_smote = smote_final.fit_resample(X_train_scaled, y_train)

    model_final = XGBClassifier(max_depth=3, learning_rate=0.05, n_estimators=100, random_state=42,
                                eval_metric='logloss')

    # [NÂNG CẤP]: Thêm eval_set để theo dõi Loss qua từng vòng lặp (phục vụ vẽ đồ thị)
    eval_set = [(X_train_smote, y_train_smote), (X_test_scaled, y_test)]
    model_final.fit(X_train_smote, y_train_smote, eval_set=eval_set, verbose=False)

    # ==========================================
    # 3. TÍNH TOÁN CÁC CHỈ SỐ Y KHOA CHUYÊN SÂU
    # ==========================================
    y_pred_final = model_final.predict(X_test_scaled)
    y_prob_final = model_final.predict_proba(X_test_scaled)[:, 1]  # Xác suất để vẽ ROC

    print("\n" + "=" * 45)
    print(" BÁO CÁO ĐÁNH GIÁ TRÊN TẬP KIỂM THỬ (TEST SET)")
    print("=" * 45)
    print(f" 🔹 Accuracy (Độ chính xác) : {accuracy_score(y_test, y_pred_final) * 100:.2f}%")
    print(f" 🔹 Recall (Độ nhạy)        : {recall_score(y_test, y_pred_final) * 100:.2f}%")
    print(f" 🔹 Precision (Độ đặc hiệu) : {precision_score(y_test, y_pred_final) * 100:.2f}%")
    print(f" 🔹 F1-Score                : {f1_score(y_test, y_pred_final) * 100:.2f}%")
    print(f" 🔹 AUC Score               : {roc_auc_score(y_test, y_prob_final):.4f}")
    print("=" * 45 + "\n")

    # ==========================================
    # 4. LƯU FILE CHẠY DASHBOARD
    # ==========================================
    with open('parkinson_model.pkl', 'wb') as f:
        pickle.dump(model_final, f)
    with open('scaler.pkl', 'wb') as f:
        pickle.dump(scaler_final, f)
    print("✅ Đã lưu thành công 'parkinson_model.pkl' & 'scaler.pkl'!\n")

    # ==========================================
    # 5. VẼ BỘ 3 ĐỒ THỊ CHUẨN HỌC THUẬT BÁO CÁO
    # ==========================================
    print("📊 Đang mở cửa sổ biểu đồ. Vui lòng cắt ảnh dán vào báo cáo, sau đó tắt cửa sổ để hoàn tất...")
    plt.style.use('default')
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))

    # Đồ thị 1: Biểu đồ hàm mất mát (Train Loss vs Validation Loss)
    results = model_final.evals_result()
    epochs = len(results['validation_0']['logloss'])
    x_axis = range(0, epochs)

    axes[0].plot(x_axis, results['validation_0']['logloss'], label='Train Loss (Huấn luyện)', color='#3498db',
                 linewidth=2)
    axes[0].plot(x_axis, results['validation_1']['logloss'], label='Val Loss (Kiểm thử)', color='#e74c3c', linewidth=2)
    axes[0].set_title('Đồ thị suy giảm Hàm mất mát (Logloss)', fontsize=12, fontweight='bold')
    axes[0].set_xlabel('Số lượng vòng lặp (Boosting Rounds)')
    axes[0].set_ylabel('Giá trị Log Loss')
    axes[0].legend()
    axes[0].grid(True, linestyle='--', alpha=0.6)

    # Đồ thị 2: Ma trận nhầm lẫn (Confusion Matrix)
    cm = confusion_matrix(y_test, y_pred_final)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', cbar=False,
                xticklabels=['Khỏe mạnh (0)', 'Parkinson (1)'],
                yticklabels=['Khỏe mạnh (0)', 'Parkinson (1)'], ax=axes[1], annot_kws={"size": 14})
    axes[1].set_title('Ma trận nhầm lẫn (Confusion Matrix)', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Dự đoán của AI (Predicted)')
    axes[1].set_ylabel('Thực tế lâm sàng (Actual)')

    # Đồ thị 3: Đường cong ROC
    fpr, tpr, _ = roc_curve(y_test, y_prob_final)
    auc_val = roc_auc_score(y_test, y_prob_final)
    axes[2].plot(fpr, tpr, label=f'Đường cong ROC (AUC = {auc_val:.4f})', color='#2ecc71', linewidth=2)
    axes[2].plot([0, 1], [0, 1], linestyle='--', color='gray', label='Dự đoán ngẫu nhiên')
    axes[2].set_title('Đường cong ROC', fontsize=12, fontweight='bold')
    axes[2].set_xlabel('Tỷ lệ Dương tính giả (False Positive Rate)')
    axes[2].set_ylabel('Tỷ lệ Dương tính thật (True Positive Rate)')
    axes[2].legend(loc='lower right')
    axes[2].grid(True, linestyle='--', alpha=0.6)

    plt.tight_layout()
    plt.show()  # Lệnh này sẽ bật cửa sổ biểu đồ lên màn hình


if __name__ == "__main__":
    run_training()