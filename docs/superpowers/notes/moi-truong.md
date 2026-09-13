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

---

## Kiem chung phat nhac (Ke hoach 2a)

Ngay: 2026-09-13
Ket qua: **PHAT DUOC m4a**

| Thanh phan | Phien ban |
|---|---|
| PySide6 | 6.11.2 (wheel cp310-abi3, chay duoc tren 3.14) |
| pytest-qt | 4.5.0 |
| Thiet bi am thanh | Speakers (Realtek(R) Audio) |

`QMediaPlayer` doc duoc AAC trong m4a: thoi luong bao dung 278291 ms va vi tri
chay toi 4969 ms trong cua so 5 giay. Duong dan tuong doi lan tuyet doi deu mo
duoc, ke ca khi ten thu muc va ten file co dau tieng Viet.

### Ba cai bay Qt gap phai

**1. Signal phai khai bao dung TEN kieu.** `QMediaPlayer.positionChanged` phat
kieu `qlonglong`. Khai bao `Signal(int)` bi tu choi, va `Signal("qint64")` cung
bi tu choi du qint64 voi qlonglong la mot kieu. PySide6 so khop chu ky theo dung
ten chuoi, nen phai viet `Signal("qlonglong")`.

**2. `stop()` phat luon `positionChanged(0)`.** Ban dau script kiem chung ghi
"vi tri cuoi cung" thay vi "vi tri lon nhat", nen `player.stop()` goi truoc khi
in da dat lai ve 0 va bao KHONG PHAT DUOC trong khi thuc te van phat tot. Da sua
thanh ghi gia tri lon nhat.

**3. `StoppedState` khong phan biet duoc het bai voi dung tay.** Chi duoc coi la
het bai khi `mediaStatus` bang `EndOfMedia`. Nham cho nay se thanh tu nhay bai
moi lan bam dung. Da co test rieng canh chung.

### Canh bao vo hai

Backend FFmpeg cua Qt in `hevc_mf could not create MFT` khi mo file chi co am
thanh. No dang thu khoi tao bo giai ma video, khong anh huong gi.

### Ke hoach 2a chay thu dau cuoi

Lenh `play` chay that 9 giay tren bai da tai: dong trang thai cap nhat vi tri
tu 0:05 toi 0:07, trang thai "dang phat", va bo dem luu dinh ky 5 giay ghi
duoc 4969 ms vao `app_state`. Toan bo 83 test dat.

**Chua kiem chung duoc bang may:** co nghe thay tieng that khong, va cac phim
dieu khien (cach, n, p, s, r, cong, tru, q) co chay dung khong. Hai thu nay
can nguoi ngoi truoc may bam thu.

---

## Kiem chung giao dien (Ke hoach 2b-1)

Ngay: 2026-09-13
Ket qua: **SAN SANG**

| Phep thu | Ket qua |
|---|---|
| Widget chay voi QT_QPA_PLATFORM=offscreen | OK |
| Qt doc duoc webp | OK |
| Nap anh bia that FN7ALfpGxiI.webp | OK, 1280x720 |
| QPainter ve dung mau lay tu Python | OK |

**Rui ro so mot cua spec da tu tan.** Spec lo Qt khong doc duoc webp va da
chuan bi loi thoat chuyen anh bia sang jpg. Thuc te plugin anh cua PySide6
co san webp, nen khong can chuyen gi.

Danh sach dinh dang Qt doc duoc tren may nay: bmp, cur, gif, icns, ico, jfif,
jpeg, jpg, pbm, pdf, pgm, png, ppm, svg, svgz, tga, tif, tiff, wbmp, webp,
xbm, xpm.

**QStyle.StateFlag chu khong phai QStyleOptionViewItem.StateFlag.** Lop
QStyleOptionViewItem khong co thuoc tinh StateFlag; co trang thai nam o QStyle.
Viet nham se nem AttributeError ngay lan ve dau tien.

### Ke hoach 2b-1 chay thu dau cuoi

165 test dat. Cua so ket xuat ra anh thanh cong: bo cuc dung thiet ke tong,
anh bia webp hien duoc, chu tieng Viet co dau hien chuan.

**Che do offscreen khong co font nao.** QFontDatabase.families() tra ve 0 font
khi QT_QPA_PLATFORM=offscreen, con nen tang Windows binh thuong thay 283 font
ke ca Segoe UI. Nen anh chup o che do offscreen se hien chu thanh o vuong -
do la hien tuong cua viec ket xuat khong man hinh, khong phai loi app. Muon
chup anh that thi dung nen tang binh thuong.

**Chua kiem chung duoc bang may:** co nghe thay tieng khi bam dup mot bai
khong, keo thanh tua co muot khong, va tim/tai tu giao dien co that su khong
lam do cua so khong. Ba thu nay can nguoi ngoi truoc may.

