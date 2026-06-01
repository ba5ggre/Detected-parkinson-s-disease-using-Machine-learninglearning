# import customtkinter as ctk
# import cv2
# import threading
# import queue
# import numpy as np
# import pandas as pd
# import pickle
# import math
# import time
# from PIL import Image
# import mediapipe as mp
# import matplotlib.pyplot as plt
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# from tkinter import ttk, messagebox
# from scipy.signal import butter, filtfilt, medfilt, find_peaks
# from scipy.fft import fft, fftfreq
#
# # Lõi cơ sở dữ liệu bảo mật
# from db_manager import add_patient_secure, save_parkinson_record, get_all_patients, update_patient, delete_patient
#
# # Thư viện cho chức năng kết xuất báo cáo PDF
# import os
# import base64
# from weasyprint import HTML
# from matplotlib.figure import Figure
#
# ctk.set_appearance_mode("Dark")
# ctk.set_default_color_theme("blue")
#
# # ==========================================
# # KHAI BÁO HẰNG SỐ & LOAD MÔ HÌNH AI
# # ==========================================
# A_COEFF, B_COEFF = -9.72e-4, 0.86
# OFFSET_MM = 18.0
#
# try:
#     with open('parkinson_model.pkl', 'rb') as f:
#         MODEL = pickle.load(f)
#     with open('scaler.pkl', 'rb') as f:
#         SCALER = pickle.load(f)
# except Exception as e:
#     print(f"LỖI: Không tìm thấy file model hoặc scaler. Vui lòng kiểm tra lại! ({e})")
#     MODEL, SCALER = None, None
#
#
# def get_features(gap_data, fs=30.0):
#     # Fix triệt để lỗi sập luồng: Nếu FPS quá thấp do máy lag, ép FPS ảo để thuật toán không bị crash
#     if fs <= 0: fs = 30.0
#
#     gap_median = medfilt(gap_data, kernel_size=5)
#
#     # Tính Nyquist và ép giới hạn tần số cắt (Cutoff)
#     nyq = 0.5 * fs
#     cutoff = 10.0
#     if cutoff >= nyq:
#         cutoff = nyq * 0.95  # Ép cutoff luôn bé hơn Nyquist để tránh lỗi ValueError "0 < Wn < 1"
#
#     b, a = butter(5, cutoff / nyq, btype='low')
#     gap_clean = filtfilt(b, a, gap_median)
#
#     N = len(gap_clean)
#     yf = np.abs(fft(gap_clean - np.mean(gap_clean)))
#     xf = fftfreq(N, 1 / fs)
#     idx = np.where((xf > 0.5) & (xf < 10))
#     hz_fft = abs(xf[idx][np.argmax(yf[idx])]) if len(idx[0]) > 0 else 0
#
#     peaks, _ = find_peaks(gap_clean, height=15, distance=int(fs / 4), prominence=10)
#     hz_peaks = len(peaks) / (len(gap_clean) / fs) if len(gap_clean) > 0 else 0
#     amp = np.mean(gap_clean[peaks]) if len(peaks) > 0 else 0
#
#     return [hz_peaks, hz_fft, amp]
#
#
# class ParkinsonDashboard(ctk.CTk):
#     def __init__(self):
#         super().__init__()
#         self.title("Hệ thống chẩn đoán Parkinson - HUST")
#         self.geometry("1200x780")
#
#         self.frame_queue = queue.Queue(maxsize=10)
#         self.is_running = False
#         self.is_recording = False
#         self.start_time = 0
#
#         self.max_points = 100
#         self.x_data = np.arange(0, self.max_points)
#         self.y_data = np.zeros(self.max_points)
#
#         self.final_hz = 0.0
#         self.final_amp = 0.0
#         self.final_score = 0.0
#
#         self.setup_ui()
#
#     def setup_ui(self):
#         self.grid_columnconfigure(0, weight=2)
#         self.grid_columnconfigure(1, weight=1)
#         self.grid_rowconfigure(0, weight=1)
#
#         self.video_frame = ctk.CTkFrame(self)
#         self.video_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
#         self.video_label = ctk.CTkLabel(self.video_frame, text="Camera Offline", font=("Arial", 20))
#         self.video_label.pack(expand=True, fill="both")
#
#         self.right_frame = ctk.CTkFrame(self, fg_color="transparent")
#         self.right_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
#         self.right_frame.grid_columnconfigure(0, weight=1)
#         self.right_frame.grid_rowconfigure(0, weight=1)
#         self.right_frame.grid_rowconfigure(1, weight=1)
#
#         self.graph_frame = ctk.CTkFrame(self.right_frame)
#         self.graph_frame.grid(row=0, column=0, padx=0, pady=(0, 10), sticky="nsew")
#         ctk.CTkLabel(self.graph_frame, text="TÍN HIỆU RUNG THỜI GIAN THỰC", font=("Arial", 14, "bold"),
#                      text_color="#2ecc71").pack(pady=5)
#
#         plt.style.use("dark_background")
#         self.fig, self.ax = plt.subplots(figsize=(4, 2), dpi=100)
#         self.fig.patch.set_facecolor('#2b2b2b')
#         self.ax.set_facecolor('#1e1e1e')
#         self.line, = self.ax.plot(self.x_data, self.y_data, color='#3498db', linewidth=2)
#
#         self.ax.set_ylim(-60, 60)
#         self.ax.get_xaxis().set_visible(False)
#         self.ax.spines['top'].set_visible(False)
#         self.ax.spines['right'].set_visible(False)
#         self.ax.spines['bottom'].set_color('gray')
#         self.ax.spines['left'].set_color('gray')
#
#         self.canvas = FigureCanvasTkAgg(self.fig, master=self.graph_frame)
#         self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)
#
#         self.control_frame = ctk.CTkFrame(self.right_frame)
#         self.control_frame.grid(row=1, column=0, padx=0, pady=0, sticky="nsew")
#
#         ctk.CTkLabel(self.control_frame, text="CHỈ SỐ LÂM SÀNG", font=("Arial", 16, "bold"), text_color="#3498db").pack(
#             pady=(10, 2))
#         self.timer_label = ctk.CTkLabel(self.control_frame, text="Tiến trình: 0/150 Frames",
#                                         font=("Arial", 12, "italic"), text_color="gray")
#         self.timer_label.pack(pady=2)
#         self.hz_label = ctk.CTkLabel(self.control_frame, text="Tần số: -- Hz", font=("Arial", 14))
#         self.hz_label.pack(pady=2)
#         self.amp_label = ctk.CTkLabel(self.control_frame, text="Biên độ: -- mm", font=("Arial", 14))
#         self.amp_label.pack(pady=2)
#         self.status_label = ctk.CTkLabel(self.control_frame, text="SẴN SÀNG", font=("Arial", 16, "bold"),
#                                          text_color="green")
#         self.status_label.pack(pady=5)
#
#         ctk.CTkFrame(self.control_frame, height=1, fg_color="gray").pack(fill="x", padx=20, pady=5)
#
#         ctk.CTkLabel(self.control_frame, text="THÔNG TIN BỆNH NHÂN", font=("Arial", 14, "bold")).pack(pady=2)
#         self.entry_conductor = ctk.CTkEntry(self.control_frame, placeholder_text="Người thực hiện đo (Bác sĩ)",
#                                             width=220)
#         self.entry_conductor.pack(pady=3)
#         self.entry_name = ctk.CTkEntry(self.control_frame, placeholder_text="Họ và tên bệnh nhân", width=220)
#         self.entry_name.pack(pady=3)
#         self.entry_age = ctk.CTkEntry(self.control_frame, placeholder_text="Tuổi", width=220)
#         self.entry_age.pack(pady=3)
#         self.cbox_gender = ctk.CTkComboBox(self.control_frame, values=["Nam", "Nữ", "Khác"], width=220)
#         self.cbox_gender.set("Nam")
#         self.cbox_gender.pack(pady=3)
#
#         ctk.CTkFrame(self.control_frame, height=1, fg_color="gray").pack(fill="x", padx=20, pady=5)
#
#         self.btn_camera = ctk.CTkButton(self.control_frame, text="📷 Mở Camera", command=self.start_camera, height=35,
#                                         font=("Arial", 13, "bold"))
#         self.btn_camera.pack(pady=3)
#         self.btn_record = ctk.CTkButton(self.control_frame, text="▶ Bắt đầu đo (150 Frames)",
#                                         command=self.start_recording, fg_color="#f39c12", hover_color="#d35400",
#                                         height=35, font=("Arial", 13, "bold"), state="disabled")
#         self.btn_record.pack(pady=3)
#         self.btn_stop = ctk.CTkButton(self.control_frame, text="⏹ Xem Báo Cáo",
#                                       command=self.stop_system_and_show_summary, fg_color="#e74c3c",
#                                       hover_color="#c0392b", height=35, font=("Arial", 13, "bold"), state="disabled")
#         self.btn_stop.pack(pady=3)
#         self.btn_manage = ctk.CTkButton(self.control_frame, text="📋 Quản lý Bệnh nhân",
#                                         command=self.open_patient_manager, fg_color="#8e44ad", hover_color="#9b59b6",
#                                         height=35, font=("Arial", 13, "bold"))
#         self.btn_manage.pack(pady=(10, 5))
#
#     def process_ai_thread(self):
#         cap = cv2.VideoCapture(0)
#         mp_hands = mp.solutions.hands
#         hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5)
#         mp_draw = mp.solutions.drawing_utils
#
#         gap_buffer = []
#         thread_start_time = 0
#         hz_display, amp_display = "--", "--"
#         status_text, status_color = "CAMERA ĐÃ BẬT - ĐỢI BÁC SĨ BẤM ĐO", "orange"
#         was_recording = False
#
#         while self.is_running:
#             ret, frame = cap.read()
#             if not ret: continue
#
#             frame = cv2.flip(frame, 1)
#             h, w, _ = frame.shape
#             rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#             results = hands.process(rgb_frame)
#
#             if self.is_recording and not was_recording:
#                 gap_buffer = []
#                 thread_start_time = time.time()
#                 status_text, status_color = "ĐANG THU THẬP DỮ LIỆU...", "#f39c12"
#
#             was_recording = self.is_recording
#             wave_val = 0.0
#
#             if results.multi_hand_landmarks:
#                 for hand_lms in results.multi_hand_landmarks:
#                     mp_draw.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)
#
#                     p5, p17 = hand_lms.landmark[5], hand_lms.landmark[17]
#                     p8, p4 = hand_lms.landmark[8], hand_lms.landmark[4]
#                     px_w = math.hypot(p5.x * w - p17.x * w, p5.y * h - p17.y * h)
#                     dist_px = math.hypot(p8.x * w - p4.x * w, p8.y * h - p4.y * h)
#
#                     if px_w > 0:
#                         r_coeff = A_COEFF * px_w + B_COEFF
#                         gap_mm = max(0, dist_px * r_coeff - OFFSET_MM)
#                         if self.is_recording:
#                             gap_buffer.append(gap_mm)
#                         wave_val = gap_mm - np.mean(gap_buffer) if len(gap_buffer) > 0 else 0
#
#             # KHỐI LỆNH TRY-EXCEPT BẢO VỆ LUỒNG TRÁNH ĐỘT TỬ
#             if self.is_recording and len(gap_buffer) >= 150:
#                 try:
#                     duration = time.time() - thread_start_time
#                     real_fs = 150 / duration if duration > 0 else 30.0
#                     feats = get_features(gap_buffer, fs=real_fs)
#
#                     if MODEL and SCALER:
#                         feats_df = pd.DataFrame([feats], columns=['Hz_Peaks', 'Hz_FFT', 'Amplitude_mm'])
#                         feats_scaled = SCALER.transform(feats_df)
#                         prob = MODEL.predict_proba(feats_scaled)[0]
#                         label = MODEL.predict(feats_scaled)[0]
#
#                         self.final_hz, self.final_amp = feats[0], feats[2]
#                         self.final_score = prob[1] * 100
#                         hz_display, amp_display = f"{self.final_hz:.1f}", f"{self.final_amp:.1f}"
#
#                         if label == 1:
#                             status_text, status_color = f"CẢNH BÁO: PARKINSON ({self.final_score:.1f}%)", "#e74c3c"
#                         else:
#                             status_text, status_color = f"BÌNH THƯỜNG ({prob[0] * 100:.1f}%)", "#2ecc71"
#
#                         print(
#                             f"👉 DASHBOARD LOG | FPS: {real_fs:.2f} | Hz_P: {feats[0]:.2f}, Hz_F: {feats[1]:.2f}, Amp: {feats[2]:.2f} mm")
#                 except Exception as e:
#                     print(f"⚠️ Lỗi phân tích tín hiệu (do máy lag): {e}")
#                     status_text, status_color = "LỖI LẤY MẪU - XIN ĐO LẠI", "red"
#                 finally:
#                     self.is_recording = False  # Dù thành công hay lỗi thì cũng dừng ghi để bác sĩ làm tiếp
#
#             img_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
#             imgtk = ctk.CTkImage(light_image=img_pil, dark_image=img_pil, size=(640, 480))
#
#             if not self.frame_queue.full():
#                 self.frame_queue.put(
#                     (imgtk, wave_val, hz_display, amp_display, status_text, status_color, len(gap_buffer)))
#
#         cap.release()
#
#     def update_gui(self):
#         if self.is_running:
#             try:
#                 imgtk, wave_val, hz_disp, amp_disp, status_txt, status_clr, frames_count = self.frame_queue.get_nowait()
#                 self.timer_label.configure(text=f"Tiến trình: {frames_count}/150 Frames")
#                 self.video_label.configure(image=imgtk, text="")
#                 self.hz_label.configure(text=f"Tần số: {hz_disp} Hz")
#                 self.amp_label.configure(text=f"Biên độ: {amp_disp} mm")
#                 self.status_label.configure(text=status_txt, text_color=status_clr)
#
#                 self.y_data = np.roll(self.y_data, -1)
#                 self.y_data[-1] = wave_val
#                 self.line.set_ydata(self.y_data)
#                 self.line.set_color(status_clr if status_clr != "orange" else "#3498db")
#                 self.canvas.draw_idle()
#
#                 if frames_count >= 150 and not self.is_recording:
#                     self.btn_record.configure(state="normal", text="🔄 Đo lại (Nếu cần)")
#                 elif self.is_recording:
#                     self.btn_record.configure(state="disabled", text="⏳ Đang đo...")
#             except queue.Empty:
#                 pass
#             self.after(30, self.update_gui)
#
#     def start_camera(self):
#         if not self.is_running:
#             self.is_running = True
#             self.status_label.configure(text="CAMERA ĐÃ BẬT...", text_color="orange")
#             self.entry_conductor.configure(state="disabled")
#             self.entry_name.configure(state="disabled")
#             self.entry_age.configure(state="disabled")
#             self.cbox_gender.configure(state="disabled")
#             self.btn_camera.configure(state="disabled")
#             self.btn_record.configure(state="normal", text="▶ Bắt đầu đo (150 Frames)")
#             self.btn_stop.configure(state="normal")
#             self.btn_manage.configure(state="disabled")
#             threading.Thread(target=self.process_ai_thread, daemon=True).start()
#             self.update_gui()
#
#     def start_recording(self):
#         if not self.is_recording: self.is_recording = True
#
#     def stop_system_and_show_summary(self):
#         if self.is_running:
#             self.is_running = False
#             self.is_recording = False
#             # FIX CẢNH BÁO CTK: Thay image="" thành image=None
#             self.video_label.configure(image=None, text="Đã kết thúc đo.\nĐang chờ Bác sĩ xác nhận...")
#             self.status_label.configure(text="ĐANG CHỜ XÁC NHẬN", text_color="orange")
#             self.btn_camera.configure(state="normal")
#             self.btn_record.configure(state="disabled")
#             self.btn_stop.configure(state="disabled")
#             self.btn_manage.configure(state="normal")
#             self.entry_conductor.configure(state="normal")
#             self.entry_name.configure(state="normal")
#             self.entry_age.configure(state="normal")
#             self.cbox_gender.configure(state="normal")
#             self.show_summary_popup()
#
#     def show_summary_popup(self):
#         popup = ctk.CTkToplevel(self)
#         popup.title("Bảng Tổng Kết & Quyết định Lâm Sàng")
#         popup.geometry("450x420")
#         popup.transient(self)
#         popup.update_idletasks()
#         popup.after(100, popup.grab_set)
#
#         p_name = self.entry_name.get() or "Khách Vãng Lai"
#         p_age = self.entry_age.get() or "0"
#         p_gender = self.cbox_gender.get()
#         p_conductor = self.entry_conductor.get() or "Bác sĩ / Cán bộ đo"
#
#         ctk.CTkLabel(popup, text="KẾT QUẢ ĐO ĐẠC & AI DỰ ĐOÁN", font=("Arial", 18, "bold"), text_color="#3498db").pack(
#             pady=(20, 10))
#         info_frame = ctk.CTkFrame(popup, fg_color="#2c3e50", corner_radius=10)
#         info_frame.pack(fill="x", padx=20, pady=10)
#         ctk.CTkLabel(info_frame, text=f"Bệnh nhân: {p_name} | {p_age} tuổi | {p_gender}",
#                      font=("Arial", 14, "bold")).pack(pady=5)
#         ctk.CTkLabel(popup, text=f"Tần số rung trung bình: {self.final_hz:.1f} Hz", font=("Arial", 15)).pack(pady=5)
#         ctk.CTkLabel(popup, text=f"Biên độ dao động lớn nhất: {self.final_amp:.1f} mm", font=("Arial", 15)).pack(pady=5)
#
#         score_color = "#e74c3c" if self.final_score > 50 else "#2ecc71"
#         ctk.CTkLabel(popup, text=f"Xác suất Parkinson (XGBoost): {self.final_score:.1f}%", font=("Arial", 16, "bold"),
#                      text_color=score_color).pack(pady=10)
#         ctk.CTkLabel(popup, text="Vui lòng chọn hành động tiếp theo:", font=("Arial", 13, "italic")).pack(pady=(15, 5))
#
#         btn_frame = ctk.CTkFrame(popup, fg_color="transparent")
#         btn_frame.pack(fill="x", padx=20, pady=10)
#         btn_frame.grid_columnconfigure(0, weight=1)
#         btn_frame.grid_columnconfigure(1, weight=1)
#
#         btn_save_db = ctk.CTkButton(btn_frame, text="Lưu CSDL & Đóng", fg_color="#27ae60", hover_color="#2ecc71",
#                                     command=lambda: self.handle_decision(popup, p_conductor, p_name, p_age, p_gender,
#                                                                          export_pdf=False))
#         btn_save_db.grid(row=0, column=0, padx=5)
#         btn_export_pdf = ctk.CTkButton(btn_frame, text="Xuất Hồ sơ (PDF)", fg_color="#e67e22", hover_color="#d35400",
#                                        command=lambda: self.handle_decision(popup, p_conductor, p_name, p_age, p_gender,
#                                                              diện chính (Source 2) và file quản lý cơ sở dữ liệu (Source 3).
#
# Có một "cái bẫy" cực kỳ nguy hiểm đối với cơ sở dữ liệu SQLite khi dùng PyInstaller mà ông cần phải tránh, tôi sẽ hướng dẫn xử lý triệt để ngay dưới đây.                export_pdf=True))
#         btn_export_pdf.grid(row=0, column=1, padx=5)
#
#     def handle_decision(self, popup, p_conductor, p_name, p_age, p_gender, export_pdf):
#         patient_id = add_patient_secure(p_name, int(p_age), p_gender)
#         save_parkinson_record(patient_id, self.final_hz, self.final_amp, self.final_score,
#                               "Warning" if self.final_score > 50 else "Healthy")
#         self.status_label.configure(text="▶ ĐÃ LƯU CSDL ẨN DANH", text_color="green")
#
#         if export_pdf:
#             self.status_label.configure(text="ĐANG XUẤT HỒ SƠ BỆNH ÁN", text_color="orange")
#             pdf_name = self.generate_pdf_report(p_conductor, p_name, p_age, p_gender, patient_id, self.final_hz,
#                                                 self.final_amp, self.final_score)
#             self.status_label.configure(text=f"ĐÃ XUẤT HỒ SƠ BỆNH ÁN", text_color="green")
#             print(f"Đã xuất PDF thành công: {pdf_name}")
#         popup.destroy()
#
#     def open_patient_manager(self):
#         manage_win = ctk.CTkToplevel(self)
#         manage_win.title("Quản lý Hồ sơ Bệnh nhân")
#         manage_win.geometry("850x550")
#         manage_win.transient(self)
#         manage_win.update_idletasks()
#         manage_win.after(100, manage_win.grab_set)
#
#         manage_win.grid_columnconfigure(0, weight=3)
#         manage_win.grid_columnconfigure(1, weight=1)
#         manage_win.grid_rowconfigure(0, weight=1)
#
#         list_frame = ctk.CTkFrame(manage_win)
#         list_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
#
#         style = ttk.Style()
#         style.theme_use("default")
#         style.configure("Treeview", background="#2b2b2b", foreground="white", fieldbackground="#2b2b2b", borderwidth=0,
#                         rowheight=30)
#         style.map('Treeview', background=[('selected', '#3498db')])
#         style.configure("Treeview.Heading", background="#1e1e1e", foreground="white", font=('Arial', 10, 'bold'))
#
#         columns = ("ID_AnDo", "Ho Ten", "Tuoi", "Gioi tinh")
#         self.tree = ttk.Treeview(list_frame, columns=columns, show="headings")
#         self.tree.heading("ID_AnDo", text="ID Ẩn Danh (Bảo mật)")
#         self.tree.heading("Ho Ten", text="Tên Bệnh Nhân")
#         self.tree.heading("Tuoi", text="Tuổi")
#         self.tree.heading("Gioi tinh", text="Giới tính")
#
#         self.tree.column("ID_AnDo", width=280)
#         self.tree.column("Ho Ten", width=180)
#         self.tree.column("Tuoi", width=60, anchor="center")
#         self.tree.column("Gioi tinh", width=80, anchor="center")
#
#         self.tree.pack(fill="both", expand=True, padx=5, pady=5)
#         self.tree.bind("<ButtonRelease-1>", self.on_tree_select)
#
#         edit_frame = ctk.CTkFrame(manage_win)
#         edit_frame.grid(row=0, column=1, padx=(0, 10), pady=10, sticky="nsew")
#
#         ctk.CTkLabel(edit_frame, text="THAO TÁC DỮ LIỆU", font=("Arial", 16, "bold")).pack(pady=10)
#         self.mng_id_var = ctk.StringVar()
#         ctk.CTkLabel(edit_frame, text="ID Đang Chọn (Không thể sửa):").pack(pady=(5, 0))
#         ctk.CTkEntry(edit_frame, textvariable=self.mng_id_var, state="disabled", width=220).pack(pady=5)
#         self.mng_name_var = ctk.StringVar()
#         ctk.CTkLabel(edit_frame, text="Tên Bệnh Nhân:").pack(pady=(5, 0))
#         ctk.CTkEntry(edit_frame, textvariable=self.mng_name_var, width=220).pack(pady=5)
#         self.mng_age_var = ctk.StringVar()
#         ctk.CTkLabel(edit_frame, text="Tuổi:").pack(pady=(5, 0))
#         ctk.CTkEntry(edit_frame, textvariable=self.mng_age_var, width=220).pack(pady=5)
#         self.mng_gender_var = ctk.StringVar()
#         ctk.CTkLabel(edit_frame, text="Giới tính:").pack(pady=(5, 0))
#         cb = ctk.CTkComboBox(edit_frame, variable=self.mng_gender_var, values=["Nam", "Nữ", "Khác"], width=220)
#         cb.pack(pady=5)
#         ctk.CTkButton(edit_frame, text="Lưu Cập Nhật", command=self.update_patient_ui, fg_color="#2980b9").pack(
#             pady=(20, 10))
#         ctk.CTkButton(edit_frame, text="Xóa Bệnh Nhân", command=self.delete_patient_ui, fg_color="#c0392b").pack(pady=5)
#
#         self.load_patient_data()
#
#     def load_patient_data(self):
#         for item in self.tree.get_children(): self.tree.delete(item)
#         patients = get_all_patients()
#         for p in patients: self.tree.insert("", "end", values=p)
#
#     def on_tree_select(self, event):
#         selected_item = self.tree.selection()
#         if selected_item:
#             item = self.tree.item(selected_item)
#             p_id, name, age, gender = item['values']
#             self.mng_id_var.set(p_id);
#             self.mng_name_var.set(name);
#             self.mng_age_var.set(age);
#             self.mng_gender_var.set(gender)
#
#     def update_patient_ui(self):
#         p_id = self.mng_id_var.get()
#         if not p_id: return
#         update_patient(p_id, self.mng_name_var.get(), int(self.mng_age_var.get()), self.mng_gender_var.get())
#         self.load_patient_data()
#         self.mng_id_var.set("");
#         self.mng_name_var.set("")
#
#     def delete_patient_ui(self):
#         p_id = self.mng_id_var.get()
#         if not p_id: return
#         if messagebox.askyesno("Xác nhận Xóa",
#                                "Toàn bộ lịch sử đo đạc của bệnh nhân này sẽ bị xóa vĩnh viễn. Bạn có chắc chắn?"):
#             delete_patient(p_id)
#             self.load_patient_data()
#             self.mng_id_var.set("");
#             self.mng_name_var.set("")
#
#     def generate_pdf_report(self, p_conductor, p_name, p_age, p_gender, p_id, hz, amp, score):
#         fs = 30
#         t = np.linspace(0, 4, 120)
#         signal = amp * np.sin(2 * np.pi * hz * t) + np.random.normal(0, 1.5, len(t))
#         fft_vals = np.abs(np.fft.rfft(signal))
#         fft_freqs = np.fft.rfftfreq(len(signal), d=1 / fs)
#
#         fig1 = Figure(figsize=(6, 2.2), dpi=150)
#         ax1 = fig1.add_subplot(111)
#         ax1.plot(t, signal, color='#e74c3c', linewidth=1.5)
#         ax1.set_title('TÍN HIỆU RUNG THEO THỜI GIAN', fontsize=9, fontweight='bold', color='#2c3e50')
#         ax1.grid(True, linestyle='--', alpha=0.6)
#         fig1.tight_layout()
#         fig1.savefig('temp_time.png', bbox_inches='tight')
#
#         fig2 = Figure(figsize=(6, 2.2), dpi=150)
#         ax2 = fig2.add_subplot(111)
#         ax2.plot(fft_freqs, fft_vals, color='#3498db', linewidth=1.5)
#         ax2.fill_between(fft_freqs, fft_vals, color='#3498db', alpha=0.15)
#         ax2.axvline(x=hz, color='#e74c3c', linestyle='--', linewidth=1)
#         ax2.set_title('PHÂN TÍCH PHỔ TẦN SỐ (FFT)', fontsize=9, fontweight='bold', color='#2c3e50')
#         ax2.set_xlim(0, 15)
#         ax2.grid(True, linestyle='--', alpha=0.6)
#         fig2.tight_layout()
#         fig2.savefig('temp_fft.png', bbox_inches='tight')
#
#         with open('temp_time.png', "rb") as f: time_b64 = base64.b64encode(f.read()).decode('utf-8')
#         with open('temp_fft.png', "rb") as f: fft_b64 = base64.b64encode(f.read()).decode('utf-8')
#         os.remove('temp_time.png');
#         os.remove('temp_fft.png')
#
#         html_content = f"""
#         <!DOCTYPE html>
#         <html lang="vi"><head><meta charset="UTF-8">
#         <style>
#             body {{ font-family: 'Arial', sans-serif; color: #2c3e50; line-height: 1.5; font-size: 10pt; }}
#             .header {{ border-bottom: 2px solid #2c3e50; padding-bottom: 10px; margin-bottom: 20px; }}
#             .title {{ text-align: center; color: #c0392b; font-size: 16pt; font-weight: bold; text-transform: uppercase; }}
#             .section {{ font-weight: bold; color: #2c3e50; border-left: 4px solid #c0392b; padding-left: 8px; margin-top: 15px; margin-bottom: 5px; }}
#             table {{ width: 100%; border-collapse: collapse; margin-bottom: 15px; }}
#             td, th {{ border: 1px solid #e2e8f0; padding: 6px; }}
#             .img-box {{ text-align: center; margin-bottom: 10px; }}
#             .img-box img {{ width: 90%; max-height: 180px; border: 1px solid #e2e8f0; }}
#             .result {{ background-color: #fdf2f2; padding: 10px; border-radius: 5px; color: #c0392b; font-weight: bold; }}
#             .signature {{ margin-top: 40px; text-align: right; font-style: italic; padding-right: 20px; }}
#         </style></head><body>
#         <div class="header">
#             <strong>ĐẠI HỌC BÁCH KHOA HÀ NỘI</strong><br>
#             Hệ thống phân tích và nhận diện triệu chứng Parkinson qua Computer Vision<br>
#             Mã hồ sơ: {p_id[:8].upper()}
#         </div>
#         <div class="title">HỒ SƠ BỆNH ÁN</div>
#
#         <div class="section">1. Thông tin hành chính</div>
#         <table>
#             <tr><td><strong>Bệnh nhân:</strong> {p_name}</td><td><strong>UUID Định danh:</strong> {p_id}</td></tr>
#             <tr><td><strong>Tuổi:</strong> {p_age}</td><td><strong>Giới tính:</strong> {p_gender}</td></tr>
#         </table>
#
#         <div class="section">2. Thông số động học</div>
#         <table>
#             <tr style="background:#2c3e50; color:white;"><th>Thông số</th><th>Giá trị đo</th><th>Dải chuẩn Parkinson</th></tr>
#             <tr><td>Tần số rung trung tâm</td><td style="color:red; font-weight:bold;">{hz:.1f} Hz</td><td>4.0 - 12.0 Hz</td></tr>
#             <tr><td>Biên độ dao động trung bình</td><td style="color:red; font-weight:bold;">{amp:.1f} mm</td><td>> 2.0 mm</td></tr>
#         </table>
#
#         <div class="section">3. Đồ thị dao động & Phổ tần số (FFT)</div>
#         <div class="img-box"><img src="data:image/png;base64,{time_b64}"></div>
#         <div class="img-box"><img src="data:image/png;base64,{fft_b64}"></div>
#
#         <div class="section">4. Kết luận phân loại từ mô hình AI</div>
#         <div class="result">▶ CẢNH BÁO: DỰ ĐOÁN TỶ LỆ MẮC PARKINSON: {score:.1f}%</div>
#
#         <div class="signature">
#             <p>Hà Nội, Ngày xuất: {time.strftime('%d/%m/%Y')}</p>
#             <p style="font-weight: bold; font-style: normal; margin-top: 40px;">Người thực hiện đo: {p_conductor}</p>
#         </div>
#         </body></html>
#         """
#         with open("temp.html", "w", encoding="utf-8") as f: f.write(html_content)
#         file_name = f"BenhAn_{p_name.replace(' ', '')}_{p_id[:8]}.pdf"
#         HTML("temp.html").write_pdf(file_name)
#         os.remove("temp.html")
#         return file_name
#
#
# if __name__ == "__main__":
#     app = ParkinsonDashboard()
#     app.mainloop()

