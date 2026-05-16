// Module 2 - Text Search Logic

document.addEventListener('input', (e) => {
    if(e.target.id === 'name-search-input') handleSuggestions(e.target, 'name');
    if(e.target.id === 'crime-search-input') handleSuggestions(e.target, 'crime');
});

async function handleSuggestions(input, type) {
    const query = input.value;
    const box = document.getElementById(`${type}-suggestions`);
    
    if (query.length < 2) {
        box.style.display = 'none';
        return;
    }
    
    try {
        const res = await fetch(`${API_BASE}/search/suggestions?query=${encodeURIComponent(query)}&type=${encodeURIComponent(type)}`);
        const data = await res.json();
        
        if (data.length > 0) {
            box.innerHTML = data.map(s => `
                <div class="suggestion-item" style="padding: 12px 20px; cursor: pointer; border-bottom: 1px solid var(--glass-border); display: flex; justify-content: space-between;" onclick="selectSuggestion('${s.value}', '${type}')">
                    <span>${s.value}</span>
                    <span class="badge ${s.confidence > 80 ? 'badge-high' : 'badge-medium'}" style="font-size: 0.7rem;">${s.confidence}% MATCH</span>
                </div>
            `).join('');
            box.style.display = 'block';
        } else {
            box.style.display = 'none';
        }
    } catch(e) {
        console.error(e);
    }
}

async function selectSuggestion(val, type) {
    document.getElementById(`${type}-search-input`).value = val;
    document.getElementById(`${type}-suggestions`).style.display = 'none';
    executeManualSearch(type);
}

async function executeManualSearch(type) {
    const val = document.getElementById(`${type}-search-input`).value;
    if(!val) return;
    
    if (type === 'name') {
        const res = await fetch(`${API_BASE}/search/crime_records?query=${encodeURIComponent(val)}&type=name`);
        const data = await res.json();
        if (data.length > 0) {
            openProfile(data[0].CNIC);
        } else {
            alert("No matching criminal found.");
        }
    } else if (type === 'crime') {
        const res = await fetch(`${API_BASE}/search/crime_records?query=${encodeURIComponent(val)}&type=crime`);
        const data = await res.json();
        
        const container = document.getElementById('search-results-container');
        const list = document.getElementById('search-results-list');
        document.getElementById('search-results-title').innerText = `Search Results: ${val} (${data.length} records)`;
        
        list.innerHTML = data.map(c => `
            <div class="card" style="margin-bottom: 0; cursor: pointer;" onclick="openCrimeDetail(${c.Record_ID})">
                <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                    <div>
                        <h3 style="color: var(--accent-teal);">${c.Name} <span style="color: var(--text-dim); font-size: 0.9rem;">(CNIC: ${c.CNIC})</span></h3>
                        <p style="color: var(--text-dim); margin-top: 5px;">${c.Crime_Date} | ${c.Crime_Location}</p>
                    </div>
                    <div style="text-align: right;">
                        <span class="badge badge-medium" style="margin-bottom: 5px;">${c.Case_Status}</span><br>
                        <span style="font-size: 0.8rem; color: var(--text-dim);">Severity: <strong style="color: var(--danger-red);">${c.Severity_Score}</strong></span>
                    </div>
                </div>
            </div>
        `).join('');
        
        container.style.display = 'block';
    }
}

// Close suggestion boxes when clicking outside
document.addEventListener('click', (e) => {
    if(!e.target.closest('#name-search-input') && !e.target.closest('#name-suggestions')) {
        const nb = document.getElementById('name-suggestions');
        if(nb) nb.style.display = 'none';
    }
    if(!e.target.closest('#crime-search-input') && !e.target.closest('#crime-suggestions')) {
        const cb = document.getElementById('crime-suggestions');
        if(cb) cb.style.display = 'none';
    }
});
