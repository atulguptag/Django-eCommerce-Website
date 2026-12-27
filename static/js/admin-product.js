"use strict";

// The editor uses Django's inline formsets for saving, validation and permissions.
const editor = document.querySelector("#product_form");
if (editor && editor.querySelector(".preview-card")) {
  const find = (selector, root = editor) => root.querySelector(selector);
  const money = new Intl.NumberFormat("en-IN", {
    style: "currency", currency: "INR", minimumFractionDigits: 2, maximumFractionDigits: 2, trailingZeroDisplay: "stripIfInteger",
  });
  const photo = find("#preview-img");
  const original = photo.getAttribute("src");
  let upload;
  let selectedRow;

  function updatePhoto() {
    if (upload) URL.revokeObjectURL(upload);
    upload = null;
    const rows = [...editor.querySelectorAll("#product_images-group .inline-related:not(.empty-form)")]
      .filter(row => !find('[name$="-DELETE"]', row)?.checked);
    const row = rows.find(r => find('[name$="-is_primary"]', r)?.checked) || rows[0];
    const file = row && find("input[type=file]", row)?.files[0];
    if (file) upload = URL.createObjectURL(file);
    const src = upload || (row && find(".field-image_preview img", row)?.src) || original;
    photo.hidden = !src;
    find("#preview-empty").hidden = !!src;
    if (src) photo.src = src;
  }

  function preview(event) {
    const row = event?.target?.closest("#product_variants-group .inline-related");
    if (row) selectedRow = row;
    if (!selectedRow?.isConnected) {
      selectedRow = find("#product_variants-group .inline-related:not(.empty-form)");
    }
    const option = field => selectedRow && find(`[name$="-${field}"]`, selectedRow)?.value;
    const brand = find("#id_brand");
    const sale = Number(option("selling_price"));
    const mrp = Number(option("mrp"));
    const discount = sale > 0 && mrp > sale ? Math.floor((mrp - sale) * 100 / mrp) : 0;
    find("#preview-brand").textContent = brand?.value ? brand.selectedOptions[0].text : "";
    find("#preview-title").textContent = find("#id_product_name").value || "Product name";
    find("#preview-pack").textContent = [option("size_weight"), option("flavour")].filter(Boolean).join(" · ");
    find("#preview-price").textContent = money.format(sale || 0);
    find("#preview-mrp").textContent = mrp > sale && sale > 0 ? money.format(mrp) : "";
    find("#preview-off").textContent = discount + "% off";
    find("#preview-off").hidden = !discount;
    find("#price-warning").textContent = mrp && sale > mrp ? "Selling price cannot exceed MRP." : "";
  }

  editor.addEventListener("input", preview);
  editor.addEventListener("focusin", preview);
  editor.addEventListener("change", event => {
    if (event.target.closest("#product_images-group")) updatePhoto();
    preview(event);
  });
  document.addEventListener("formset:added", preview);
  document.addEventListener("formset:removed", () => { preview(); updatePhoto(); });
  updatePhoto();
  preview();
}
