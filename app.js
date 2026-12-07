
const form = document.getElementById('predict-form');

if (form) {
  form.addEventListener('submit', async (event) => {
    event.preventDefault();

    const button = document.getElementById('predict-btn');
    const error = document.getElementById('form-error');

    error.classList.add('hidden');

    const values = Object.fromEntries(new FormData(form).entries());

    for (const key of Object.keys(values)) {
      values[key] = Number(values[key]);
    }

    button.disabled = true;
    button.textContent = 'Checking your field…';

    try {
      const response = await fetch('/api/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(values)
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Could not complete prediction. Please try again.');
      }

      document.getElementById('empty-result').classList.add('hidden');
      document.getElementById('prediction-result').classList.remove('hidden');

      document.getElementById('crop-name').textContent =
        data.predicted_crop.replaceAll('_', ' ').replace(/\b\w/g, c => c.toUpperCase());

      document.getElementById('confidence').textContent =
        data.confidence == null ? '' : `Model confidence: ${data.confidence}%`;

      document.getElementById('result-panel').scrollIntoView({
        behavior: 'smooth',
        block: 'center'
      });

    } catch (err) {
      error.textContent = err.message;
      error.classList.remove('hidden');
    } finally {
      button.disabled = false;
      button.textContent = '🌾 Find suitable crop';
    }
  });
}

function resetResult() {
  document.getElementById('prediction-result').classList.add('hidden');
  document.getElementById('empty-result').classList.remove('hidden');
}
