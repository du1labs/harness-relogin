const auto = document.getElementById("auto");
const code = document.getElementById("code");
chrome.storage.sync.get({ autoConfirm: false, expectedCode: "" }, (s) => {
  auto.checked = !!s.autoConfirm;
  code.value = s.expectedCode || "";
});
document.getElementById("save").onclick = () => {
  chrome.storage.sync.set({ autoConfirm: auto.checked, expectedCode: code.value.trim() }, () => {
    document.getElementById("msg").textContent = "Saved";
  });
};