---

## Ke hoach 2b-2 chay thu dau cuoi

Ngay: 2026-09-13. 211 test dat.

Kiem chung tren thu vien that, chay that roi don sach:

| Viec | Ket qua |
|---|---|
| setQuitOnLastWindowClosed(False) | dat duoc |
| Icon khay hien | co, kem ho tro thong bao bong bong |
| Tooltip theo bai dang phat | dung |
| Bam X thi an cua so | an, khong thoat |
| Hinh hoc luu va khoi phuc | dung 900x600 |
| Bai dang nghe con nguyen sau khi bam X | con |
| RegisterHotKey ca ba phim media | dang ky duoc het |
| Go dang ky sau khi xong | sach, phim tra ve cho app khac |

### Mot quan sat ve do tre trang thai

QMediaPlayer doi trang thai bat dong bo: goi play() xong thi trang thai chua
chuyen sang "playing" ngay. Trong phep thu chay bang script, nhan nut trong
menu khay van con la "Phat" ngay sau khi bat dau phat, roi moi doi thanh
"Dung" vai mili giay sau.

Khong phai loi, va nguoi that khong gap vi khong ai bam nhanh den vay. Ghi
lai de sau nay ai doc log khoi thac mac.

### Chua kiem chung duoc bang may

Viec WM_HOTKEY co that su toi noi khi BAM PHIM THAT tren ban phim. Da chung
minh duoc RegisterHotKey dang ky thanh cong, Qt bom su kien native vao bo
loc, va kich_hoat() phat dung tin hieu - nhung mat xich cuoi can mot ngon tay
that. Khong co cach nao gia lap trung thuc chuyen do.

---

## Ke hoach 3a chay thu dau cuoi

Ngay: 2026-09-13. Chay that tren mang that:

| Viec | Ket qua |
|---|---|
| Xep hang mot video | duoc |
| DownloadManager tu tai | xong, trang thai done |
| Bai vao thu vien | co |
| File log sinh ra | co, 3 dong doc duoc |
| **Khoa API trong log** | **KHONG co chuoi AIza** |

Bo loc log chay dung tren duong that, khong chi trong test.

### Hai cai bay gap khi lam 3a

**1. Signal(int, int) chu khong phai qlonglong.** Ke hoach khai bao
DownloadManager.tien_trinh la Signal("qlonglong","qlonglong") do ap may moc
rang buoc "tin hieu mili giay", nhung hai gia tri do la ma muc va phan tram.
Lech kieu voi TaiWorker.tien_trinh nen Qt tu choi noi tin hieu sang tin hieu.

**2. QThread bi thu gom khi van dang chay.** Test sinh QThread roi ket thuc
ngay lam Qt sap cung, khong nem ngoai le nao de doc - giong het cai bay
QPixmap khong co QApplication o 2b-2. Fixture phai dung() moi manager VA rut
het hang doi su kien truoc khi dong database, neu khong tin hieu xong se no
ra sau do va cham vao ket noi da dong.

### Mot nguong sai tim ra nho test

Regex doc video_id tu ten file ban dau dat nguong 5 ky tu. Nhu vay se nhan
nham "[remix]" hay "[live2024]" la video ID. Video ID cua YouTube luon dai
dung 11 nen da siet lai.

---

## Ke hoach 3b chay thu

Ngay: 2026-09-13. 329 test dat.

Goi HTTP that vao LocalServer bang token that, giong het cach service worker
cua extension se goi:

| Yeu cau | Ket qua |
|---|---|
| GET /ping | 200 |
| POST /add dung token | 202 |
| POST /add sai token | 403 |
| POST /add Origin chrome-extension:// | 202 |
| POST /add Origin la | 403 |
| Tin hieu toi duoc luong chinh | co |
| Log co chuoi AIza | khong |

ClipboardWatcher chay dung voi QClipboard that: dataChanged ban mot lan va
yeu_cau_hoi phat dung video ID.

### Cai bay rieng cua Windows: SO_REUSEADDR

http.server mac dinh bat allow_reuse_address. Tren Unix co do chi cho dung
lai cong con dong o TIME_WAIT, nhung **tren Windows no cho phep bind DE LEN
mot cong dang co nguoi dung**. Hau qua: mo app lan hai se bind thanh cong len
cung cong 47823, va yeu cau cua extension roi vao ban sao nao khong doan
duoc. Da tat co do trong lop _MayChu.

### Mot bao dong gia cua chinh kich ban thu

Kich ban thu dau tien bao ClipboardWatcher hong. Thuc te no chay tot - loi la
o kich ban: no tao ClipboardWatcher SAU khi app.exec() da thoat, luc do vong
lap su kien khong con o trang thai binh thuong. Kiem rieng bang mot phep do
nho thi ra ngay.

