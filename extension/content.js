// Isolated-world script: reads the user's opt-in settings, then clicks
// "Confirm and continue" on the AWS device authorization page.
// Default is OFF. If an expected code is set, it never clicks on a different code.
(function () {
  const root = document.documentElement;
  let autoConfirm = false;
  let expected = "";
  let clicked = false;

  function codeOnPage() {
    const el = document.querySelector(".device-verification-user-code");
    return el ? el.textContent.trim() : "";
  }

  function tryClick() {
    if (clicked || !autoConfirm) return;
    const btn = document.querySelector('[data-testid="test-primary-button"] button[type="submit"]');
    if (!btn || !/confirm and continue/i.test(btn.textContent)) return;
    if (expected && codeOnPage().toUpperCase() !== expected.toUpperCase()) return;
    clicked = true;
    setTimeout(() => btn.click(), 500);
  }

  chrome.storage.sync.get({ autoConfirm: false, expectedCode: "" }, (s) => {
    autoConfirm = !!s.autoConfirm;
    expected = (s.expectedCode || "").trim();
    root.dataset.hrAuto = autoConfirm ? "1" : "0";
    root.dataset.hrExpected = expected;
    tryClick();
  });

  new MutationObserver(tryClick).observe(root, { childList: true, subtree: true });
})();
