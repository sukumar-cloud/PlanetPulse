// daily_log.js – sync sliders and inputs + rough preview

function linkSliderAndInput(sliderId, inputId) {
  const slider = document.getElementById(sliderId);
  const input = document.getElementById(inputId);
  if (!slider || !input) return;

  slider.addEventListener('input', () => {
    input.value = slider.value;
    updatePreview();
  });

  input.addEventListener('input', () => {
    slider.value = input.value || 0;
    updatePreview();
  });
}

function updatePreview() {
  const getVal = (id) => parseFloat((document.getElementById(id)?.value || '0')) || 0;

  const car = getVal('car_km_input');
  const bike = getVal('bike_km_input');
  const bus = getVal('bus_km_input');
  const metro = getVal('metro_km_input');
  const flight = parseFloat(document.querySelector('input[name="flight_km"]')?.value || '0') || 0;

  const elec = parseFloat(document.querySelector('input[name="electricity_kwh"]')?.value || '0') || 0;
  const lpg = parseFloat(document.querySelector('input[name="lpg_cylinders"]')?.value || '0') || 0;

  const dietType = document.querySelector('input[name="diet_type"]:checked')?.value || 'veg';

  // rough factors (same style as backend)
  const carFactor = 0.192;
  const bikeFactor = 0.075;
  const busFactor = 0.105;
  const metroFactor = 0.041;
  const flightFactor = 0.15;
  const elecFactor = 0.82;
  const lpgFactor = 42.5;
  const dietMonthly = dietType === 'veg' ? 100.0 : 200.0;
  const dietDaily = dietMonthly / 30.0;

  let total =
    car * carFactor +
    bike * bikeFactor +
    bus * busFactor +
    metro * metroFactor +
    flight * flightFactor +
    elec * elecFactor +
    lpg * lpgFactor / 30.0 + // approx daily
    dietDaily;

  const el = document.getElementById('previewTotal');
  if (el) el.textContent = total.toFixed(2);
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  linkSliderAndInput('car_km_slider', 'car_km_input');
  linkSliderAndInput('bike_km_slider', 'bike_km_input');
  linkSliderAndInput('bus_km_slider', 'bus_km_input');
  linkSliderAndInput('metro_km_slider', 'metro_km_input');
  updatePreview();
});
