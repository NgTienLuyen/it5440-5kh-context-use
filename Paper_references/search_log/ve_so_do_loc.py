import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams['font.family'] = 'Times New Roman'
fig, ax = plt.subplots(figsize=(7.0, 6.6), dpi=200)
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis('off')

INK = '#1f1f1f'; MAIN = '#eef2f7'; SIDE = '#f7f7f7'

def box(x, y, w, h, text, fc, bold_first=False, fs=10):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.3,rounding_size=1.2',
                                fc=fc, ec=INK, lw=0.8))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=INK,
            linespacing=1.35, wrap=True)

def arrow(x1, y1, x2, y2):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='-|>', lw=0.9, color=INK, shrinkA=0, shrinkB=0))

mx, mw, h = 1, 49, 11
sx, sw = 57, 42
ys = [86, 64, 42, 20]
main = [
    'Nhận diện: 8 truy vấn trên OpenAlex,\n100 kết quả đầu mỗi truy vấn (17/12/2026)\nn = 800',
    'Bản ghi duy nhất\nn = 786',
    'Chưa có trong danh mục tham khảo\nn = 766',
    'Sàng lọc theo tên và tóm tắt (vòng 1)\nn = 226',
]
side = [
    'Loại trùng (DOI hoặc tên)\nn = 14',
    'Đã có trong danh mục tham khảo\nn = 20',
    'Ngoài phạm vi vòng 1 (không tính là loại):\nchỉ ở 1 truy vấn, ngoài top 30 mọi truy vấn\nn = 540',
    'Loại ở vòng 1   n = 123\nE1 = 42 · E2 = 57 · E3 = 18 · E4 = 6',
]
for y, t in zip(ys, main):
    box(mx, y, mw, h, t, MAIN)
for y, t in zip(ys, side):
    box(sx, y + 0.5, sw, h - 1, t, SIDE, fs=8.8)
    arrow(mx + mw + 0.6, y + h / 2, sx - 0.6, y + h / 2)
for a, b in zip(ys[:-1], ys[1:]):
    arrow(mx + mw / 2, a - 0.6, mx + mw / 2, b + h + 0.6)
# final box
box(mx, 1, mw, 11, 'Qua sàng lọc tên và tóm tắt\nn = 103\n(chưa đọc toàn văn)', '#e3ecdf')
arrow(mx + mw / 2, ys[-1] - 0.6, mx + mw / 2, 12.6)
fig.savefig(sys.argv[1], bbox_inches='tight', pad_inches=0.05)