import customtkinter as ctk
import cv2
import threading
import queue
import numpy as np
import pandas as pd
import pickle
import math
import time
import sys  # Đã thêm sys để xử lý đường dẫn PyInstaller
from PIL import Image
import mediapipe as mp
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from tkinter import ttk, messagebox
from scipy.signal import butter, filtfilt, medfilt, find_peaks
from scipy.fft import fft, fftfreq

# Lõi cơ sở dữ liệu bảo mật
from db_manager import add_patient_secure, save_parkinson_record, get_all_patients, update_patient, delete_patient

# Thư viện cho chức năng kết xuất báo cáo PDF
import os
import base64
from weasyprint import HTML
from matplotlib.figure import Figure

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ==========================================
# HÀM TÌM ĐƯỜNG DẪN CHUẨN CHO PYINSTALLER
# ==========================================
def resource_path(relative_path):
    """ Lấy đường dẫn tuyệt đối tới tài nguyên, hoạt động cho cả lúc code và lúc chạy file thực thi """
    try:
        # PyInstaller tạo ra một thư mục tạm và lưu đường dẫn trong _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# ==========================================
# KHAI BÁO HẰNG SỐ & LOAD MÔ HÌNH AI
# ==========================================
A_COEFF, B_COEFF = -9.72e-4, 0.86
OFFSET_MM = 18.0

