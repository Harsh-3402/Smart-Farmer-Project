// small shared helpers
document.addEventListener('DOMContentLoaded', () => {
  const input = document.querySelector('input[type=file][data-preview]');
  if (input) {
    input.addEventListener('change', () => {
      const img = document.getElementById(input.dataset.preview);
      if (input.files[0] && img) { img.src = URL.createObjectURL(input.files[0]); img.classList.remove('d-none'); }
    });
  }
});
window.chartColors = {green:'#22c55e', amber:'#f59e0b', red:'#f87171', blue:'#60a5fa', grid:'rgba(255,255,255,.08)', text:'#93a39a'};
window.chartDefaults = function () {
  if (window.Chart) { Chart.defaults.color = chartColors.text; Chart.defaults.borderColor = chartColors.grid; }
};
