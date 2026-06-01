import pandas as pd
import numpy as np
import pickle
from xgboost import XGBClassifier
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report
from imblearn.over_sampling import SMOTE


def run_training():
    print("⏳ Đang nạp dữ liệu từ file final_features.csv...")
    df = pd.read_csv('features_extraction/final_features.csv')
    df = df.dropna()

    X = df[['Hz_Peaks', 'Hz_FFT', 'Amplitude_mm']]
    y = df['Label']

    # ==========================================
    # 🌟 CHIẾN THUẬT K-FOLD CROSS VALIDATION
    # ==========================================
    print("\n🔄 ĐANG CHẠY KIỂM TRA CHÉO 5 VÒNG (5-FOLD CV)...")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    fold_accuracies = []

    fold_idx = 1
    for train_index, test_index in skf.split(X, y):
        # 1. Chia data cho vòng hiện tại
        X_train_fold, X_test_fold = X.iloc[train_index], X.iloc[test_index]
        y_train_fold, y_test_fold = y.iloc[train_index], y.iloc[test_index]

        # 2. Chuẩn hóa
        scaler_fold = StandardScaler()
        X_train_fold_scaled = scaler_fold.fit_transform(X_train_fold)
        X_test_fold_scaled = scaler_fold.transform(X_test_fold)

        # 3. SMOTE (CHỈ bơm trên tập học của vòng này)
        smote = SMOTE(random_state=42)
        X_train_fold_smote, y_train_fold_smote = smote.fit_resample(X_train_fold_scaled, y_train_fold)

        # 4. Huấn luyện
        model_fold = XGBClassifier(max_depth=3, learning_rate=0.05, n_estimators=100, random_state=42)
        model_fold.fit(X_train_fold_smote, y_train_fold_smote)

        # 5. Thi và chấm điểm vòng này
        y_pred_fold = model_fold.predict(X_test_fold_scaled)
        acc_fold = accuracy_score(y_test_fold, y_pred_fold)
        fold_accuracies.append(acc_fold)
        print(f"   -> Vòng {fold_idx}: Accuracy = {acc_fold * 100:.2f}%")
        fold_idx += 1

    print(f"🎯 ĐIỂM CHÍNH XÁC THỰC TẾ (Trung bình 5 vòng): {np.mean(fold_accuracies) * 100:.2f}%\n")

    # ==========================================
    # 🌟 HUẤN LUYỆN LẠI MÔ HÌNH CHỐT ĐỂ LƯU FILE
    # ==========================================
    print("⏳ Đang đóng gói mô hình chính thức...")
    # Lấy 80% data để train bản chốt
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    scaler_final = StandardScaler()
    X_train_scaled = scaler_final.fit_transform(X_train)
    X_test_scaled = scaler_final.transform(X_test)

    smote_final = SMOTE(random_state=42)
    X_train_smote, y_train_smote = smote_final.fit_resample(X_train_scaled, y_train)

    model_final = XGBClassifier(max_depth=3, learning_rate=0.05, n_estimators=100, random_state=42)
    model_final.fit(X_train_smote, y_train_smote)

    # Đánh giá bản chốt
    y_pred_final = model_final.predict(X_test_scaled)
    print("=== BÁO CÁO PHÂN LOẠI CHI TIẾT (BẢN CHỐT) ===")
    print(classification_report(y_test, y_pred_final))

    # Lưu file
    with open('parkinson_model.pkl', 'wb') as f:
        pickle.dump(model_final, f)
    with open('scaler.pkl', 'wb') as f:
        pickle.dump(scaler_final, f)

    print("✅ Đã lưu thành công 'parkinson_model.pkl' & 'scaler.pkl'!")


if __name__ == "__main__":
    run_training()