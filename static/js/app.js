(function () {
  const PALETTE = ["#0f7c8a", "#3b5bdb", "#d99a1f", "#8a3f9e", "#1f9d6b", "#c4503c", "#6b7c93", "#2b8cbe"];
  const node = document.getElementById("charts-data");
  if (!node || typeof Chart === "undefined") return;
  Chart.defaults.font.family = '"Segoe UI", system-ui, sans-serif';
  Chart.defaults.color = "#5d7380";
  const specs = JSON.parse(node.textContent);

  Object.entries(specs).forEach(([key, spec]) => {
    const canvas = document.getElementById("chart-" + key);
    if (!canvas) return;
    const total = spec.datasets.reduce((s, d) => s + d.data.reduce((a, b) => a + b, 0), 0);
    if (!spec.labels.length || total === 0) {
      canvas.parentElement.innerHTML = '<div class="empty">No data yet</div>';
      return;
    }
    const pie = spec.type === "doughnut" || spec.type === "pie";
    const datasets = spec.datasets.map((d, i) => {
      const color = d.color || PALETTE[i % PALETTE.length];
      return {
        label: d.label, data: d.data,
        backgroundColor: d.colors || (pie ? PALETTE : (spec.type === "line" ? color + "26" : color)),
        borderColor: spec.type === "line" ? color : "#fff",
        borderWidth: pie ? 2 : (spec.type === "line" ? 2 : 0),
        borderRadius: pie || spec.type === "line" ? 0 : 4,
        fill: spec.type === "line", tension: 0.3, pointRadius: spec.type === "line" ? 3 : 0,
      };
    });
    new Chart(canvas, {
      type: spec.type,
      data: { labels: spec.labels, datasets },
      options: {
        indexAxis: spec.horizontal ? "y" : "x",
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: pie || datasets.length > 1, position: "bottom" } },
        scales: pie ? {} : {
          x: { stacked: !!spec.stacked, grid: { display: false } },
          y: { stacked: !!spec.stacked, beginAtZero: true, ticks: { precision: 0 } },
        },
      },
    });
  });
})();
