document.addEventListener("DOMContentLoaded", function () {
    const dataEl = document.getElementById("bhoomi-chart-data");
    if (!dataEl || typeof Chart === "undefined") {
        return;
    }
    const chartData = JSON.parse(dataEl.textContent);

    const navy = "#0c2340";
    const blue = "#2563eb";
    const green = "#15803d";
    const teal = "#0d9488";
    const amber = "#d97706";
    const red = "#dc2626";
    const slate = "#64748b";
    const palette = [navy, blue, teal, green, amber, red, slate];

    function renderEmpty(canvasId, message) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        const parent = canvas.parentElement;
        canvas.remove();
        const div = document.createElement("div");
        div.className = "text-center text-muted py-5 small";
        div.textContent = message;
        parent.appendChild(div);
    }

    // 1. Projects by Status
    const projCtx = document.getElementById("projectStatusChart");
    if (projCtx) {
        if (!chartData.project_status.labels.length) {
            renderEmpty("projectStatusChart", "No project records available yet.");
        } else {
            new Chart(projCtx, {
                type: "doughnut",
                data: {
                    labels: chartData.project_status.labels,
                    datasets: [{
                        data: chartData.project_status.data,
                        backgroundColor: palette,
                        borderWidth: 2,
                        borderColor: "#ffffff"
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: "bottom" } }
                }
            });
        }
    }

    // 2. District-wise Land Acquisition
    const distCtx = document.getElementById("districtChart");
    if (distCtx) {
        if (!chartData.district.labels.length) {
            renderEmpty("districtChart", "No district parcel records available yet.");
        } else {
            new Chart(distCtx, {
                type: "bar",
                data: {
                    labels: chartData.district.labels,
                    datasets: [
                        {
                            label: "Land Parcels",
                            data: chartData.district.parcel_counts,
                            backgroundColor: navy,
                            borderRadius: 6
                        },
                        {
                            label: "Total Area (Acres)",
                            data: chartData.district.areas,
                            backgroundColor: green,
                            borderRadius: 6
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { y: { beginAtZero: true } }
                }
            });
        }
    }

    // 3. Compensation Distribution
    const compCtx = document.getElementById("compensationChart");
    if (compCtx) {
        if (!chartData.compensation.labels.length) {
            renderEmpty("compensationChart", "No compensation records available yet.");
        } else {
            new Chart(compCtx, {
                type: "pie",
                data: {
                    labels: chartData.compensation.labels,
                    datasets: [{
                        data: chartData.compensation.amounts,
                        backgroundColor: [amber, blue, teal, green, red],
                        borderColor: "#ffffff",
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: "bottom" } }
                }
            });
        }
    }

    // 4. Monthly Application Trends
    const monthCtx = document.getElementById("monthlyAppsChart");
    if (monthCtx) {
        if (!chartData.monthly_apps.labels.length) {
            renderEmpty("monthlyAppsChart", "No applications submitted yet.");
        } else {
            new Chart(monthCtx, {
                type: "line",
                data: {
                    labels: chartData.monthly_apps.labels,
                    datasets: [{
                        label: "Applications",
                        data: chartData.monthly_apps.counts,
                        borderColor: blue,
                        backgroundColor: "rgba(37, 99, 235, 0.12)",
                        fill: true,
                        tension: 0.3,
                        pointRadius: 4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
                }
            });
        }
    }

    // 5. Acquisition Completion Progress
    const progCtx = document.getElementById("progressChart");
    if (progCtx) {
        if (!chartData.progress.labels.length) {
            renderEmpty("progressChart", "No project progress data available.");
        } else {
            new Chart(progCtx, {
                type: "bar",
                data: {
                    labels: chartData.progress.labels,
                    datasets: [{
                        label: "Completion %",
                        data: chartData.progress.progress,
                        backgroundColor: green,
                        borderRadius: 6
                    }]
                },
                options: {
                    indexAxis: "y",
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { x: { beginAtZero: true, max: 100 } },
                    plugins: { legend: { display: false } }
                }
            });
        }
    }
});

