// About Us > Validation: the "Cite FreeMoCap" popup and its copy button.
// Without JavaScript, "Cite FreeMoCap" opens the Zenodo record.
(function () {
  var dialog = document.querySelector('.pub-cite-dialog');
  var opener = document.querySelector('[data-cite-open]');
  if (dialog && opener && typeof dialog.showModal === 'function') {
    opener.addEventListener('click', function (e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button === 1) return;
      e.preventDefault();
      dialog.showModal();
    });
    dialog.querySelector('.video-lightbox-close').addEventListener('click', function () { dialog.close(); });
    // A click on the backdrop lands on the dialog element itself.
    dialog.addEventListener('click', function (e) { if (e.target === dialog) dialog.close(); });
  }

  // Same behaviour as the copy buttons on the Download page (js/download.js).
  document.querySelectorAll('.dl-copy-btn[data-copy-target]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var target = document.getElementById(btn.getAttribute('data-copy-target'));
      if (!target || !navigator.clipboard) return;
      navigator.clipboard.writeText(target.textContent).then(function () {
        btn.textContent = 'Copied!';
        btn.classList.add('dl-copy-btn-copied');
        setTimeout(function () {
          btn.textContent = 'Copy';
          btn.classList.remove('dl-copy-btn-copied');
        }, 2000);
      }, function () {
        btn.textContent = 'Copy failed';
        setTimeout(function () { btn.textContent = 'Copy'; }, 2000);
      });
    });
  });
})();
