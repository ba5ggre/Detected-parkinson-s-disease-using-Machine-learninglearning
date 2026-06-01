import matplotlib.pyplot as plt

# ==========================================
# DỮ LIỆU BLOCK SIZE 64x64 (CHỈ LUỒNG VÀ SPEEDUP)
# ==========================================
threads = [1, 2, 4, 8]
speedup = [1.0, 1.78, 2.32, 2.82]

# Bắt đầu vẽ
plt.figure(figsize=(8, 5))

# Vẽ đường Speedup
plt.plot(threads, speedup, marker='o', color='#d9534f', linewidth=2.5, linestyle='-', markersize=8)

# Trang trí trục và tiêu đề
plt.title('Tốc độ tăng tốc (Speedup) - Block 64x64', fontsize=14, fontweight='bold', pad=15)
plt.xlabel('Số lượng luồng (Threads)', fontsize=12)
plt.ylabel('Speedup (Lần)', fontsize=12)

# Căn chỉnh nấc trục X chỉ hiện 1, 2, 4, 8
plt.xticks(threads)

# Thêm lưới
plt.grid(True, linestyle='--', alpha=0.6)

# Lưu ảnh
filename = 'Speedup_64x64.png'
plt.tight_layout()
plt.savefig(filename, dpi=300)
print(f"Đã vẽ xong! Ảnh được lưu tại: {filename}")

plt.show()