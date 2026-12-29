(() => {
  const body = document.getElementById('itemsBody');
  const fmt = (n) => (Number.isFinite(n) ? n : 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  function today(offset = 0) {
    const d = new Date();
    d.setDate(d.getDate() + offset);
    const p = (x) => String(x).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
  }

  const defaults = [
    { desc: 'تصميم هوية بصرية', qty: 1, price: 3500 },
    { desc: 'تطوير صفحة هبوط', qty: 1, price: 2500 },
    { desc: 'دعم فني شهري', qty: 2, price: 750 },
  ];

  function rowFormula(r) {
    return `=IF(OR(C${r}="",D${r}=""),0,C${r}*D${r})`;
  }

  function buildRows() {
    body.innerHTML = '';
    for (let i = 0; i < 10; i++) {
      const r = 10 + i;
      const d = defaults[i] || { desc: '', qty: '', price: '' };
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td class="idx" id="idx${r}"></td>
        <td><input class="desc-in" id="desc${r}" value="${d.desc}" aria-label="البيان صف ${r}" title="البيان — خلية B${r}" /></td>
        <td><input class="num-in" type="number" min="0" step="any" id="qty${r}" value="${d.qty}" aria-label="الكمية صف ${r}" title="الكمية — خلية C${r}" /></td>
        <td><input class="num-in" type="number" min="0" step="any" id="price${r}" value="${d.price}" aria-label="سعر الوحدة صف ${r}" title="سعر الوحدة — خلية D${r}" /></td>
        <td><input class="line-total" id="line${r}" readonly title="${rowFormula(r)}" aria-label="الإجمالي صف ${r}" /></td>
      `;
      body.appendChild(tr);
    }
    body.querySelectorAll('input').forEach((el) => el.addEventListener('input', calc));
  }

  function calc() {
    let sub = 0;
    for (let i = 0; i < 10; i++) {
      const r = 10 + i;
      const desc = document.getElementById('desc' + r).value.trim();
      const qtyRaw = document.getElementById('qty' + r).value;
      const priceRaw = document.getElementById('price' + r).value;
      const qty = qtyRaw === '' ? 0 : parseFloat(qtyRaw) || 0;
      const price = priceRaw === '' ? 0 : parseFloat(priceRaw) || 0;
      document.getElementById('idx' + r).textContent = desc === '' ? '' : String(r - 9);
      const total = (qtyRaw === '' || priceRaw === '') ? 0 : qty * price;
      document.getElementById('line' + r).value = qtyRaw === '' && priceRaw === '' ? '' : fmt(total);
      sub += total;
    }
    const discRate = Math.min(100, Math.max(0, parseFloat(document.getElementById('pDisc').value) || 0)) / 100;
    const taxRate = Math.min(100, Math.max(0, parseFloat(document.getElementById('pTax').value) || 0)) / 100;
    const disc = sub * discRate;
    const after = sub - disc;
    const tax = after * taxRate;
    const grand = after + tax;
    document.getElementById('tSub').textContent = fmt(sub);
    document.getElementById('tDisc').textContent = fmt(disc);
    document.getElementById('tTax').textContent = fmt(tax);
    document.getElementById('tGrand').textContent = fmt(grand);
    document.getElementById('curLabel').textContent = document.getElementById('cE7').value;
  }

  function resetSample() {
    document.getElementById('cA1').value = 'شركة الأفق للتجارة والخدمات';
    document.getElementById('cA2').value = 'القاهرة، مصر | 01012345678 | info@ofuq.example';
    document.getElementById('cB5').value = 'شركة النور للتجارة';
    document.getElementById('cA7').value = 'شروط الدفع: الدفع خلال 14 يوم من تاريخ الفاتورة';
    document.getElementById('cB6').value = '01098765432 | accounts@alnoor.com';
    document.getElementById('cE4').value = 'INV-2026-001';
    document.getElementById('cE5').value = today(0);
    document.getElementById('cE6').value = today(14);
    document.getElementById('cE7').value = 'ج.م';
    document.getElementById('pDisc').value = '5';
    document.getElementById('pTax').value = '14';
    document.getElementById('cNotes').value = 'شكرًا لتعاملكم معنا.\nالأسعار قابلة للتعديل حسب الاتفاق.\nيرجى السداد في الموعد المحدد.';
    buildRows();
    calc();
  }

  document.getElementById('btnReset').addEventListener('click', resetSample);
  document.getElementById('btnPrint').addEventListener('click', () => window.print());

  const themes = [
    ['#1F7A5A', '#E9F6F1'],
    ['#1D4ED8', '#DBEAFE'],
    ['#334155', '#E2E8F0'],
    ['#7C2D12', '#FFEDD5'],
  ];
  let ti = 0;
  document.getElementById('btnColor').addEventListener('click', () => {
    ti = (ti + 1) % themes.length;
    const s = document.getElementById('sheet');
    s.style.setProperty('--brand', themes[ti][0]);
    s.style.setProperty('--brand-light', themes[ti][1]);
    document.querySelector('button.primary').style.background = themes[ti][0];
    document.querySelector('button.primary').style.borderColor = themes[ti][0];
  });

  ['cE7', 'pDisc', 'pTax'].forEach((id) => document.getElementById(id).addEventListener('input', calc));
  resetSample();
})();
