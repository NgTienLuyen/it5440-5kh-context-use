"""Agreement for the round-2 audit of the S3 scorer.

Reads the raters' Google Sheets exports (S3_audit_v2_<name>_GoogleSheets.xlsx), checks their row
order against the blank forms as issued (S3_audit_v2_<name>.xlsx), and reads the answer key khoa_bo_cham_v2.csv (copied here from audit_round2_private/ after both raters submitted; its
SHA-256 must match the values recorded in HuongDan_Duyet_vong2.md). Never fills or edits a verdict.
Writes audit_result_v2.json.  Run: python tinh_dong_thuan_v2.py

Provenance (18/12/2026): the raters filled their verdicts in their own Google Sheets (columns STT,
Mã bản ghi, ĐÁNH GIÁ, Mức chắc chắn, Ghi chú, rows in each rater's own shuffled order). The team lead
downloaded them as .xlsx and they are stored unchanged as S3_audit_v2_<name>_GoogleSheets.xlsx.
The export carries no author or self-typed confirmation; this is recorded in the output.

Fix (23/12/2026): the key was hashed on 17/12/2026 on Windows (CRLF line ends), but git stores it with
LF, so on Linux or macOS the check failed although the content is the same. The line ends are now
normalised first and the hash is checked in both forms.
"""
import csv, hashlib, json, os, random, sys
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
KEY_SHA = '2e38c9b30a2e0ffc31f06f8cdaa7f4919ff4fbec08e00796871fb6fbd6c595c0'     # CRLF, as recorded on 17/12/2026
KEY_SHA_LF = '358a9d6a0736d79dfc6048e4201967225cde3f27338868d43b2ae73717f2d135'  # same content with LF
RATERS = {'Thịnh': 'S3_audit_v2_Thịnh_GoogleSheets.xlsx', 'Lâm': 'S3_audit_v2_Lâm_GoogleSheets.xlsx'}
FORMS = {'Thịnh': 'S3_audit_v2_Thịnh.xlsx', 'Lâm': 'S3_audit_v2_Lâm.xlsx'}  # blank forms as issued
MAP = {'đúng': True, 'dung': True, 'sai': False}

sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
key_path = os.path.join(HERE, 'khoa_bo_cham_v2.csv')
if not os.path.exists(key_path):
    sys.exit('Chưa có khoa_bo_cham_v2.csv: chỉ chép khóa vào đây sau khi cả hai người đã nộp phiếu.')
key_lf = open(key_path, 'rb').read().replace(b'\r\n', b'\n')
if (hashlib.sha256(key_lf.replace(b'\n', b'\r\n')).hexdigest(), hashlib.sha256(key_lf).hexdigest()) != (KEY_SHA, KEY_SHA_LF):
    sys.exit('Mã băm của khóa không khớp với mã ghi trong HuongDan_Duyet_vong2.md.')
key = {r['code']: r for r in csv.DictReader(open(key_path, encoding='utf8'))}


def read(path):
    """Read verdicts by column header: works for the issued form (sheet Duyet) and the Google Sheets export."""
    wb = load_workbook(path)
    ws = wb['Duyet'] if 'Duyet' in wb.sheetnames else wb.worksheets[0]
    head = [str(c.value or '').strip().lower() for c in ws[1]]
    col = lambda prefix: next(i for i, h in enumerate(head) if h.startswith(prefix))
    ic, iv, isure, inote = col('mã bản ghi'), col('đánh giá'), col('mức chắc chắn'), col('ghi chú')
    out, order = {}, []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r[ic]:
            continue
        order.append(r[ic])
        out[r[ic]] = dict(v=MAP.get(str(r[iv] or '').strip().lower()), sure=str(r[isure] or '').strip(),
                          note=str(r[inote] or '').strip())
    info = {row[0]: row[1] for row in wb['Thong tin'].iter_rows(values_only=True)} if 'Thong tin' in wb.sheetnames else {}
    return out, info, order


def form_order(fn):
    return [r[1] for r in load_workbook(os.path.join(HERE, fn))['Duyet'].iter_rows(min_row=2, values_only=True)]


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def boot_ci(a, b, reps=10000, seed=7):
    rng, n, ks = random.Random(seed), len(a), []
    for _ in range(reps):
        idx = [rng.randrange(n) for _ in range(n)]
        aa, bb = [a[i] for i in idx], [b[i] for i in idx]
        if len(set(aa)) > 1 or len(set(bb)) > 1:
            ks.append(kappa(aa, bb))
    ks.sort()
    return [round(ks[int(0.025 * len(ks))], 3), round(ks[int(0.975 * len(ks)) - 1], 3)]


R, files = {}, {}
for name, fn in RATERS.items():
    p = os.path.join(HERE, fn)
    R[name], info, order = read(p)
    files[name] = dict(file=fn, sha256=sha(p), xac_nhan=info.get('Xác nhận của người duyệt (tự gõ họ tên)'),
                       ngay=info.get('Ngày hoàn thành (tự gõ)'),
                       order_matches_issued_form=order == form_order(FORMS[name]),
                       provenance='Google Sheets của người duyệt, nhóm trưởng tải về .xlsx ngày 18/12/2026; '
                                  'tệp xuất không có thông tin tác giả hay xác nhận tự gõ')
    miss = [c for c in key if R[name].get(c, {}).get('v') is None]
    if miss:
        sys.exit(f'{name} chưa điền đủ: {miss}')

codes = sorted(key)
auto = [key[c]['auto_correct'] == 'True' for c in codes]
t = [R['Thịnh'][c]['v'] for c in codes]
l = [R['Lâm'][c]['v'] for c in codes]
agree = lambda a, b: sum(x == y for x, y in zip(a, b))


def pair(a, b):
    return dict(agree=agree(a, b), n=len(a), kappa=round(kappa(a, b), 3), kappa_ci95=boot_ci(a, b))


by_stratum = {}
for st in sorted({key[c]['stratum'] for c in codes}):
    ix = [i for i, c in enumerate(codes) if key[c]['stratum'] == st]
    by_stratum[st] = dict(n=len(ix), thinh_vs_scorer=agree([t[i] for i in ix], [auto[i] for i in ix]),
                          lam_vs_scorer=agree([l[i] for i in ix], [auto[i] for i in ix]),
                          raters_agree=agree([t[i] for i in ix], [l[i] for i in ix]))
res = dict(
    files=files, key_sha256=KEY_SHA, key_sha256_lf=KEY_SHA_LF, n=len(codes),
    rater_vs_rater=pair(t, l), thinh_vs_scorer=pair(t, auto), lam_vs_scorer=pair(l, auto),
    by_stratum=by_stratum,
    rater_disagreements=[c for c, x, y in zip(codes, t, l) if x != y],
    scorer_errors_on_consensus=[dict(code=c, item_id=key[c]['item_id'], model=key[c]['model'], scorer=a, raters=x)
                                for c, x, y, a in zip(codes, t, l, auto) if x == y and x != a],
    unsure={n: [c for c in codes if R[n][c]['sure'].lower().startswith('phân')] for n in R},
)
json.dump(res, open(os.path.join(HERE, 'audit_result_v2.json'), 'w', encoding='utf8'), indent=1, ensure_ascii=False)
print(json.dumps(res, ensure_ascii=False, indent=1))
