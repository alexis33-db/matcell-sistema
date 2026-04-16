const tableBody = document.querySelector("#invoice-items-table tbody");
const addButton = document.getElementById("add-item");

function renderTotals() {
  let subtotal = 0;
  document.querySelectorAll(".line-total-input").forEach((input) => {
    subtotal += Number(input.value || 0);
  });

  const tax = subtotal * 0.19;
  const total = subtotal + tax;

  document.getElementById("subtotal").textContent = subtotal.toFixed(2);
  document.getElementById("tax").textContent = tax.toFixed(2);
  document.getElementById("total").textContent = total.toFixed(2);
}

function buildProductOptions() {
  let options = '<option value="">Servicio/Manual</option>';
  products.forEach((p) => {
    options += `<option value="${p.id}" data-name="${p.name}" data-price="${p.price}" data-stock="${p.stock}">${p.name} (Stock: ${p.stock})</option>`;
  });
  return options;
}

function addRow() {
  const tr = document.createElement("tr");
  tr.innerHTML = `
    <td><select name="product_id[]" class="form-control product-select">${buildProductOptions()}</select></td>
    <td><input type="text" name="description[]" class="form-control description" required></td>
    <td><input type="number" min="0" step="0.01" value="0" name="line_total[]" class="form-control line-total-input" required></td>
    <td><button type="button" class="btn btn-danger btn-sm remove-row">X</button></td>
  `;
  tableBody.appendChild(tr);
  attachRowEvents(tr);
}

function attachRowEvents(tr) {
  tr.querySelector(".product-select").addEventListener("change", function () {
    const selected = this.options[this.selectedIndex];
    const desc = tr.querySelector(".description");
    const total = tr.querySelector(".line-total-input");
    if (this.value) {
      desc.value = selected.dataset.name;
      total.value = Number(selected.dataset.price).toFixed(2);
    }
    renderTotals();
  });

  tr.querySelectorAll(".line-total-input").forEach((input) => {
    input.addEventListener("input", () => renderTotals());
  });

  tr.querySelector(".remove-row").addEventListener("click", () => {
    tr.remove();
    renderTotals();
  });
}

if (addButton) {
  addButton.addEventListener("click", addRow);
  addRow();
}
