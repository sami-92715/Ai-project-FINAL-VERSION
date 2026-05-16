let chartInstances = {};

async function initDashboard() {
    try {
        const res = await fetch(`${API_BASE}/stats`);
        const data = await res.json();
        
        document.getElementById('stat-total-criminals').innerText = data.total_criminals;
        document.getElementById('stat-total-records').innerText = data.total_crimes;
        document.getElementById('stat-active-cases').innerText = data.active_cases;
        document.getElementById('stat-hotspots').innerText = data.total_hotspots || 0;
        
        renderChart('raceChart', 'Race Distribution', data.race_dist);
        renderChart('genderChart', 'Gender Distribution', data.gender_dist);
        renderChart('mentalChart', 'Mental State Distribution', data.mental_dist);
        renderChart('ageChart', 'Age Distribution', data.age_dist, 'bar');
    } catch (e) {
        console.error("Dashboard stats error:", e);
    }
}

function renderChart(id, label, data, type='doughnut') {
    const canvas = document.getElementById(id);
    if (!canvas) return;

    if (chartInstances[id]) {
        chartInstances[id].destroy();
    }
    
    const ctx = canvas.getContext('2d');
    const isBar = type === 'bar';
    
    // Formatting data depending on backend return format
    let labels = [];
    let values = [];
    if(Array.isArray(data)) {
        labels = data.map(d => d.label || d.Race || d.Gender || d.Mental_State);
        values = data.map(d => d.value || d.count);
    } else {
        labels = Object.keys(data);
        values = Object.values(data);
    }
    
    chartInstances[id] = new Chart(ctx, {
        type: type,
        data: {
            labels: labels,
            datasets: [{
                label: label,
                data: values,
                backgroundColor: ['#00FFD1', '#FF3B5C', '#FBBF24', '#4ADE80', '#818CF8', '#F472B6', '#A78BFA'],
                borderColor: '#0A0D1A',
                borderWidth: isBar ? 0 : 2,
                borderRadius: isBar ? 4 : 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { 
                    display: !isBar,
                    position: 'right', 
                    labels: { color: '#8B9BB4', font: { family: 'Rajdhani', size: 12 } } 
                }
            },
            scales: isBar ? {
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#8B9BB4' } },
                x: { grid: { display: false }, ticks: { color: '#8B9BB4' } }
            } : undefined,
            animation: {
                duration: 1500,
                easing: 'easeOutQuart'
            }
        }
    });
}
