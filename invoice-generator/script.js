(() => {
  const $ = (id) => document.getElementById(id);

  const els = {
    bizName: $("bizName"),
    bizLogo: $("bizLogo"),
    bizContact: $("bizContact"),
    bizAddress: $("bizAddress"),
    clientName: $("clientName"),
    clientContact: $("clientContact"),
    invNumber: $("invNumber"),
    invDate: $("invDate"),
    dueDate: $("dueDate"),
    currency: $("currency"),
    taxRate: $("taxRate"),
    notes: $("notes"),
    terms: $("terms"),
    itemsBody: $("itemsBody"),
    pLogo: $("pLogo"),
    pBizName: $("pBizName"),
    pBizContact: $("pBizContact"),
    pBizAddress: $("pBizAddress"),
    pInvNumber: $("pInvNumber"),
    pInvDate: $("pInvDate"),
    pDueDate: $("pDueDate"),
    pClientName: $("pClientName"),
    pClientContact: $("pClientContact"),
    pItems: $("pItems"),
    pNotes: $("pNotes"),
    pTerms: $("pTerms"),
    pSubtotal: $("pSubtotal"),
    pTax: $("pTax"),
    pTaxRate: $("pTaxRate"),
    pGrand: $("pGrand"),
    pFooterBiz: $("pFooterBiz"),
  };

  // إعدادات العملات المدعومة — لإضافة عملة جديدة أضف رمزها هنا وفي قائمة select بملف index.html
  const currencyLocales = {
    EGP: "ar-EG",
    SAR: "ar-SA",
    AED: "ar-AE",
    USD: "en-US",
    EUR: "de-DE",
  };

  function today(offsetDays = 0) {
    const d = new Date();
    d.setDate(d.getDate() + offsetDays);
    const pad = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  }

  function defaultInvoiceNumber() {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    const rand = String(Math.floor(Math.random() * 900) + 100);
    return `INV-${y}${m}${day}-${rand}`;
  }

  function formatMoney(amount) {
    const code = els.currency.value || "EGP";
    const locale = currencyLocales[code] || "ar-EG";
    const n = Number.isFinite(amount) ? amount : 0;
    try {
      return new Intl.NumberFormat(locale, { style: "currency", currency: code }).format(n);
    } catch {
      return `${n.toFixed(2)} ${code}`;
    }
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function getItems() {
    return Array.from(els.itemsBody.querySelectorAll("tr")).map((row) => {
      const desc = row.querySelector(".desc").value.trim();
      const qty = parseFloat(row.querySelector(".qty").value) || 0;
      const price = parseFloat(row.querySelector(".price").value) || 0;
      return { desc, qty, price, total: qty * price };
    });
  }

  // حساب إجمالي البنود والضريبة وتحديث المعاينة فورًا
  function renderItemsTable() {
    const items = getItems();
    let subtotal = 0;
    const rows = Array.from(els.itemsBody.querySelectorAll("tr"));

    rows.forEach((row, i) => {
      const total = items[i] ? items[i].total : 0;
      subtotal += total;
      row.querySelector(".line-total").textContent = formatMoney(total);
    });

    const taxRate = Math.max(0, parseFloat(els.taxRate.value) || 0);
    const tax = subtotal * (taxRate / 100);
    const grand = subtotal + tax;

    els.pSubtotal.textContent = formatMoney(subtotal);
    els.pTax.textContent = formatMoney(tax);
    els.pTaxRate.textContent = String(taxRate);
    els.pGrand.textContent = formatMoney(grand);

    if (items.length === 0) {
      els.pItems.innerHTML = '<tr><td colspan="4" class="inv-empty">لا توجد بنود بعد</td></tr>';
      return;
    }

    els.pItems.innerHTML = items
      .map((it) => {
        const name = it.desc || "بند بدون وصف";
        return `<tr>
          <td>${escapeHtml(name)}</td>
          <td class="n">${Number.isFinite(it.qty) ? it.qty : 0}</td>
          <td class="n">${formatMoney(it.price)}</td>
          <td class="n">${formatMoney(it.total)}</td>
        </tr>`;
      })
      .join("");
  }

  function render() {
    const bizName = els.bizName.value.trim() || "اسم النشاط";
    const bizLogo = (els.bizLogo.value.trim() || bizName.trim().charAt(0) || "ف").slice(0, 2);
    const bizContact = els.bizContact.value.trim() || "البريد / الهاتف";
    const bizAddress = els.bizAddress.value.trim() || "العنوان";
    const clientName = els.clientName.value.trim() || "اسم العميل";
    const clientContact = els.clientContact.value.trim() || "بيانات التواصل";
    const invNumber = els.invNumber.value.trim() || "-";
    const invDate = els.invDate.value || "-";
    const dueDate = els.dueDate.value || "-";
    const notes = els.notes.value.trim() || "-";
    const terms = els.terms.value.trim() || "-";

    els.pLogo.textContent = bizLogo;
    els.pBizName.textContent = bizName;
    els.pBizContact.textContent = bizContact;
    els.pBizAddress.textContent = bizAddress;
    els.pClientName.textContent = clientName;
    els.pClientContact.textContent = clientContact;
    els.pInvNumber.textContent = invNumber;
    els.pInvDate.textContent = invDate;
    els.pDueDate.textContent = dueDate;
    els.pNotes.textContent = notes;
    els.pTerms.textContent = terms;
    els.pFooterBiz.textContent = bizName;

    renderItemsTable();
  }

  function bindRow(row) {
    row.querySelectorAll("input").forEach((input) => {
      input.addEventListener("input", render);
    });
    row.querySelector(".remove").addEventListener("click", () => {
      row.remove();
      if (els.itemsBody.children.length === 0) addItem();
      render();
    });
  }

  function addItem(desc = "", qty = 1, price = 0) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><input class="desc" type="text" placeholder="وصف الخدمة أو المنتج" value="${escapeHtml(desc)}" /></td>
      <td class="n"><input class="qty" type="number" min="0" step="1" value="${qty}" /></td>
      <td class="n"><input class="price" type="number" min="0" step="0.5" value="${price}" /></td>
      <td class="line-total">0</td>
      <td><button type="button" class="btn-icon remove" title="حذف" aria-label="حذف">&times;</button></td>
    `;
    els.itemsBody.appendChild(tr);
    bindRow(tr);
    render();
  }

  // البيانات النموذجية عند الضغط على «مثال جاهز» — يمكنك استبدالها ببيانات نشاطك الافتراضية
  function loadSample() {
    els.bizName.value = "استوديو الأفق";
    els.bizLogo.value = "أ";
    els.bizContact.value = "hello@ofuq.studio | 01012345678";
    els.bizAddress.value = "القاهرة، مصر";
    els.clientName.value = "شركة النور للتجارة";
    els.clientContact.value = "accounts@alnoor.com";
    els.invNumber.value = defaultInvoiceNumber();
    els.invDate.value = today(0);
    els.dueDate.value = today(7);
    els.currency.value = "EGP";
    els.taxRate.value = "14";
    els.notes.value = "شكراً لثقتكم بنا.";
    els.terms.value = "يرجى سداد المبلغ خلال 7 أيام من تاريخ الفاتورة.\nالتحويل البنكي متاح عند الطلب.";
    els.itemsBody.innerHTML = "";
    addItem("تصميم هوية بصرية", 1, 3500);
    addItem("تصميم صفحة هبوط", 1, 2500);
    addItem("دعم فني (شهر)", 2, 750);
    render();
  }

  function wire() {
    [
      els.bizName, els.bizLogo, els.bizContact, els.bizAddress,
      els.clientName, els.clientContact, els.invNumber, els.invDate,
      els.dueDate, els.currency, els.taxRate, els.notes, els.terms,
    ].forEach((el) => el.addEventListener("input", render));

    $("btnAddItem").addEventListener("click", () => addItem());
    $("btnPrint").addEventListener("click", () => window.print());
    $("btnSample").addEventListener("click", loadSample);
  }

  // تهيئة الصفحة عند الفتح: رقم تلقائي وتاريخ اليوم وبند أول
  function init() {
    els.invNumber.value = defaultInvoiceNumber();
    els.invDate.value = today(0);
    els.dueDate.value = today(14);
    addItem("خدمة / منتج", 1, 1000);
    wire();
    render();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
