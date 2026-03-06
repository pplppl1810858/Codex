const form = document.getElementById('stock-form');
const symbolInput = document.getElementById('symbol');
const result = document.getElementById('result');
const errorEl = document.getElementById('error');

function setError(message) {
  errorEl.textContent = message;
  errorEl.classList.remove('hidden');
  result.classList.add('hidden');
}

function setResult(data) {
  const sign = data.change > 0 ? '+' : '';
  result.innerHTML = `
    <h2>${data.name} (${data.symbol})</h2>
    <ul>
      <li>價格：${data.price} ${data.currency}</li>
      <li>漲跌：${sign}${data.change}</li>
      <li>漲跌幅：${sign}${Number(data.change_percent).toFixed(2)}%</li>
      <li>市場狀態：${data.market_state}</li>
      <li>更新時間：${data.time || 'N/A'}</li>
    </ul>
  `;
  result.classList.remove('hidden');
  errorEl.classList.add('hidden');
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const symbol = symbolInput.value.trim();

  if (!symbol) {
    setError('請輸入股票代號');
    return;
  }

  try {
    const response = await fetch(`/api/stock?symbol=${encodeURIComponent(symbol)}`);
    const payload = await response.json();

    if (!response.ok) {
      setError(payload.error || '查詢失敗');
      return;
    }

    setResult(payload);
  } catch {
    setError('網路錯誤，請稍後再試');
  }
});
