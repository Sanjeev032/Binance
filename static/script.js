document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('order-form');
    const typeSelect = document.getElementById('type');
    const priceGroup = document.getElementById('price').parentElement;
    const stopPriceGroup = document.getElementById('stop-price-group');
    const priceInput = document.getElementById('price');
    const resultBox = document.getElementById('result-box');
    const resultContent = document.getElementById('result-content');
    const btnText = document.getElementById('btn-text');
    const btnLoader = document.getElementById('btn-loader');

    // Handle dynamic fields based on order type
    typeSelect.addEventListener('change', (e) => {
        const type = e.target.value;
        if (type === 'MARKET') {
            priceGroup.style.display = 'none';
            stopPriceGroup.style.display = 'none';
            priceInput.required = false;
        } else if (type === 'LIMIT') {
            priceGroup.style.display = 'flex';
            stopPriceGroup.style.display = 'none';
            priceInput.required = true;
        } else if (type === 'STOP_LIMIT') {
            priceGroup.style.display = 'flex';
            stopPriceGroup.style.display = 'flex';
            priceInput.required = true;
        }
    });

    // Trigger change to set initial state
    typeSelect.dispatchEvent(new Event('change'));

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        // UI Loading State
        btnText.style.display = 'none';
        btnLoader.style.display = 'block';
        resultBox.classList.add('hidden');
        
        const payload = {
            symbol: document.getElementById('symbol').value,
            side: document.getElementById('side').value,
            order_type: document.getElementById('type').value,
            quantity: document.getElementById('quantity').value,
        };

        if (payload.order_type !== 'MARKET') {
            payload.price = document.getElementById('price').value;
        }
        if (payload.order_type === 'STOP_LIMIT') {
            payload.stop_price = document.getElementById('stop_price').value;
        }

        try {
            const response = await fetch('/api/order', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();
            
            resultContent.innerHTML = '';
            
            if (response.ok) {
                resultContent.innerHTML = `
                    <div class="result-item"><span>Status</span><span class="status-success">${data.status}</span></div>
                    <div class="result-item"><span>Order ID</span><span>${data.order_id}</span></div>
                    <div class="result-item"><span>Executed Qty</span><span>${data.executed_qty}</span></div>
                    <div class="result-item"><span>Avg Price</span><span>${data.avg_price || 'N/A'}</span></div>
                `;
            } else {
                resultContent.innerHTML = `
                    <div class="result-item"><span>Error</span><span class="status-error">${data.detail}</span></div>
                `;
            }
            resultBox.classList.remove('hidden');
        } catch (err) {
            resultContent.innerHTML = `
                <div class="result-item"><span>Error</span><span class="status-error">Failed to connect to server</span></div>
            `;
            resultBox.classList.remove('hidden');
        } finally {
            // Restore UI State
            btnText.style.display = 'block';
            btnLoader.style.display = 'none';
        }
    });
});