### Chua kiem chung duoc bang may

Extension trong Chrome that. Can cai thu cong qua che do nha phat trien, dan
token, roi bam nut tren trang YouTube. Rui ro lon nhat la Private Network
Access - da phong bang hai lop (goi tu service worker, va server tra du header
PNA) nhung chi thu that moi biet.

Node da co san tu 2a nen kiem duoc cu phap ba file JS bang node --check.
Khong thay duoc test that, nhung bat duoc loi go.

### Vi sao nut khong hien tren YouTube (ban dau tien)

Trang YouTube co **HAI phan tu cung id `top-level-buttons-computed`**:

| | kich thuoc | ghi chu |
|---|---|---|
| Cai querySelector tra ve | 0x0 | an, khong ai nhin thay |
| Cai chua nut Like that, trong ytd-watch-metadata | 249x40 | cai dung |

`querySelector` luon lay cai DAU TIEN theo thu tu DOM, ma cai do lai la cai an.
Nen nut duoc chen vao DOM that su nhung kich thuoc 0x0 - "co ma khong hien".

Hai gia thuyet sai da loai truoc khi tim ra:
- "Bo chon CSS sai" - khong, ca hai bo chon chinh deu tim thay phan tu
- "Manifest thieu www" - khong, hostname that la www.youtube.com

Cach sua: quet `querySelectorAll` roi chon phan tu dau tien co
getBoundingClientRect() khac 0. Cach nay chiu duoc ca id trung lan bo cuc doi.

Da kiem chung bang cach chay dung doan code do tren trang YouTube that: nut
hien ra 147x31, va goi chen() lan hai khong tao nut trung.

## Kích thước bản đóng gói (đo 2026-09-13)

| | Số thật |
|---|---|
| `dist/MusicPlayer` chưa nén | **553 MB** |
| Sau khi nén zip | **199 MB** (38 giây) |

Thiết kế tổng đoán 120–160 MB — sai khoảng ba lần rưỡi. Phần lớn là PySide6 và
Qt, dù file `.spec` đã loại QtWebEngine, Qt3D, QtCharts, QtDataVisualization,
QtQuick3D. Ba thứ kèm theo: ffmpeg 102 MB, ffprobe 102 MB, deno 97 MB.

PyInstaller 6 đổ mọi thứ vào `dist/MusicPlayer/_internal/`, không đặt cạnh exe.
Đây là lý do phải tách `thu_muc_app()` (chỗ đặt exe, nơi có `data/` và `music/`)
khỏi `thu_muc_kem()` (`sys._MEIPASS`, nơi có ffmpeg và deno).

PyInstaller **không chép file `.py` ra đĩa** — nó dịch sang bytecode rồi nhét
vào `PYZ.pyz` bên trong exe. Muốn kiểm một mô đun có mặt hay không thì phải đọc
PYZ (`CArchiveReader` rồi `ZlibArchiveReader`), tìm file `.py` trong `dist/` là
tìm nhầm chỗ và sẽ luôn báo thiếu dù gói hoàn toàn lành.

### Ba lỗi chỉ lộ khi chạy bản đóng gói

Cả ba đều không có unit test nào bắt được; chỉ lộ khi build ra rồi chạy thật từ
một thư mục khác.

1. `resolve_paths(Path("."))` và `Path("ffmpeg")` — định vị theo thư mục hiện
   hành. Chạy từ mã nguồn thì thư mục hiện hành gần như luôn là gốc dự án nên
   không lộ. Bấm đúp file exe thì lộ.
2. Bấm đúp file exe chết im lặng: `argparse` đặt `required=True`, không có lệnh
   con thì in usage ra stderr rồi thoát mã 2 — bản `console=False` không có
   stderr. Không cửa sổ, không lỗi, không gì cả.
3. Gói mới build không có `data/` nên lần chạy đầu âm thầm rơi về `%APPDATA%`,
   và thư mục `music/` người dùng chép theo cạnh exe thành vô hình.

### yt-dlp vẫn cần ffprobe

Code của dự án không gọi `ffprobe` ở đâu cả, nhưng yt-dlp thì có:
`FFmpegMetadataPP.run()` gọi `_fixup_chapters()` vô điều kiện, và hàm đó gọi
`ffprobe` bất cứ khi nào video có chương mà chương cuối thiếu `end_time`. Trình
trích xuất YouTube dựng chương bằng `_extract_chapters_helper`, vốn chỉ đặt
`start_time` và `title`. Nên mọi video có chương — mix, album, live set — sẽ tải
hỏng nếu bỏ ffprobe. Đã đo trực tiếp, không suy đoán.
