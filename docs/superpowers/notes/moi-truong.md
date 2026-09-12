# Ghi chep moi truong

Ngay kiem chung: 2026-09-13
Ket qua: **SAN SANG**

## Phien ban dang dung

| Thanh phan | Phien ban | Ghi chu |
|---|---|---|
| Python | 3.14.7 | goi qua `py -3.14`, khong co tren PATH |
| yt-dlp | 2026.8.19 | dat yeu cau toi thieu cua ke hoach |
| yt-dlp-getpot-wpc | 1.1.2 | nap OK sau khi va nodriver |
| ffmpeg | 9.0.1 essentials (gyan.dev) | `ffmpeg/ffmpeg.exe` trong du an |
| Node.js | v24.18.1 | dung lam JS runtime cho yt-dlp |

## Trinh duyet

Chrome, Brave, Edge deu co. Provider dung Chrome mac dinh, chay tot,
khong can dat `WPC_BROWSER_PATH`.

## Ba van de da phat hien va xu ly

### 1. nodriver 0.50.3 khong import duoc (chan PO Token)

`nodriver/cdp/network.py` dong 1345 chua byte `0xb1` (dau `±` ma hoa cp1252)
trong mot dong chu thich, nhung file khong khai bao encoding theo PEP 263.
Python 3 mac dinh doc ma nguon la UTF-8 nen file nay **khong bao gio** import
duoc - loi nay khong rieng gi Python 3.14.

Hau qua: `yt-dlp-getpot-wpc` phu thuoc nodriver nen khong nap duoc, mat PO Token.

0.50.3 la ban moi nhat nen khong co duong nang cap. Xu ly bang
`scripts/fix_nodriver_encoding.py` - chuyen file ve UTF-8 dung nghia,
doi dung mot byte. Script chay lai duoc nhieu lan.

**Phai chay lai script nay sau moi lan `pip install` hoac nang cap nodriver.**

### 2. yt-dlp doi hoi JS runtime

yt-dlp da bo ho tro trich xuat YouTube khi khong co JS runtime, va mac dinh
chi bat `deno`. May nay khong co deno nhung co Node.js v24.18.1, dung duoc
qua co `--js-runtimes node`.

Suy ra cho phan code: `build_ydl_opts` o Task 6 phai dat `js_runtimes`,
neu khong cac ban tai that se dinh dung van de nay.

### 3. Video test cua ke hoach da chet

Ke hoach ghi `BaW_jenozKc` (video test cu cua yt-dlp) nhung no tra ve
"This video is unavailable". Da doi sang `jNQXAC9IVRw` ("Me at the zoo",
video dau tien cua YouTube, 19 giay) - cong khai va on dinh.

## Mot loi nua trong chinh script kiem chung

Ban `check_pot_provider` theo ke hoach bao **OK gia**: no chi tim chuoi `"wpc"`
trong log, ma chuoi do cung nam trong thong bao loi
`Error while importing module 'yt_dlp_plugins.extractor.getpot_wpc'`.
Tuc la provider hong hoan toan nhung script van bao OK.

Da sua: chi doc dung dong `PO Token Providers:` va kiem tra khong co loi import.
