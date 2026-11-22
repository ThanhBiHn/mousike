// Chi lay location.href, gui tin nhan, doi nhan nut.
//
// Khong tu boc video ID: viec do da don ve Python de mot cho duy nhat, test
// mot lan, ca clipboard lan LocalServer deu di qua do. Nho vay file nay
// khong con logic nao dang test.

const ID_NUT = "musicplayer-them-nut";
const NHAN_DA_CO = "Đã có trong thư viện";

const NHAN_LOI = {
  chua_co_token: "Chưa dán token",
  token_sai: "Token sai",
  khong_ket_noi_duoc: "App chưa chạy"
};

// Thu tu uu tien cac cho co the chen nut.
const BO_CHON = [
  "ytd-watch-metadata #top-level-buttons-computed",
  "#top-level-buttons-computed",
  "ytd-watch-metadata #actions-inner",
  "#actions-inner",
  "ytmusic-player-bar"
];

function timNeo() {
  // Phai quet TAT CA phan tu khop roi chon cai co kich thuoc that, KHONG dung
  // querySelector.
  //
  // Ly do: trang YouTube co HAI phan tu cung id "top-level-buttons-computed".
  // querySelector luon tra ve cai dau tien theo thu tu DOM, ma cai do lai la
  // cai an (0x0). Chen vao do thi nut nam trong DOM nhung khong ai nhin thay
  // - dung loi da lam nut khong hien o ban dau tien.
  for (const bc of BO_CHON) {
    for (const el of document.querySelectorAll(bc)) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) return el;
    }
  }
  return null;
}

function apDungDaCo(nut) {
  // Nut van nam nguyen de nguoi dung thay trang thai, nhung khong bam duoc nua.
  nut.textContent = NHAN_DA_CO;
  nut.style.background = "#535353";
  nut.style.color = "#ffffff";
  nut.style.cursor = "default";
  nut.disabled = true;
}

async function kiemTrangThai(nut) {
  let tra;
  try {
    tra = await chrome.runtime.sendMessage({
      viec: "trang_thai",
      url: nut.dataset.href
    });
  } catch (e) {
    return;
  }
  // Tra loi den muon, sau khi nguoi dung da chuyen sang video khac: bo qua.
  if (!nut.isConnected || nut.dataset.href !== location.href) return;
  if (tra && tra.ok && tra.da_co) apDungDaCo(nut);
}

function taoNut() {
  const nut = document.createElement("button");
  nut.id = ID_NUT;
  nut.dataset.href = location.href;
  nut.textContent = "Thêm vào thư viện";
  nut.style.cssText =
    "margin-left:8px;padding:8px 14px;border:none;border-radius:18px;" +
    "background:#f5a524;color:#2a1a00;font-weight:600;cursor:pointer;";

  nut.addEventListener("click", async () => {
    const cu = nut.textContent;
    nut.textContent = "Đang gửi...";
    let tra;
    try {
      tra = await chrome.runtime.sendMessage({
        viec: "them",
        url: location.href
      });
    } catch (e) {
      tra = { ok: false, ly_do: "khong_ket_noi_duoc" };
    }
    if (tra && tra.ok && tra.da_co) {
      apDungDaCo(nut);
      return;
    }
    nut.textContent = tra && tra.ok
      ? "Đã thêm"
      : NHAN_LOI[tra && tra.ly_do] || "Lỗi";
    setTimeout(() => {
      // Sau 3 giay, nut quay ve nhan cu tru khi bai da co trong thu vien.
      if (nut.textContent !== NHAN_DA_CO) nut.textContent = cu;
    }, 3000);
  });

  kiemTrangThai(nut);
  return nut;
}

function chen() {
  const cu = document.getElementById(ID_NUT);
  if (cu) {
    // YouTube chuyen video khong tai lai trang: nut cu van nam nhung la cua
    // video truoc. Bo di de tao lai, de trang thai duoc kiem cho dung video.
    if (cu.dataset.href !== location.href) {
      cu.remove();
    } else {
      const r = cu.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) return;
      // Nut cu con do nhung da bi YouTube go khoi bo cuc thi bo di, chen lai.
      cu.remove();
    }
  }
  // YouTube doi bo cuc thuong xuyen. Khong tim thay thi thoi, khong nem loi ra
  // console - day la loai hong phai chap nhan, cung loai voi viec yt-dlp hong
  // theo dot.
  const neo = timNeo();
  if (!neo) return;
  neo.appendChild(taoNut());
  console.debug("[Mousike] da chen nut vao", neo.id || neo.tagName);
}

// Gom cac dot bien DOM cua YouTube (cuon binh luan, thanh tien trinh...) de
// khong goi chen() hang tram lan moi giay.
let henGioChen = null;
function henChen() {
  if (henGioChen !== null) return;
  henGioChen = setTimeout(() => {
    henGioChen = null;
    chen();
  }, 150);
}

chen();
document.addEventListener("yt-navigate-finish", chen);
new MutationObserver(henChen).observe(document.body, {
  childList: true,
  subtree: true
});
