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
  if (document.getElementById(ID_NUT)) return;
  // YouTube doi bo cuc thuong xuyen nen thu vai cho. Khong tim thay thi thoi,
  // khong nem loi ra console - day la loai hong phai chap nhan, cung loai voi
  // viec yt-dlp hong theo dot.
  const cho =
    document.querySelector("#top-level-buttons-computed") ||
    document.querySelector("#actions #menu") ||
    document.querySelector("ytmusic-player-bar");
  if (!cho) return;
  cho.appendChild(taoNut());
}

chen();
new MutationObserver(chen).observe(document.body, {
  childList: true,
  subtree: true
});
