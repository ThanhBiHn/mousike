// Chi lay location.href, gui tin nhan, doi nhan nut.
//
// Khong tu boc video ID: viec do da don ve Python de mot cho duy nhat, test
// mot lan, ca clipboard lan LocalServer deu di qua do. Nho vay file nay
// khong con logic nao dang test.

const ID_NUT = "musicplayer-them-nut";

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

function taoNut() {
  const nut = document.createElement("button");
  nut.id = ID_NUT;
  nut.textContent = "Thêm vào thư viện";
  nut.style.cssText =
    "margin-left:8px;padding:8px 14px;border:none;border-radius:18px;" +
    "background:#1db954;color:#121212;font-weight:600;cursor:pointer;";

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
    nut.textContent = tra && tra.ok
      ? "Đã thêm"
      : NHAN_LOI[tra && tra.ly_do] || "Lỗi";
    setTimeout(() => {
      nut.textContent = cu;
    }, 3000);
  });

  return nut;
}

function chen() {
  const cu = document.getElementById(ID_NUT);
  // Neu nut cu con do nhung da bi YouTube go khoi bo cuc thi bo di, chen lai.
  if (cu) {
    const r = cu.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return;
    cu.remove();
  }
  // YouTube doi bo cuc thuong xuyen. Khong tim thay thi thoi, khong nem loi ra
  // console - day la loai hong phai chap nhan, cung loai voi viec yt-dlp hong
  // theo dot.
  const neo = timNeo();
  if (!neo) return;
  neo.appendChild(taoNut());
  console.debug("[MusicPlayer] da chen nut vao", neo.id || neo.tagName);
}

chen();
new MutationObserver(chen).observe(document.body, {
  childList: true,
  subtree: true
});
