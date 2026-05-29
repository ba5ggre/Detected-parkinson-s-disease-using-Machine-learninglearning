import cv2
import mediapipe as mp
import numpy as np
import pandas as pd
import pickle
import math
import time
from scipy.signal import butter, filtfilt, medfilt, find_peaks
from scipy.fft import fft, fftfreq

# ==========================================
# 1. Cấu hình MediaPipe và Hằng số chuẩn hóa
# ==========================================
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5)
mp_draw = mp.solutions.drawing_utils

REAL_HAND_WIDTH_CM = 7.0
A_COEFF, B_COEFF = -9.72e-4, 0.86
OFFSET_MM = 18.0

# ==========================================
# 2. Nạp "Bộ não" AI
# ==========================================
model = pickle.load(open('parkinson_model.pkl', 'rb'))
scaler = pickle.load(open('scaler.pkl', 'rb'))


def get_features(gap_data, fs=30.0):
    gap_median = medfilt(gap_data, kernel_size=5)

    # Lọc low-pass tần số 10Hz
    b, a = butter(5, 10 / (0.5 * fs), btype='low')
    gap_clean = filtfilt(b, a, gap_median)

    N = len(gap_clean)
    yf = np.abs(fft(gap_clean - np.mean(gap_clean)))
    xf = fftfreq(N, 1 / fs)
    idx = np.where((xf > 0.5) & (xf < 10))
    hz_fft = abs(xf[idx][np.argmax(yf[idx])]) if len(idx[0]) > 0 else 0

    peaks, _ = find_peaks(gap_clean, height=15, distance=int(fs / 4), prominence=10)
    hz_peaks = len(peaks) / (len(gap_clean) / fs)
    amp = np.mean(gap_clean[peaks]) if len(peaks) > 0 else 0

    return [hz_peaks, hz_fft, amp]


def run_live():
    cap = cv2.VideoCapture(0)
    gap_buffer = []

    is_recording = False
    prediction_text = "Nhan 't' de bat dau TEST"
    color = (255, 255, 255)
    start_time = 0

    print("--- CHẾ ĐỘ THỰC CHIẾN (ĐÃ TÍCH HỢP XUẤT FILE LOG) ---")
    print("- Đưa tay vào khung hình cho chuẩn.")
    print("- Nhấn 't' để máy bắt đầu ghi 150 frames.")
    print("- Nhấn 'q' để thoát.")

    while cap.isOpened():
        success, img = cap.read()
        if not success: break

        img = cv2.flip(img, 1)
        h, w, _ = img.shape
        results = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

        if results.multi_hand_landmarks:
            for hand_lms in results.multi_hand_landmarks:
                mp_draw.draw_landmarks(img, hand_lms, mp_hands.HAND_CONNECTIONS)

                p5, p17 = hand_lms.landmark[5], hand_lms.landmark[17]
                p8, p4 = hand_lms.landmark[8], hand_lms.landmark[4]
                px_w = math.hypot(p5.x * w - p17.x * w, p5.y * h - p17.y * h)
                dist_px = math.hypot(p8.x * w - p4.x * w, p8.y * h - p4.y * h)

                if px_w > 0:
                    r_coeff = A_COEFF * px_w + B_COEFF
                    gap_mm = max(0, dist_px * r_coeff - OFFSET_MM)

                    if is_recording:
                        gap_buffer.append(gap_mm)

        if is_recording:
            progress = len(gap_buffer)
            cv2.putText(img, f"DANG GHI: {progress}/150 frames", (50, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255),
                        2)

            if progress >= 150:
                # 1. TÍNH FPS THỰC TẾ
                duration = time.time() - start_time
                real_fs = 150 / duration if duration > 0 else 30.0

                # 2. TRÍCH XUẤT ĐẶC TRƯNG VỚI FPS CHUẨN
                feats = get_features(gap_buffer, fs=real_fs)

                # 3. IN LOG VÀ LƯU RA FILE TEXT
                log_text = f"FPS thực tế: {real_fs:.2f} | Trích xuất: Hz_Peaks={feats[0]:.2f}, Hz_FFT={feats[1]:.2f}, Amplitude={feats[2]:.2f} mm"
                print(log_text)

                with open('thong_so_test.txt', 'a', encoding='utf-8') as f:
                    f.write(log_text + "\n")

                # 4. CHUẨN HÓA VÀ DỰ ĐOÁN
                feats_df = pd.DataFrame([feats], columns=['Hz_Peaks', 'Hz_FFT', 'Amplitude_mm'])
                feats_scaled = scaler.transform(feats_df)

                prob = model.predict_proba(feats_scaled)[0]
                label = model.predict(feats_scaled)[0]

                if label == 1:
                    prediction_text = f"WARNING: PARKINSON ({round(prob[1] * 100)}%)"
                    color = (0, 0, 255)
                else:
                    prediction_text = f"HEALTHY ({round(prob[0] * 100)}%)"
                    color = (0, 255, 0)

                is_recording = False

        cv2.putText(img, prediction_text, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)

        if not is_recording and prediction_text != "Nhan 't' de bat dau TEST":
            cv2.putText(img, "Nhan 't' de Test lai", (50, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        cv2.imshow("PARKINSON REAL-TIME DIAGNOSIS", img)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('t') and not is_recording:
            is_recording = True
            gap_buffer = []
            start_time = time.time()
            prediction_text = "Bat dau nhap tay..."  # Đã sửa thành Bắt đầu nhấp tay
            color = (0, 255, 255)

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    run_live()