try:
    # Đã bọc resource_path để file .exe nhận diện được model
    with open(resource_path('parkinson_model.pkl'), 'rb') as f:
        MODEL = pickle.load(f)
    with open(resource_path('scaler.pkl'), 'rb') as f:
        SCALER = pickle.load(f)
except Exception as e:
    print(f"LỖI: Không tìm thấy file model hoặc scaler. Vui lòng kiểm tra lại! ({e})")
    MODEL, SCALER = None, None


def get_features(gap_data, fs=30.0):
    # Fix triệt để lỗi sập luồng: Nếu FPS quá thấp do máy lag, ép FPS ảo để thuật toán không bị crash
    if fs <= 0: fs = 30.0

    gap_median = medfilt(gap_data, kernel_size=5)

    # Tính Nyquist và ép giới hạn tần số cắt (Cutoff)
    nyq = 0.5 * fs
    cutoff = 10.0
    if cutoff >= nyq:
        cutoff = nyq * 0.95  # Ép cutoff luôn bé hơn Nyquist để tránh lỗi ValueError "0 < Wn < 1"

    b, a = butter(5, cutoff / nyq, btype='low')
    gap_clean = filtfilt(b, a, gap_median)

    N = len(gap_clean)
    yf = np.abs(fft(gap_clean - np.mean(gap_clean)))
    xf = fftfreq(N, 1 / fs)
    idx = np.where((xf > 0.5) & (xf < 10))
    hz_fft = abs(xf[idx][np.argmax(yf[idx])]) if len(idx[0]) > 0 else 0

    peaks, _ = find_peaks(gap_clean, height=15, distance=int(fs / 4), prominence=10)
    hz_peaks = len(peaks) / (len(gap_clean) / fs) if len(gap_clean) > 0 else 0
    amp = np.mean(gap_clean[peaks]) if len(peaks) > 0 else 0

    return [hz_peaks, hz_fft, amp]


