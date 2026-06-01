import os
import importlib

# Nạp 2 module bằng importlib (do tên file có số ở đầu)
m5 = importlib.import_module("5_signal_processing")
m6 = importlib.import_module("6_features_extraction")

RAW_FOLDER = "collected_data"


def process_all_csv():
    if not os.path.exists(RAW_FOLDER):
        print(f"❌ Không tìm thấy thư mục {RAW_FOLDER}!")
        return

    # Lấy danh sách toàn bộ file .csv (bỏ qua file ảnh plot rác nếu có)
    files = [f for f in os.listdir(RAW_FOLDER) if f.endswith('.csv') and not f.endswith('_RAW_PLOT.png')]

    if len(files) == 0:
        print("⚠️ Không có file dữ liệu .csv nào để xử lý!")
        return

    print(f"🚀 Bắt đầu chạy dây chuyền xử lý hàng loạt {len(files)} file CSV...")
    print("=" * 60)

    success_count = 0
    for fname in files:
        print(f"\n[🔄 Đang xử lý] ➔ {fname}")
        try:
            # Gọi Module 5: Lọc tín hiệu -> Đẩy vào folder 'filtered_data'
            m5.run_processing(fname)
            print("  └─ ✅ Đã lọc nhiễu Butterworth & sinh biểu đồ thô.")

            # Gọi Module 6: Trích xuất đặc trưng -> Đẩy vào 'final_features.csv'
            m6.run_extraction(fname)
            print("  └─ ✅ Đã trích xuất đặc trưng (FFT, Peaks).")

            success_count += 1
        except Exception as e:
            print(f"  └─ ❌ Lỗi khi xử lý file này: {e}")

    print("=" * 60)
    print(f"🎉 HOÀN THÀNH DÂY CHUYỀN! (Thành công {success_count}/{len(files)} file).")
    print("👉 Mời ông check thư mục 'filtered_data' và 'features_extraction'. Đã sẵn sàng để Train!")


if __name__ == "__main__":
    process_all_csv()