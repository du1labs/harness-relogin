// Runs in the page's own context at document_start, before the page calls confirm().
// Accepts only the "code match your CLI" prompt, and only when the user opted in
// (content.js sets data-hr-auto) and, if an expected code is set, the prompt shows it.
(function () {
  const realConfirm = window.confirm;
  window.confirm = function (msg) {
    const text = String(msg);
    const root = document.documentElement;
    if (/code match your CLI/i.test(text) && root && root.dataset.hrAuto === "1") {
      const expected = root.dataset.hrExpected || "";
      if (!expected || text.toUpperCase().includes(expected.toUpperCase())) return true;
    }
    return realConfirm.call(window, msg);
  };
})();