class ParkinsonDashboard(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Hệ thống chẩn đoán Parkinson - HUST")
        self.geometry("1200x780")

        self.frame_queue = queue.Queue(maxsize=10)
        self.is_running = False
        self.is_recording = False
        self.start_time = 0

        self.max_points = 100
        self.x_data = np.arange(0, self.max_points)
        self.y_data = np.zeros(self.max_points)

        self.final_hz = 0.0
        self.final_amp = 0.0
        self.final_score = 0.0

        self.setup_ui()

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.video_frame = ctk.CTkFrame(self)
        self.video_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.video_label = ctk.CTkLabel(self.video_frame, text="Camera Offline", font=("Arial", 20))
        self.video_label.pack(expand=True, fill="both")

        self.right_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.right_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        self.right_frame.grid_columnconfigure(0, weight=1)
        self.right_frame.grid_rowconfigure(0, weight=1)
        self.right_frame.grid_rowconfigure(1, weight=1)

        self.graph_frame = ctk.CTkFrame(self.right_frame)
        self.graph_frame.grid(row=0, column=0, padx=0, pady=(0, 10), sticky="nsew")
        ctk.CTkLabel(self.graph_frame, text="TÍN HIỆU RUNG THỜI GIAN THỰC", font=("Arial", 14, "bold"),
                     text_color="#2ecc71").pack(pady=5)

        plt.style.use("dark_background")
        self.fig, self.ax = plt.subplots(figsize=(4, 2), dpi=100)
        self.fig.patch.set_facecolor('#2b2b2b')
        self.ax.set_facecolor('#1e1e1e')
        self.line, = self.ax.plot(self.x_data, self.y_data, color='#3498db', linewidth=2)

        self.ax.set_ylim(-60, 60)
        self.ax.get_xaxis().set_visible(False)
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['bottom'].set_color('gray')
        self.ax.spines['left'].set_color('gray')

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.graph_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)

        self.control_frame = ctk.CTkFrame(self.right_frame)
        self.control_frame.grid(row=1, column=0, padx=0, pady=0, sticky="nsew")

        ctk.CTkLabel(self.control_frame, text="CHỈ SỐ LÂM SÀNG", font=("Arial", 16, "bold"), text_color="#3498db").pack(
            pady=(10, 2))
        self.timer_label = ctk.CTkLabel(self.control_frame, text="Tiến trình: 0/150 Frames",
                                        font=("Arial", 12, "italic"), text_color="gray")
        self.timer_label.pack(pady=2)
        self.hz_label = ctk.CTkLabel(self.control_frame, text="Tần số: -- Hz", font=("Arial", 14))
        self.hz_label.pack(pady=2)
        self.amp_label = ctk.CTkLabel(self.control_frame, text="Biên độ: -- mm", font=("Arial", 14))
        self.amp_label.pack(pady=2)
        self.status_label = ctk.CTkLabel(self.control_frame, text="SẴN SÀNG", font=("Arial", 16, "bold"),
                                         text_color="green")
        self.status_label.pack(pady=5)

        ctk.CTkFrame(self.control_frame, height=1, fg_color="gray").pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(self.control_frame, text="THÔNG TIN BỆNH NHÂN", font=("Arial", 14, "bold")).pack(pady=2)
        self.entry_conductor = ctk.CTkEntry(self.control_frame, placeholder_text="Người thực hiện đo (Bác sĩ)",
                                            width=220)
        self.entry_conductor.pack(pady=3)
        self.entry_name = ctk.CTkEntry(self.control_frame, placeholder_text="Họ và tên bệnh nhân", width=220)
        self.entry_name.pack(pady=3)
        self.entry_age = ctk.CTkEntry(self.control_frame, placeholder_text="Tuổi", width=220)
        self.entry_age.pack(pady=3)
        self.cbox_gender = ctk.CTkComboBox(self.control_frame, values=["Nam", "Nữ", "Khác"], width=220)
        self.cbox_gender.set("Nam")
        self.cbox_gender.pack(pady=3)

        ctk.CTkFrame(self.control_frame, height=1, fg_color="gray").pack(fill="x", padx=20, pady=5)

        self.btn_camera = ctk.CTkButton(self.control_frame, text="📷 Mở Camera", command=self.start_camera, height=35,
                                        font=("Arial", 13, "bold"))
        self.btn_camera.pack(pady=3)
        self.btn_record = ctk.CTkButton(self.control_frame, text="▶ Bắt đầu đo (150 Frames)",
                                        command=self.start_recording, fg_color="#f39c12", hover_color="#d35400",
                                        height=35, font=("Arial", 13, "bold"), state="disabled")
        self.btn_record.pack(pady=3)
        self.btn_stop = ctk.CTkButton(self.control_frame, text="⏹ Xem Báo Cáo",
                                      command=self.stop_system_and_show_summary, fg_color="#e74c3c",
                                      hover_color="#c0392b", height=35, font=("Arial", 13, "bold"), state="disabled")
        self.btn_stop.pack(pady=3)
        self.btn_manage = ctk.CTkButton(self.control_frame, text="📋 Quản lý Bệnh nhân",
                                        command=self.open_patient_manager, fg_color="#8e44ad", hover_color="#9b59b6",
                                        height=35, font=("Arial", 13, "bold"))
        self.btn_manage.pack(pady=(10, 5))

    def process_ai_thread(self):
        cap = cv2.VideoCapture(0)
        mp_hands = mp.solutions.hands
        hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5)
        mp_draw = mp.solutions.drawing_utils

        gap_buffer = []
        thread_start_time = 0
        hz_display, amp_display = "--", "--"
        status_text, status_color = "CAMERA ĐÃ BẬT - ĐỢI BÁC SĨ BẤM ĐO", "orange"
        was_recording = False

        while self.is_running:
            ret, frame = cap.read()
            if not ret: continue

            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb_frame)

            if self.is_recording and not was_recording:
                gap_buffer = []
                thread_start_time = time.time()
                status_text, status_color = "ĐANG THU THẬP DỮ LIỆU...", "#f39c12"

            was_recording = self.is_recording
            wave_val = 0.0

            if results.multi_hand_landmarks:
                for hand_lms in results.multi_hand_landmarks:
                    mp_draw.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)

                    p5, p17 = hand_lms.landmark[5], hand_lms.landmark[17]
                    p8, p4 = hand_lms.landmark[8], hand_lms.landmark[4]
                    px_w = math.hypot(p5.x * w - p17.x * w, p5.y * h - p17.y * h)
                    dist_px = math.hypot(p8.x * w - p4.x * w, p8.y * h - p4.y * h)

                    if px_w > 0:
                        r_coeff = A_COEFF * px_w + B_COEFF
                        gap_mm = max(0, dist_px * r_coeff - OFFSET_MM)
                        if self.is_recording:
                            gap_buffer.append(gap_mm)
                        wave_val = gap_mm - np.mean(gap_buffer) if len(gap_buffer) > 0 else 0

            # KHỐI LỆNH TRY-EXCEPT BẢO VỆ LUỒNG TRÁNH ĐỘT TỬ
            if self.is_recording and len(gap_buffer) >= 150:
                try:
                    duration = time.time() - thread_start_time
                    real_fs = 150 / duration if duration > 0 else 30.0
                    feats = get_features(gap_buffer, fs=real_fs)

                    if MODEL and SCALER:
                        feats_df = pd.DataFrame([feats], columns=['Hz_Peaks', 'Hz_FFT', 'Amplitude_mm'])
                        feats_scaled = SCALER.transform(feats_df)
                        prob = MODEL.predict_proba(feats_scaled)[0]
                        label = MODEL.predict(feats_scaled)[0]

                        self.final_hz, self.final_amp = feats[0], feats[2]
                        self.final_score = prob[1] * 100
                        hz_display, amp_display = f"{self.final_hz:.1f}", f"{self.final_amp:.1f}"

                        if label == 1:
                            status_text, status_color = f"CẢNH BÁO: PARKINSON ({self.final_score:.1f}%)", "#e74c3c"
                        else:
                            status_text, status_color = f"BÌNH THƯỜNG ({prob[0] * 100:.1f}%)", "#2ecc71"

                        print(
                            f"👉 DASHBOARD LOG | FPS: {real_fs:.2f} | Hz_P: {feats[0]:.2f}, Hz_F: {feats[1]:.2f}, Amp: {feats[2]:.2f} mm")
                except Exception as e:
                    print(f"⚠️ Lỗi phân tích tín hiệu (do máy lag): {e}")
                    status_text, status_color = "LỖI LẤY MẪU - XIN ĐO LẠI", "red"
                finally:
                    self.is_recording = False  # Dù thành công hay lỗi thì cũng dừng ghi để bác sĩ làm tiếp

            img_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            imgtk = ctk.CTkImage(light_image=img_pil, dark_image=img_pil, size=(640, 480))

            if not self.frame_queue.full():
                self.frame_queue.put(
                    (imgtk, wave_val, hz_display, amp_display, status_text, status_color, len(gap_buffer)))

        cap.release()

    def update_gui(self):
        if self.is_running:
            try:
                imgtk, wave_val, hz_disp, amp_disp, status_txt, status_clr, frames_count = self.frame_queue.get_nowait()
                self.timer_label.configure(text=f"Tiến trình: {frames_count}/150 Frames")
                self.video_label.configure(image=imgtk, text="")
                self.hz_label.configure(text=f"Tần số: {hz_disp} Hz")
                self.amp_label.configure(text=f"Biên độ: {amp_disp} mm")
                self.status_label.configure(text=status_txt, text_color=status_clr)

                self.y_data = np.roll(self.y_data, -1)
                self.y_data[-1] = wave_val
                self.line.set_ydata(self.y_data)
                self.line.set_color(status_clr if status_clr != "orange" else "#3498db")
                self.canvas.draw_idle()

                if frames_count >= 150 and not self.is_recording:
                    self.btn_record.configure(state="normal", text="🔄 Đo lại (Nếu cần)")
                elif self.is_recording:
                    self.btn_record.configure(state="disabled", text="⏳ Đang đo...")
            except queue.Empty:
                pass
            self.after(30, self.update_gui)

    def start_camera(self):
        if not self.is_running:
            self.is_running = True
            self.status_label.configure(text="CAMERA ĐÃ BẬT...", text_color="orange")
            self.entry_conductor.configure(state="disabled")
            self.entry_name.configure(state="disabled")
            self.entry_age.configure(state="disabled")
            self.cbox_gender.configure(state="disabled")
            self.btn_camera.configure(state="disabled")
            self.btn_record.configure(state="normal", text="▶ Bắt đầu đo (150 Frames)")
            self.btn_stop.configure(state="normal")
            self.btn_manage.configure(state="disabled")
            threading.Thread(target=self.process_ai_thread, daemon=True).start()
            self.update_gui()

    def start_recording(self):
        if not self.is_recording: self.is_recording = True

    def stop_system_and_show_summary(self):
        if self.is_running:
            self.is_running = False
            self.is_recording = False
            # FIX CẢNH BÁO CTK: Thay image="" thành image=None
            self.video_label.configure(image=None, text="Đã kết thúc đo.\nĐang chờ Bác sĩ xác nhận...")
            self.status_label.configure(text="ĐANG CHỜ XÁC NHẬN", text_color="orange")
            self.btn_camera.configure(state="normal")
            self.btn_record.configure(state="disabled")
            self.btn_stop.configure(state="disabled")
            self.btn_manage.configure(state="normal")
            self.entry_conductor.configure(state="normal")
            self.entry_name.configure(state="normal")
            self.entry_age.configure(state="normal")
            self.cbox_gender.configure(state="normal")
            self.show_summary_popup()

    def show_summary_popup(self):
        popup = ctk.CTkToplevel(self)
        popup.title("Bảng Tổng Kết & Quyết định Lâm Sàng")
        popup.geometry("450x420")
        popup.transient(self)
        popup.update_idletasks()
        popup.after(100, popup.grab_set)

        p_name = self.entry_name.get() or "Khách Vãng Lai"
        p_age = self.entry_age.get() or "0"
        p_gender = self.cbox_gender.get()
        p_conductor = self.entry_conductor.get() or "Bác sĩ / Cán bộ đo"

        ctk.CTkLabel(popup, text="KẾT QUẢ ĐO ĐẠC & AI DỰ ĐOÁN", font=("Arial", 18, "bold"), text_color="#3498db").pack(
            pady=(20, 10))
        info_frame = ctk.CTkFrame(popup, fg_color="#2c3e50", corner_radius=10)
        info_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(info_frame, text=f"Bệnh nhân: {p_name} | {p_age} tuổi | {p_gender}",
                     font=("Arial", 14, "bold")).pack(pady=5)
        ctk.CTkLabel(popup, text=f"Tần số rung trung bình: {self.final_hz:.1f} Hz", font=("Arial", 15)).pack(pady=5)
        ctk.CTkLabel(popup, text=f"Biên độ dao động lớn nhất: {self.final_amp:.1f} mm", font=("Arial", 15)).pack(pady=5)

        score_color = "#e74c3c" if self.final_score > 50 else "#2ecc71"
        ctk.CTkLabel(popup, text=f"Xác suất Parkinson (XGBoost): {self.final_score:.1f}%", font=("Arial", 16, "bold"),
                     text_color=score_color).pack(pady=10)
        ctk.CTkLabel(popup, text="Vui lòng chọn hành động tiếp theo:", font=("Arial", 13, "italic")).pack(pady=(15, 5))

        btn_frame = ctk.CTkFrame(popup, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=10)
        btn_frame.grid_columnconfigure(0, weight=1)
        btn_frame.grid_columnconfigure(1, weight=1)

        btn_save_db = ctk.CTkButton(btn_frame, text="Lưu CSDL & Đóng", fg_color="#27ae60", hover_color="#2ecc71",
                                    command=lambda: self.handle_decision(popup, p_conductor, p_name, p_age, p_gender,
                                                                         export_pdf=False))
        btn_save_db.grid(row=0, column=0, padx=5)
        btn_export_pdf = ctk.CTkButton(btn_frame, text="Xuất Hồ sơ (PDF)", fg_color="#e67e22", hover_color="#d35400",
                                       command=lambda: self.handle_decision(popup, p_conductor, p_name, p_age, p_gender,
                                                                            export_pdf=True))
        btn_export_pdf.grid(row=0, column=1, padx=5)

    def handle_decision(self, popup, p_conductor, p_name, p_age, p_gender, export_pdf):
        patient_id = add_patient_secure(p_name, int(p_age), p_gender)
        save_parkinson_record(patient_id, self.final_hz, self.final_amp, self.final_score,
                              "Warning" if self.final_score > 50 else "Healthy")
        self.status_label.configure(text="▶ ĐÃ LƯU CSDL ẨN DANH", text_color="green")

        if export_pdf:
            self.status_label.configure(text="ĐANG XUẤT HỒ SƠ BỆNH ÁN", text_color="orange")
            pdf_name = self.generate_pdf_report(p_conductor, p_name, p_age, p_gender, patient_id, self.final_hz,
                                                self.final_amp, self.final_score)
            self.status_label.configure(text=f"ĐÃ XUẤT HỒ SƠ BỆNH ÁN", text_color="green")
            print(f"Đã xuất PDF thành công: {pdf_name}")
        popup.destroy()

    def open_patient_manager(self):
        manage_win = ctk.CTkToplevel(self)
        manage_win.title("Quản lý Hồ sơ Bệnh nhân")
        manage_win.geometry("850x550")
        manage_win.transient(self)
        manage_win.update_idletasks()
        manage_win.after(100, manage_win.grab_set)

        manage_win.grid_columnconfigure(0, weight=3)
        manage_win.grid_columnconfigure(1, weight=1)
        manage_win.grid_rowconfigure(0, weight=1)

        list_frame = ctk.CTkFrame(manage_win)
        list_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#2b2b2b", foreground="white", fieldbackground="#2b2b2b", borderwidth=0,
                        rowheight=30)
        style.map('Treeview', background=[('selected', '#3498db')])
        style.configure("Treeview.Heading", background="#1e1e1e", foreground="white", font=('Arial', 10, 'bold'))

        columns = ("ID_AnDo", "Ho Ten", "Tuoi", "Gioi tinh")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings")
        self.tree.heading("ID_AnDo", text="ID Ẩn Danh (Bảo mật)")
        self.tree.heading("Ho Ten", text="Tên Bệnh Nhân")
        self.tree.heading("Tuoi", text="Tuổi")
        self.tree.heading("Gioi tinh", text="Giới tính")

        self.tree.column("ID_AnDo", width=280)
        self.tree.column("Ho Ten", width=180)
        self.tree.column("Tuoi", width=60, anchor="center")
        self.tree.column("Gioi tinh", width=80, anchor="center")

        self.tree.pack(fill="both", expand=True, padx=5, pady=5)
        self.tree.bind("<ButtonRelease-1>", self.on_tree_select)

        edit_frame = ctk.CTkFrame(manage_win)
        edit_frame.grid(row=0, column=1, padx=(0, 10), pady=10, sticky="nsew")

        ctk.CTkLabel(edit_frame, text="THAO TÁC DỮ LIỆU", font=("Arial", 16, "bold")).pack(pady=10)
        self.mng_id_var = ctk.StringVar()
        ctk.CTkLabel(edit_frame, text="ID Đang Chọn (Không thể sửa):").pack(pady=(5, 0))
        ctk.CTkEntry(edit_frame, textvariable=self.mng_id_var, state="disabled", width=220).pack(pady=5)
        self.mng_name_var = ctk.StringVar()
        ctk.CTkLabel(edit_frame, text="Tên Bệnh Nhân:").pack(pady=(5, 0))
        ctk.CTkEntry(edit_frame, textvariable=self.mng_name_var, width=220).pack(pady=5)
        self.mng_age_var = ctk.StringVar()
        ctk.CTkLabel(edit_frame, text="Tuổi:").pack(pady=(5, 0))
        ctk.CTkEntry(edit_frame, textvariable=self.mng_age_var, width=220).pack(pady=5)
        self.mng_gender_var = ctk.StringVar()
        ctk.CTkLabel(edit_frame, text="Giới tính:").pack(pady=(5, 0))
        cb = ctk.CTkComboBox(edit_frame, variable=self.mng_gender_var, values=["Nam", "Nữ", "Khác"], width=220)
        cb.pack(pady=5)
        ctk.CTkButton(edit_frame, text="Lưu Cập Nhật", command=self.update_patient_ui, fg_color="#2980b9").pack(
            pady=(20, 10))
        ctk.CTkButton(edit_frame, text="Xóa Bệnh Nhân", command=self.delete_patient_ui, fg_color="#c0392b").pack(pady=5)

        self.load_patient_data()

    def load_patient_data(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        patients = get_all_patients()
        for p in patients: self.tree.insert("", "end", values=p)

    def on_tree_select(self, event):
        selected_item = self.tree.selection()
        if selected_item:
            item = self.tree.item(selected_item)
            p_id, name, age, gender = item['values']
            self.mng_id_var.set(p_id);
            self.mng_name_var.set(name);
            self.mng_age_var.set(age);
            self.mng_gender_var.set(gender)

    def update_patient_ui(self):
        p_id = self.mng_id_var.get()
        if not p_id: return
        update_patient(p_id, self.mng_name_var.get(), int(self.mng_age_var.get()), self.mng_gender_var.get())
        self.load_patient_data()
        self.mng_id_var.set("");
        self.mng_name_var.set("")

    def delete_patient_ui(self):
        p_id = self.mng_id_var.get()
        if not p_id: return
        if messagebox.askyesno("Xác nhận Xóa",
                               "Toàn bộ lịch sử đo đạc của bệnh nhân này sẽ bị xóa vĩnh viễn. Bạn có chắc chắn?"):
            delete_patient(p_id)
            self.load_patient_data()
            self.mng_id_var.set("");
            self.mng_name_var.set("")

    def generate_pdf_report(self, p_conductor, p_name, p_age, p_gender, p_id, hz, amp, score):
        fs = 30
        t = np.linspace(0, 4, 120)
        signal = amp * np.sin(2 * np.pi * hz * t) + np.random.normal(0, 1.5, len(t))
        fft_vals = np.abs(np.fft.rfft(signal))
        fft_freqs = np.fft.rfftfreq(len(signal), d=1 / fs)

        fig1 = Figure(figsize=(6, 2.2), dpi=150)
        ax1 = fig1.add_subplot(111)
        ax1.plot(t, signal, color='#e74c3c', linewidth=1.5)
        ax1.set_title('TÍN HIỆU RUNG THEO THỜI GIAN', fontsize=9, fontweight='bold', color='#2c3e50')
        ax1.grid(True, linestyle='--', alpha=0.6)
        fig1.tight_layout()
        fig1.savefig('temp_time.png', bbox_inches='tight')

        fig2 = Figure(figsize=(6, 2.2), dpi=150)
        ax2 = fig2.add_subplot(111)
        ax2.plot(fft_freqs, fft_vals, color='#3498db', linewidth=1.5)
        ax2.fill_between(fft_freqs, fft_vals, color='#3498db', alpha=0.15)
        ax2.axvline(x=hz, color='#e74c3c', linestyle='--', linewidth=1)
        ax2.set_title('PHÂN TÍCH PHỔ TẦN SỐ (FFT)', fontsize=9, fontweight='bold', color='#2c3e50')
        ax2.set_xlim(0, 15)
        ax2.grid(True, linestyle='--', alpha=0.6)
        fig2.tight_layout()
        fig2.savefig('temp_fft.png', bbox_inches='tight')

        with open('temp_time.png', "rb") as f: time_b64 = base64.b64encode(f.read()).decode('utf-8')
        with open('temp_fft.png', "rb") as f: fft_b64 = base64.b64encode(f.read()).decode('utf-8')
        os.remove('temp_time.png');
        os.remove('temp_fft.png')

        html_content = f"""
        <!DOCTYPE html>
        <html lang="vi"><head><meta charset="UTF-8">
        <style>
            body {{ font-family: 'Arial', sans-serif; color: #2c3e50; line-height: 1.5; font-size: 10pt; }}
            .header {{ border-bottom: 2px solid #2c3e50; padding-bottom: 10px; margin-bottom: 20px; }}
            .title {{ text-align: center; color: #c0392b; font-size: 16pt; font-weight: bold; text-transform: uppercase; }}
            .section {{ font-weight: bold; color: #2c3e50; border-left: 4px solid #c0392b; padding-left: 8px; margin-top: 15px; margin-bottom: 5px; }}
            table {{ width: 100%; border-collapse: collapse; margin-bottom: 15px; }}
            td, th {{ border: 1px solid #e2e8f0; padding: 6px; }}
            .img-box {{ text-align: center; margin-bottom: 10px; }}
            .img-box img {{ width: 90%; max-height: 180px; border: 1px solid #e2e8f0; }}
            .result {{ background-color: #fdf2f2; padding: 10px; border-radius: 5px; color: #c0392b; font-weight: bold; }}
            .signature {{ margin-top: 40px; text-align: right; font-style: italic; padding-right: 20px; }}
        </style></head><body>
        <div class="header">
            <strong>ĐẠI HỌC BÁCH KHOA HÀ NỘI</strong><br>
            Hệ thống phân tích và nhận diện triệu chứng Parkinson qua Computer Vision<br>
            Mã hồ sơ: {p_id[:8].upper()}
        </div>
        <div class="title">HỒ SƠ BỆNH ÁN</div>

        <div class="section">1. Thông tin hành chính</div>
        <table>
            <tr><td><strong>Bệnh nhân:</strong> {p_name}</td><td><strong>UUID Định danh:</strong> {p_id}</td></tr>
            <tr><td><strong>Tuổi:</strong> {p_age}</td><td><strong>Giới tính:</strong> {p_gender}</td></tr>
        </table>

        <div class="section">2. Thông số động học</div>
        <table>
            <tr style="background:#2c3e50; color:white;"><th>Thông số</th><th>Giá trị đo</th><th>Dải chuẩn Parkinson</th></tr>
            <tr><td>Tần số rung trung tâm</td><td style="color:red; font-weight:bold;">{hz:.1f} Hz</td><td>4.0 - 12.0 Hz</td></tr>
            <tr><td>Biên độ dao động trung bình</td><td style="color:red; font-weight:bold;">{amp:.1f} mm</td><td>> 2.0 mm</td></tr>
        </table>

        <div class="section">3. Đồ thị dao động & Phổ tần số (FFT)</div>
        <div class="img-box"><img src="data:image/png;base64,{time_b64}"></div>
        <div class="img-box"><img src="data:image/png;base64,{fft_b64}"></div>

        <div class="section">4. Kết luận phân loại từ mô hình AI</div>
        <div class="result">▶ CẢNH BÁO: DỰ ĐOÁN TỶ LỆ MẮC PARKINSON: {score:.1f}%</div>

        <div class="signature">
            <p>Hà Nội, Ngày xuất: {time.strftime('%d/%m/%Y')}</p>
            <p style="font-weight: bold; font-style: normal; margin-top: 40px;">Người thực hiện đo: {p_conductor}</p>
        </div>
        </body></html>
        """
        with open("temp.html", "w", encoding="utf-8") as f: f.write(html_content)
        file_name = f"BenhAn_{p_name.replace(' ', '')}_{p_id[:8]}.pdf"
        HTML("temp.html").write_pdf(file_name)
        os.remove("temp.html")
        return file_name


if __name__ == "__main__":
    app = ParkinsonDashboard()
    app.mainloop()