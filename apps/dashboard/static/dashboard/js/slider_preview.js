(function () {
  "use strict";

  var HEX_COLOR_RE = /^#(?:[0-9a-fA-F]{3}){1,2}$/;

  function getField(container, name) {
    return container.querySelector('[name$="-' + name + '"]');
  }

  function getValue(container, name) {
    var field = getField(container, name);
    return field ? (field.value || "").trim() : "";
  }

  function setText(element, value, fallback) {
    if (!element) return;
    element.textContent = value || fallback || "";
  }

  function updateImage(preview, container) {
    var media = preview.querySelector(".slider-item-preview__media");
    var image = preview.querySelector(".slider-item-preview__image");
    var fileInput = getField(container, "image");
    var file = fileInput && fileInput.files && fileInput.files[0];

    if (file) {
      var key = file.name + "-" + file.size + "-" + file.lastModified;
      if (preview.dataset.fileKey !== key) {
        preview.dataset.fileKey = key;
        var reader = new FileReader();
        reader.onload = function (event) {
          preview.dataset.currentImage = event.target.result;
          if (image) image.src = event.target.result;
          if (media) media.hidden = false;
        };
        reader.readAsDataURL(file);
      } else if (preview.dataset.currentImage) {
        if (image) image.src = preview.dataset.currentImage;
        if (media) media.hidden = false;
      }
      return;
    }

    var url = preview.dataset.currentImage || preview.dataset.imageUrl || "";
    if (image) image.src = url;
    if (media) media.hidden = !url;
  }

  function updatePreview(preview) {
    var container = preview.closest(".inline-related, tr.form-row");
    if (!container) return;

    var title = getValue(container, "title");
    var description = getValue(container, "description");
    var primaryText = getValue(container, "primary_button_text");
    var primaryUrl = getValue(container, "primary_button_url");
    var secondaryText = getValue(container, "secondary_button_text");
    var secondaryUrl = getValue(container, "secondary_button_url");
    var backgroundColor = getValue(container, "background_color");

    setText(preview.querySelector(".slider-item-preview__title"), title, "عنوان اسلاید");
    setText(preview.querySelector(".slider-item-preview__description"), description, "توضیحات اسلاید");
    setText(preview.querySelector(".slider-item-preview__button--primary"), primaryText, "دکمه اصلی");
    setText(preview.querySelector(".slider-item-preview__button--secondary"), secondaryText, "دکمه دوم");

    var primaryButton = preview.querySelector(".slider-item-preview__button--primary");
    var secondaryButton = preview.querySelector(".slider-item-preview__button--secondary");
    if (primaryButton) primaryButton.style.display = primaryText || primaryUrl ? "" : "none";
    if (secondaryButton) secondaryButton.style.display = secondaryText || secondaryUrl ? "" : "none";

    if (HEX_COLOR_RE.test(backgroundColor)) {
      preview.style.backgroundColor = backgroundColor;
    }

    updateImage(preview, container);
  }

  function handleEvent(event) {
    var target = event.target;
    if (!target || !target.closest) return;
    var container = target.closest(".inline-related, tr.form-row");
    if (!container) return;
    var preview = container.querySelector(".slider-item-preview");
    if (preview) updatePreview(preview);
  }

  function init() {
    document.querySelectorAll(".slider-item-preview").forEach(function (preview) {
      updatePreview(preview);
    });
    document.addEventListener("input", handleEvent);
    document.addEventListener("change", handleEvent);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
