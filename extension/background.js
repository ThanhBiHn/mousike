// Service worker goi HTTP, KHONG phai content script.
//
// Chrome hien dai coi fetch tu trang cong cong vao 127.0.0.1 la yeu cau vao
// mang rieng va bat phai co preflight Private Network Access. Yeu cau xuat
// phat tu origin cua extension voi host_permissions thi khong vuong CORS cua
// trang - day la khuon chuan cua Manifest v3.

const GOC = "http://127.0.0.1:47823";

async function layToken() {
  const kho = await chrome.storage.local.get("token");
  return kho.token || "";
}

async function themVaoThuVien(url) {
  const token = await layToken();
  if (!token) {
    return { ok: false, ly_do: "chua_co_token" };
  }
  try {
    const tra = await fetch(GOC + "/add", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-MusicPlayer-Token": token
      },
      body: JSON.stringify({ url: url })
    });
    if (tra.status === 202) return { ok: true, da_co: false };
    // 200 = app bao bai da co trong thu vien, khong xep lai.
    if (tra.status === 200) {
      const than = await tra.json();
      return { ok: true, da_co: !!than.da_co };
    }
    if (tra.status === 403) return { ok: false, ly_do: "token_sai" };
    return { ok: false, ly_do: "ma_" + tra.status };
  } catch (e) {
    return { ok: false, ly_do: "khong_ket_noi_duoc" };
  }
}

async function trangThaiThuVien(url) {
  const token = await layToken();
  if (!token) {
    return { ok: false, ly_do: "chua_co_token" };
  }
  try {
    const tra = await fetch(GOC + "/status?url=" + encodeURIComponent(url), {
      headers: { "X-MusicPlayer-Token": token }
    });
    if (tra.status === 200) {
      const than = await tra.json();
      return { ok: true, da_co: !!than.da_co };
    }
    // 404 nghia la app cu chua co /status: khong bao gio coi la "da co".
    if (tra.status === 403) return { ok: false, ly_do: "token_sai" };
    return { ok: false, ly_do: "ma_" + tra.status };
  } catch (e) {
    return { ok: false, ly_do: "khong_ket_noi_duoc" };
  }
}

chrome.runtime.onMessage.addListener((tin, nguoi_gui, traLoi) => {
  if (tin && tin.viec === "them") {
    themVaoThuVien(tin.url).then(traLoi);
    return true; // giu kenh mo cho tra loi bat dong bo
  }
  if (tin && tin.viec === "trang_thai") {
    trangThaiThuVien(tin.url).then(traLoi);
    return true;
  }
});
