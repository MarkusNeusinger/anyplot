// anyplot.ai
// stem-basic: Basic Stem Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const EMAILS = "Emails Received per Hour (k)"; // role: x
const PROBABILITY = "Probability P(X = k)"; // role: y

// Data: Poisson probability mass function, lambda = 6 emails/hour, k = 0..19
const LAMBDA = 6;
const data = Array.from({ length: 20 }, (_, k) => {
  let logFactorial = 0;
  for (let i = 2; i <= k; i++) logFactorial += Math.log(i);
  return { [EMAILS]: k, [PROBABILITY]: Math.exp(k * Math.log(LAMBDA) - LAMBDA - logFactorial) };
});

// Plot: reads only data and the constants above
const labels = data.map((d) => String(d[EMAILS]));
const values = data.map((d) => d[PROBABILITY]);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Bar dataset draws the thin stems, a point-only line dataset draws the markers
new Chart(canvas, {
  data: {
    labels,
    datasets: [
      {
        type: "bar",
        label: PROBABILITY,
        data: values,
        backgroundColor: t.palette[0],
        borderWidth: 0,
        barThickness: 5,
      },
      {
        type: "line",
        label: PROBABILITY,
        data: values,
        showLine: false,
        pointRadius: 9,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "stem-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 24 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: EMAILS, color: t.ink, font: { size: 16 } },
      },
      y: {
        beginAtZero: true,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => v.toFixed(2),
        },
        grid: { color: t.grid },
        title: { display: true, text: PROBABILITY, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
