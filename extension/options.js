const o = document.getElementById("token");
const tt = document.getElementById("trang_thai");

chrome.storage.local.get("token").then((kho) => {
  o.value = kho.token || "";
});

document.getElementById("luu").addEventListener("click", async () => {
  await chrome.storage.local.set({ token: o.value.trim() });
  tt.textContent = "Đã lưu.";
  setTimeout(() => {
    tt.textContent = "";
  }, 2000);
});
