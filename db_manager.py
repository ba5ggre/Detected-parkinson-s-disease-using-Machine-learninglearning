# # import sqlite3
# # import uuid
# # import os
# # from cryptography.fernet import Fernet
# # from dotenv import load_dotenv
# #
# # # --- KHỞI TẠO BẢO MẬT ---
# # load_dotenv()
# # SECRET_KEY = os.getenv("DB_SECRET_KEY")
# # cipher_suite = Fernet(SECRET_KEY.encode())
# # DB_PATH = "parkinson_medical.db"
# #
# #
# # # ==========================================
# # # 1. CÁC HÀM LƯU TRỮ (GHI DỮ LIỆU MỚI)
# # # ==========================================
# # def add_patient_secure(name, age, gender):
# #     conn = sqlite3.connect(DB_PATH)
# #     cursor = conn.cursor()
# #     patient_id = str(uuid.uuid4())
# #     # Mã hóa AES tên bệnh nhân trước khi ghi xuống ổ cứng
# #     encrypted_name = cipher_suite.encrypt(name.encode('utf-8'))
# #     cursor.execute("INSERT INTO Patients VALUES (?, ?, ?, ?)", (patient_id, encrypted_name, age, gender))
# #     conn.commit()
# #     conn.close()
# #     return patient_id
# #
# #
# # def save_parkinson_record(patient_id, hz, amplitude, ai_score, status):
# #     conn = sqlite3.connect(DB_PATH)
# #     cursor = conn.cursor()
# #     record_id = str(uuid.uuid4())
# #     cursor.execute(
# #         "INSERT INTO Tremor_Records (Record_ID, Patient_ID, Tremor_Hz, Amplitude, XGBoost_Score, Prediction_Status) VALUES (?, ?, ?, ?, ?, ?)",
# #         (record_id, patient_id, hz, amplitude, ai_score, status))
# #     conn.commit()
# #     conn.close()
# #
# #
# # # ==========================================
# # # 2. CÁC HÀM QUẢN LÝ (ĐỌC, SỬA, XÓA - CRUD)
# # # ==========================================
# # def get_all_patients():
# #     """Lấy toàn bộ danh sách và tự động giải mã tên thật ngược lại"""
# #     conn = sqlite3.connect(DB_PATH)
# #     cursor = conn.cursor()
# #     cursor.execute("SELECT * FROM Patients")
# #     rows = cursor.fetchall()
# #     conn.close()
# #
# #     patients = []
# #     for row in rows:
# #         p_id, enc_name, age, gender = row
# #         try:
# #             # Giải mã bằng mật khóa đối xứng lấy từ file môi trường
# #             decrypted_name = cipher_suite.decrypt(enc_name).decode('utf-8')
# #         except Exception:
# #             decrypted_name = "[Lỗi giải mã]"
# #         patients.append((p_id, decrypted_name, age, gender))
# #     return patients
# #
# #
# # def update_patient(p_id, new_name, new_age, new_gender):
# #     """Mã hóa lại tên mới và cập nhật bản ghi trong SQLite"""
# #     conn = sqlite3.connect(DB_PATH)
# #     cursor = conn.cursor()
# #     encrypted_name = cipher_suite.encrypt(new_name.encode('utf-8'))
# #     cursor.execute("UPDATE Patients SET Encrypted_Name=?, Age=?, Gender=? WHERE Patient_ID=?",
# #                    (encrypted_name, new_age, new_gender, p_id))
# #     conn.commit()
# #     conn.close()
# #
# #
# # def delete_patient(p_id):
# #     """Xóa bệnh nhân và toàn bộ lịch sử các lượt đo liên quan"""
# #     conn = sqlite3.connect(DB_PATH)
# #     cursor = conn.cursor()
# #     # Triển khai xóa bảng phụ trước để bảo toàn ràng buộc khóa ngoại (Foreign Key)
# #     cursor.execute("DELETE FROM Tremor_Records WHERE Patient_ID=?", (p_id,))
# #     cursor.execute("DELETE FROM Patients WHERE Patient_ID=?", (p_id,))
# #     conn.commit()
# #     conn.close()
# import sqlite3
# import uuid
# import os
# from cryptography.fernet import Fernet
# from dotenv import load_dotenv
#
# # --- KHỞI TẠO BẢO MẬT ---
# load_dotenv()
# # Dùng key chuẩn từ .env, nếu không có thì dùng key dự phòng (đã mã hóa Base64)
# SECRET_KEY = os.getenv("DB_SECRET_KEY", "SFVTVFBhcmtpbnNvblByb2plY3RTZWNyZXRLZXkxMjM=")
# cipher_suite = Fernet(SECRET_KEY.encode())
# DB_PATH = "parkinson_medical.db"
#
# # Tự động tạo bảng nếu chưa có
# def init_db():
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute("""CREATE TABLE IF NOT EXISTS Patients
#                       (Patient_ID TEXT PRIMARY KEY, Encrypted_Name BLOB, Age INTEGER, Gender TEXT)""")
#     cursor.execute("""CREATE TABLE IF NOT EXISTS Tremor_Records
#                       (Record_ID TEXT PRIMARY KEY, Patient_ID TEXT, Tremor_Hz REAL,
#                        Amplitude REAL, XGBoost_Score REAL, Prediction_Status TEXT)""")
#     conn.commit()
#     conn.close()
#
# init_db()
#
# # --- CÁC HÀM XỬ LÝ DỮ LIỆU ---
# def add_patient_secure(name, age, gender):
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     patient_id = str(uuid.uuid4())
#     encrypted_name = cipher_suite.encrypt(name.encode('utf-8'))
#     cursor.execute("INSERT INTO Patients VALUES (?, ?, ?, ?)", (patient_id, encrypted_name, age, gender))
#     conn.commit()
#     conn.close()
#     return patient_id
#
# def save_parkinson_record(patient_id, hz, amplitude, ai_score, status):
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     record_id = str(uuid.uuid4())
#     cursor.execute("INSERT INTO Tremor_Records VALUES (?, ?, ?, ?, ?, ?)",
#                    (record_id, patient_id, hz, amplitude, ai_score, status))
#     conn.commit()
#     conn.close()
#
# def get_all_patients():
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute("SELECT * FROM Patients")
#     rows = cursor.fetchall()
#     conn.close()
#     patients = []
#     for row in rows:
#         p_id, enc_name, age, gender = row
#         try:
#             decrypted_name = cipher_suite.decrypt(enc_name).decode('utf-8')
#         except:
#             decrypted_name = "[Lỗi giải mã]"
#         patients.append((p_id, decrypted_name, age, gender))
#     return patients
#
# def update_patient(p_id, new_name, new_age, new_gender):
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     encrypted_name = cipher_suite.encrypt(new_name.encode('utf-8'))
#     cursor.execute("UPDATE Patients SET Encrypted_Name=?, Age=?, Gender=? WHERE Patient_ID=?",
#                    (encrypted_name, new_age, new_gender, p_id))
#     conn.commit()
#     conn.close()
#
# def delete_patient(p_id):
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute("DELETE FROM Tremor_Records WHERE Patient_ID=?", (p_id,))
#     cursor.execute("DELETE FROM Patients WHERE Patient_ID=?", (p_id,))
#     conn.commit()
#     conn.close()

