import sqlite3

conn = sqlite3.connect("parkinson_medical.db")
cursor = conn.cursor()
# Bảng bệnh nhân (Bảo mật tên)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS Patients (
        Patient_ID TEXT PRIMARY KEY, Encrypted_Name BLOB NOT NULL, Age INTEGER, Gender TEXT
    )
""")
# Bảng kết quả (Chỉ lưu ID, không lưu tên)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS Tremor_Records (
        Record_ID TEXT PRIMARY KEY, Patient_ID TEXT, Tremor_Hz REAL, 
        Amplitude REAL, XGBoost_Score REAL, Prediction_Status TEXT, 
        Timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (Patient_ID) REFERENCES Patients (Patient_ID)
    )
""")
conn.commit()
conn.close()
print("✅ Khởi tạo CSDL thành công!")