import sqlite3
import uuid
import os
import sys  # THÊM THƯ VIỆN NÀY ĐỂ PYINSTALLER NHẬN DIỆN ĐƯỜNG DẪN
from cryptography.fernet import Fernet
from dotenv import load_dotenv

# --- KHỞI TẠO BẢO MẬT ---
load_dotenv()
# Dùng key chuẩn từ .env, nếu không có thì dùng key dự phòng (Đã mã hóa Base64)
SECRET_KEY = os.getenv("DB_SECRET_KEY", "SFVTVFBhcmtpbnNvblByb2plY3RTZWNyZXRLZXkxMjM=")
cipher_suite = Fernet(SECRET_KEY.encode())

# ==========================================
# SỬA ĐƯỜNG DẪN DATABASE ĐỂ ĐÓNG GÓI PYINSTALLER
# Đảm bảo file .db luôn được lưu ở cùng thư mục với file .exe thay vì thư mục Temp
# ==========================================
if getattr(sys, 'frozen', False):
    # Nếu đang chạy file .exe (đã đóng gói)
    application_path = os.path.dirname(sys.executable)
else:
    # Nếu đang chạy code Python bình thường trên IDE
    application_path = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(application_path, "parkinson_medical.db")

# Tự động tạo bảng nếu chưa có
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS Patients 
                      (Patient_ID TEXT PRIMARY KEY, Encrypted_Name BLOB, Age INTEGER, Gender TEXT)""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS Tremor_Records 
                      (Record_ID TEXT PRIMARY KEY, Patient_ID TEXT, Tremor_Hz REAL, 
                       Amplitude REAL, XGBoost_Score REAL, Prediction_Status TEXT)""")
    conn.commit()
    conn.close()

init_db()

# --- CÁC HÀM XỬ LÝ DỮ LIỆU ---
def add_patient_secure(name, age, gender):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    patient_id = str(uuid.uuid4())
    encrypted_name = cipher_suite.encrypt(name.encode('utf-8'))
    cursor.execute("INSERT INTO Patients VALUES (?, ?, ?, ?)", (patient_id, encrypted_name, age, gender))
    conn.commit()
    conn.close()
    return patient_id

def save_parkinson_record(patient_id, hz, amplitude, ai_score, status):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    record_id = str(uuid.uuid4())
    cursor.execute("INSERT INTO Tremor_Records VALUES (?, ?, ?, ?, ?, ?)",
                   (record_id, patient_id, hz, amplitude, ai_score, status))
    conn.commit()
    conn.close()

def get_all_patients():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Patients")
    rows = cursor.fetchall()
    conn.close()
    patients = []
    for row in rows:
        p_id, enc_name, age, gender = row
        try:
            decrypted_name = cipher_suite.decrypt(enc_name).decode('utf-8')
        except:
            decrypted_name = "[Lỗi giải mã]"
        patients.append((p_id, decrypted_name, age, gender))
    return patients

def update_patient(p_id, new_name, new_age, new_gender):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    encrypted_name = cipher_suite.encrypt(new_name.encode('utf-8'))
    cursor.execute("UPDATE Patients SET Encrypted_Name=?, Age=?, Gender=? WHERE Patient_ID=?",
                   (encrypted_name, new_age, new_gender, p_id))
    conn.commit()
    conn.close()

def delete_patient(p_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Tremor_Records WHERE Patient_ID=?", (p_id,))
    cursor.execute("DELETE FROM Patients WHERE Patient_ID=?", (p_id,))
    conn.commit()
    conn.close()