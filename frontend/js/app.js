const API_BASE = "/api";
let currentWorldState = 0; // 0 = Peaceful, 1 = Chaotic

// Router & Module Loader
async function loadModule(moduleId) {
    // Update Nav
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    const navItem = document.getElementById(`nav-${moduleId}`);
    if(navItem) navItem.classList.add('active');
    
    // Titles
    const titles = {
        'dashboard': 'Intelligence Dashboard',
        'module1_face': 'Biometric Intelligence',
        'module2_text': 'Criminal Database Search',
        'module3_records': 'Record Management',
        'module5_hotspot': 'Crime Hotspot Analysis'
    };
    document.getElementById('module-title').innerText = titles[moduleId];

    // Load HTML content
    try {
        const response = await fetch(`${moduleId}.html`);
        const html = await response.text();
        document.getElementById('module-container').innerHTML = html;
        
        // Post-load initialization
        if (moduleId === 'dashboard') initDashboard();
        if (moduleId === 'module1_face') initFaceSearchUI();
        if (moduleId === 'module5_hotspot') initHotspots();
        if (moduleId === 'module3_records') showRecordTab('register');
    } catch (e) {
        console.error("Error loading module:", e);
    }
}

// World State Toggle
async function toggleWorldState() {
    currentWorldState = currentWorldState === 0 ? 1 : 0;
    const btn = document.getElementById('world-state-toggle');
    const text = document.getElementById('world-state-text');
    
    if (currentWorldState === 1) {
        btn.classList.add('chaotic');
        text.innerText = 'CHAOTIC';
    } else {
        btn.classList.remove('chaotic');
        text.innerText = 'PEACEFUL';
    }
    
    // Persist to backend
    await fetch(`${API_BASE}/world-state`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ state: currentWorldState })
    });
    
    // Auto-refresh components
    if (document.getElementById('module-dashboard')) initDashboard();
    
    // Refresh open profile modal if open
    const profileModal = document.getElementById('profile-modal');
    if (profileModal.style.display === 'flex') {
        const cnic = profileModal.getAttribute('data-cnic');
        if (cnic) openProfile(cnic);
    }
}

// Modals
function closeModal(id) {
    document.getElementById(id).style.display = 'none';
}

function openProfile(cnic) {
    fetch(`${API_BASE}/criminal/${cnic}`)
        .then(res => res.json())
        .then(data => {
            if (data.error) { alert("Criminal not found."); return; }
            const modal = document.getElementById('profile-modal');
            modal.setAttribute('data-cnic', cnic);
            
            let dangerClass = "badge-low";
            if(data.likelihood.danger_level === "High") dangerClass = "badge-high";
            if(data.likelihood.danger_level === "Medium") dangerClass = "badge-medium";

            let html = `
                <div style="display: flex; gap: 40px; margin-bottom: 30px; background: rgba(0,0,0,0.4); padding: 30px; border-radius: 16px; border: 1px solid var(--glass-border);">
                    <div style="flex-shrink: 0; width: 200px; height: 240px; border-radius: 12px; border: 3px solid var(--accent-teal); box-shadow: 0 0 30px var(--accent-teal-glow); overflow: hidden; background: #000;">
                        <img src="/${data.profile.Image_Path}" style="width: 100%; height: 100%; object-fit: cover; object-position: center top;">
                    </div>
                    <div style="flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                        <div>
                            <label style="color: var(--text-dim); font-size: 0.85rem; text-transform: uppercase;">Full Name</label>
                            <div style="font-size: 1.5rem; font-weight: bold;">${data.profile.Name}</div>
                        </div>
                        <div>
                            <label style="color: var(--text-dim); font-size: 0.85rem; text-transform: uppercase;">CNIC</label>
                            <div style="font-size: 1.5rem; font-weight: bold;">${data.profile.CNIC}</div>
                        </div>
                        <div>
                            <label style="color: var(--text-dim); font-size: 0.85rem; text-transform: uppercase;">Gender / Race</label>
                            <div style="font-size: 1.2rem;">${data.profile.Gender} / ${data.profile.Race}</div>
                        </div>
                        <div>
                            <label style="color: var(--text-dim); font-size: 0.85rem; text-transform: uppercase;">DOB</label>
                            <div style="font-size: 1.2rem;">${data.profile.Date_Of_Birth}</div>
                        </div>
                        <div>
                            <label style="color: var(--text-dim); font-size: 0.85rem; text-transform: uppercase;">Period Since Last Crime</label>
                            <div style="font-size: 1.2rem; color: var(--danger-red); font-weight: bold;">${data.period_since_last}</div>
                        </div>
                        <div>
                            <label style="color: var(--text-dim); font-size: 0.85rem; text-transform: uppercase;">AI Risk Indicator</label>
                            <div style="margin-top: 5px;"><span class="badge ${dangerClass}">${data.likelihood.danger_level} RISK</span></div>
                        </div>
                    </div>
                </div>
                
                <div style="margin-bottom: 30px;">
                    <button class="btn btn-danger" onclick="exportPDF('${cnic}', 'full')">📄 EXPORT FULL CASE REPORT (PDF)</button>
                </div>
                
                ${renderLikelihoodWidget(data.likelihood)}

                <h3 style="margin: 40px 0 20px; border-bottom: 1px solid var(--glass-border); padding-bottom: 10px;">Crime History Timeline</h3>
                <div class="timeline">
                    ${data.crimes.length === 0 ? '<p style="color:var(--text-dim);">No prior crimes recorded.</p>' : 
                      data.crimes.map(c => `
                        <div class="timeline-item" onclick="openCrimeDetail(${c.Record_ID})">
                            <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                                <strong style="font-size: 1.2rem; color: var(--accent-teal);">${c.Crime_Type}</strong>
                                <span class="badge ${c.Case_Status === 'Closed' || c.Case_Status === 'Resolved' ? 'badge-low' : 'badge-high'}">${c.Case_Status}</span>
                            </div>
                            <p style="color: var(--text-dim); font-size: 0.9rem;">${c.Crime_Date} | ${c.Crime_Location}</p>
                        </div>
                      `).join('')}
                </div>
            `;
            
            document.getElementById('profile-modal-body').innerHTML = html;
            modal.style.display = 'flex';
        });
}

function openCrimeDetail(recordId) {
    // For Module 2 flow or timeline click
    fetch(`${API_BASE}/crime/${recordId}`)
        .then(res => res.json())
        .then(data => {
            const modal = document.getElementById('crime-modal');
            const c = data.crime;
            const p = data.profile;
            
            let html = `
                <div style="display: flex; gap: 20px; margin-bottom: 30px; border-bottom: 1px solid var(--glass-border); padding-bottom: 20px;">
                    <div style="flex-shrink: 0; width: 80px; height: 80px; border-radius: 8px; overflow: hidden; background: #000;">
                        <img src="/${p.Image_Path}" style="width: 100%; height: 100%; object-fit: cover; object-position: center top;">
                    </div>
                    <div>
                        <h2 style="color: var(--accent-teal);">${p.Name}</h2>
                        <p style="color: var(--text-dim);">CNIC: ${p.CNIC} | ${p.Gender} | ${p.Race}</p>
                    </div>
                </div>
                
                <h3 style="margin-bottom: 20px; color: var(--danger-red);">CRIME RECORD DETAILS</h3>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 30px;">
                    <div style="background: rgba(0,0,0,0.3); padding: 15px; border-radius: 8px;"><label style="color:var(--text-dim); font-size: 0.8rem; display:block;">Type</label><strong>${c.Crime_Type}</strong></div>
                    <div style="background: rgba(0,0,0,0.3); padding: 15px; border-radius: 8px;"><label style="color:var(--text-dim); font-size: 0.8rem; display:block;">Date</label><strong>${c.Crime_Date}</strong></div>
                    <div style="background: rgba(0,0,0,0.3); padding: 15px; border-radius: 8px; grid-column: span 2;"><label style="color:var(--text-dim); font-size: 0.8rem; display:block;">Location</label><strong>${c.Crime_Location}</strong></div>
                    <div style="background: rgba(0,0,0,0.3); padding: 15px; border-radius: 8px;"><label style="color:var(--text-dim); font-size: 0.8rem; display:block;">Mental State</label><strong>${c.Mental_State}</strong></div>
                    <div style="background: rgba(0,0,0,0.3); padding: 15px; border-radius: 8px;"><label style="color:var(--text-dim); font-size: 0.8rem; display:block;">Status</label><span class="badge badge-medium">${c.Case_Status}</span></div>
                    <div style="background: rgba(0,0,0,0.3); padding: 15px; border-radius: 8px;"><label style="color:var(--text-dim); font-size: 0.8rem; display:block;">Severity Score</label><strong style="color: var(--danger-red);">${c.Severity_Score}</strong></div>
                    <div style="background: rgba(0,0,0,0.3); padding: 15px; border-radius: 8px;"><label style="color:var(--text-dim); font-size: 0.8rem; display:block;">Prior Crimes</label><strong>${c.Prior_Crimes_Count}</strong></div>
                </div>
                
                <div style="background: rgba(0,0,0,0.3); padding: 20px; border-radius: 8px; margin-bottom: 30px;">
                    <label style="color:var(--text-dim); font-size: 0.8rem; display:block; margin-bottom: 10px;">Officer Notes</label>
                    <p>${c.Notes || 'No notes provided.'}</p>
                </div>
                
                <button class="btn btn-danger" onclick="exportPDF('${c.Record_ID}', 'crime')">📄 EXPORT INCIDENT REPORT (PDF)</button>
            `;
            document.getElementById('crime-modal-body').innerHTML = html;
            modal.style.display = 'flex';
        });
}

function exportPDF(id, type) {
    window.open(`${API_BASE}/export/pdf?id=${id}&type=${type}`, '_blank');
}

// Module 1 Face Search
function initFaceSearchUI() {
    const dropZone = document.getElementById('drop-zone');
    const faceInput = document.getElementById('face-input');
    const scanFeedback = document.getElementById('scan-feedback');
    
    const clearBtn = document.getElementById('clear-image-btn');
    
    if(!dropZone) return;
    
    dropZone.addEventListener('click', () => faceInput.click());
    
    function handleFileSelection(file) {
        if (!file) return;
        scanFeedback.innerHTML = `<span style="color: var(--accent-teal);">Image Loaded: ${file.name}</span>`;
        dropZone.style.borderColor = "var(--accent-teal)";
        dropZone.style.boxShadow = "0 0 20px var(--accent-teal-glow)";
        
        const reader = new FileReader();
        reader.onload = (e) => {
            document.getElementById('face-preview-img').src = e.target.result;
            document.getElementById('drop-zone-content').style.display = 'none';
            document.getElementById('image-preview-container').style.display = 'block';
        };
        reader.readAsDataURL(file);
    }
    
    if(clearBtn) {
        clearBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            faceInput.value = "";
            document.getElementById('face-preview-img').src = "";
            document.getElementById('drop-zone-content').style.display = 'block';
            document.getElementById('image-preview-container').style.display = 'none';
            scanFeedback.innerHTML = "";
            dropZone.style.borderColor = "var(--glass-border)";
            dropZone.style.boxShadow = "none";
        });
    }
    
    faceInput.addEventListener('change', (e) => {
        if(e.target.files.length > 0) handleFileSelection(e.target.files[0]);
    });
    
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.style.background = "rgba(0, 255, 209, 0.1)";
    });
    
    dropZone.addEventListener('dragleave', (e) => {
        e.preventDefault();
        dropZone.style.background = "rgba(0,0,0,0.3)";
    });
    
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.style.background = "rgba(0,0,0,0.3)";
        if(e.dataTransfer.files.length > 0) {
            faceInput.files = e.dataTransfer.files;
            handleFileSelection(e.dataTransfer.files[0]);
        }
    });
}

async function performFaceSearch() {
    const input = document.getElementById('face-input');
    const feedback = document.getElementById('scan-feedback');
    
    if (!input.files[0]) {
        feedback.innerHTML = '<span style="color: var(--danger-red);">ERROR: No image provided.</span>';
        return;
    }
    
    feedback.innerHTML = '<span style="color: var(--accent-teal); animation: pulse-danger 1s infinite;">Running DeepFace VGG-Face Match... [||||||||||||]</span>';
    
    const formData = new FormData();
    formData.append('image', input.files[0]);
    
    try {
        const res = await fetch(`${API_BASE}/face-search`, { method: 'POST', body: formData });
        const data = await res.json();
        
        if (data.cnic) {
            feedback.innerHTML = `<span style="color: #4ADE80;">Match Found! CNIC: ${data.cnic}</span>`;
            setTimeout(() => openProfile(data.cnic), 1000);
        } else {
            feedback.innerHTML = '<span style="color: var(--danger-red);">⚠️ Criminal Not Registered</span>';
            document.getElementById('drop-zone').style.borderColor = "var(--danger-red)";
        }
    } catch (e) {
        feedback.innerHTML = '<span style="color: var(--danger-red);">Error processing image</span>';
    }
}

// Module 3 Record Management
function showRecordTab(tabId) {
    document.querySelectorAll('.record-subtab').forEach(t => t.style.display = 'none');
    document.querySelectorAll('#module-records .btn').forEach(b => b.style.boxShadow = 'none');
    
    document.getElementById(`subtab-${tabId}`).style.display = 'block';
    document.getElementById(`tab-${tabId}`).style.boxShadow = '0 0 15px var(--accent-teal-glow)';
}

async function handleRegistration(e) {
    e.preventDefault();
    const formData = new FormData(e.target);
    
    try {
        const res = await fetch(`${API_BASE}/register`, { method: 'POST', body: formData });
        const data = await res.json();
        
        if (data.success) {
            alert("Criminal Registered Successfully!");
            e.target.reset();
        } else if (data.error === "duplicate") {
            alert(`Duplicate detected! Face matches CNIC: ${data.cnic}. Redirecting to Add Crime.`);
            showRecordTab('add-crime');
            document.getElementById('add-crime-cnic').value = data.cnic;
            authenticateForCrime();
        } else {
            alert(data.error || "Registration failed");
        }
    } catch (e) {
        alert("Server Error");
    }
}

async function authenticateForCrime() {
    const cnic = document.getElementById('add-crime-cnic').value;
    if(!cnic) return;
    
    const res = await fetch(`${API_BASE}/criminal/${cnic}`);
    const data = await res.json();
    
    const resultDiv = document.getElementById('add-crime-auth-result');
    if(data.error) {
        resultDiv.innerHTML = `<span style="color: var(--danger-red);">CNIC not found. Must register first.</span>`;
        document.getElementById('add-crime-form-container').style.display = 'none';
    } else {
        resultDiv.innerHTML = `<div style="background: rgba(74, 222, 128, 0.1); border: 1px solid #4ADE80; padding: 10px; border-radius: 8px; color: #4ADE80;">Authenticated: ${data.profile.Name} (${data.profile.Gender}, ${data.profile.Race})</div>`;
        document.getElementById('hidden-cnic-add').value = cnic;
        document.getElementById('add-crime-form-container').style.display = 'block';
    }
}

async function handleAddCrime(event) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = Object.fromEntries(formData.entries());
    
    const res = await fetch(`${API_BASE}/crime/add`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });
    
    if (res.ok) {
        alert("Crime record logged successfully.");
        event.target.reset();
        document.getElementById('add-crime-form-container').style.display = 'none';
        document.getElementById('add-crime-cnic').value = '';
    } else {
        const err = await res.json();
        alert("Error: " + err.error);
    }
}

// Map Picker Logic
let pickerCoords = null;

function openMapPicker(target) {
    const modal = document.getElementById('map-picker-modal');
    modal.style.display = 'flex';
    
    const frame = document.getElementById('picker-map-frame');
    frame.src = `${API_BASE}/map-picker-html`;
    
    pickerCoords = null;
    document.getElementById('picker-status').innerText = "Click map to select location";
}

window.addEventListener('message', function(event) {
    if (event.data.type === 'locationSelected') {
        pickerCoords = { lat: event.data.lat, lng: event.data.lng };
        document.getElementById('picker-status').innerText = `LOCATED: ${pickerCoords.lat.toFixed(5)}, ${pickerCoords.lng.toFixed(5)}`;
    }
});

function confirmMapSelection() {
    if (!pickerCoords) {
        alert("Identify a point on the map first.");
        return;
    }
    
    document.getElementById('crime-lat').value = pickerCoords.lat;
    document.getElementById('crime-lng').value = pickerCoords.lng;
    
    closeModal('map-picker-modal');
}

async function searchInsidePicker() {
    const query = document.getElementById('picker-search-input').value;
    if (!query) return;
    
    const res = await fetch(`${API_BASE}/geocode?q=${encodeURIComponent(query)}`);
    const data = await res.json();
    
    if (data.lat && data.lng) {
        const frame = document.getElementById('picker-map-frame');
        frame.contentWindow.postMessage({ type: 'panTo', lat: data.lat, lng: data.lng, zoom: 15 }, '*');
    } else {
        alert("Location not found.");
    }
}

async function fetchForEdit() {
    const cnic = document.getElementById('edit-cnic').value;
    if(!cnic) return;
    
    const res = await fetch(`${API_BASE}/criminal/${cnic}`);
    const data = await res.json();
    const container = document.getElementById('edit-container');
    
    if(data.error) {
        container.style.display = 'block';
        container.innerHTML = `<p style="color: var(--danger-red);">CNIC not found.</p>`;
        return;
    }
    
    container.style.display = 'block';
    container.innerHTML = `
        <div class="card" style="border-color: var(--danger-red);">
            <h3 style="color: var(--danger-red); margin-bottom: 15px;">DANGER ZONE: Permanent Deletion</h3>
            <p style="margin-bottom: 20px; color: var(--text-dim);">Deleting the master record will cascade and permanently destroy all crime history and biometric data.</p>
            <button class="btn btn-danger" onclick="deleteMasterRecord('${cnic}')">DELETE ENTIRE RECORD</button>
        </div>
        
        <h3 style="margin: 30px 0 20px; border-bottom: 1px solid var(--glass-border); padding-bottom: 10px;">Crime History (${data.profile.Name})</h3>
        <div style="display: grid; gap: 15px;">
            ${data.crimes.map(c => `
                <div style="background: rgba(0,0,0,0.3); border: 1px solid rgba(255,255,255,0.1); padding: 15px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <strong style="color: var(--accent-teal); font-size: 1.1rem;">${c.Crime_Type}</strong>
                        <p style="color: var(--text-dim); font-size: 0.9rem;">${c.Crime_Date} | ${c.Crime_Location}</p>
                    </div>
                    <button class="btn btn-danger" style="padding: 8px 15px;" onclick="deleteCrimeRecord(${c.Record_ID}, '${cnic}')">DELETE CRIME</button>
                </div>
            `).join('')}
        </div>
    `;
}

async function deleteMasterRecord(cnic) {
    if(!confirm("This will permanently delete the criminal and ALL associated crimes. Confirm?")) return;
    const res = await fetch(`${API_BASE}/criminal/${cnic}`, { method: 'DELETE' });
    if(res.ok) {
        alert("Master record deleted.");
        document.getElementById('edit-container').style.display = 'none';
        document.getElementById('edit-cnic').value = '';
    }
}

async function deleteCrimeRecord(recordId, cnic) {
    if(!confirm("Delete this specific crime incident? This will recalculate prior crime counts.")) return;
    const res = await fetch(`${API_BASE}/crime/${recordId}`, { method: 'DELETE' });
    if(res.ok) {
        alert("Crime deleted and data recalculated.");
        fetchForEdit(); // refresh
    }
}

// Module 5 Hotspots
let currentHotspots = [];

async function performMapSearch() {
    const input = document.getElementById('map-search-input');
    const query = input.value;
    const type = document.getElementById('map-search-type').value;
    
    if(!query) return;
    console.log("Locating:", query, type);
    
    if (type === 'hotspot') {
        const id = parseInt(query.replace(/[^0-9]/g, ''));
        const hotspot = currentHotspots.find(h => h.id === id);
        if (hotspot) {
            panMapTo(hotspot.centroid[0], hotspot.centroid[1], `Hotspot #${id}`);
        } else {
            alert("Hotspot ID not found.");
        }
    } else {
        const res = await fetch(`${API_BASE}/search/locations?q=${encodeURIComponent(query)}`);
        const results = await res.json();
        console.log("Search Results:", results);
        
        if (results.length > 0) {
            panMapTo(results[0].lat, results[0].lng, results[0].name);
        } else {
            document.getElementById('map-search-results').style.display = 'none';
            alert("No matching locations found in database.");
        }
    }
}

// Attach listeners specifically when module loads
function attachHotspotListeners() {
    const input = document.getElementById('map-search-input');
    if (!input) return;
    
    input.oninput = async (e) => {
        const query = e.target.value;
        const type = document.getElementById('map-search-type').value;
        const dropdown = document.getElementById('map-search-results');
        
        if (query.length < 2 || type !== 'location') {
            dropdown.style.display = 'none';
            return;
        }
        
        try {
            const res = await fetch(`${API_BASE}/search/locations?q=${encodeURIComponent(query)}`);
            const results = await res.json();
            
            if (results.length > 0) {
                dropdown.innerHTML = results.map(r => `
                    <div style="padding: 15px; border-bottom: 1px solid rgba(0, 255, 209, 0.1); cursor: pointer; transition: 0.2s;" onmouseover="this.style.background='rgba(0,255,209,0.1)'" onmouseout="this.style.background='transparent'" onclick="panMapTo(${r.lat}, ${r.lng}, '${r.name.replace(/'/g, "\\'")}')">
                        <div style="color: var(--text-white); font-weight: 500; font-size: 1rem; margin-bottom: 5px;">${r.name}</div>
                        <div style="color: var(--accent-teal); font-size: 0.8rem; font-family: var(--font-heading); letter-spacing: 1px;">MATCH CONFIDENCE: ${r.confidence}%</div>
                    </div>
                `).join('');
                dropdown.style.display = 'block';
            } else {
                dropdown.style.display = 'none';
            }
        } catch(e) {
            console.error("Search fetch failed:", e);
        }
    };
}

function panMapTo(lat, lng, name) {
    const mapFrame = document.getElementById('hotspot-map-frame');
    mapFrame.contentWindow.postMessage({ type: 'panTo', lat: lat, lng: lng, zoom: 17 }, '*');
    document.getElementById('map-search-results').style.display = 'none';
    document.getElementById('map-search-input').value = name;
}

async function initHotspots() {
    document.getElementById('map-loading').style.display = 'flex';
    attachHotspotListeners(); // Activate real-time search
    
    try {
        const res = await fetch(`${API_BASE}/hotspots`);
        const data = await res.json();
        currentHotspots = data.hotspots;
        
        // Load iframe map
        const mapFrame = document.getElementById('hotspot-map-frame');
        mapFrame.srcdoc = data.map_html;
        
        mapFrame.onload = () => {
            document.getElementById('map-loading').style.display = 'none';
        };
        
        // Render List
        const listContainer = document.getElementById('hotspot-list');
        listContainer.innerHTML = data.hotspots.map(h => `
            <div class="card" style="border-top: 4px solid var(--danger-red);">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                    <h3 style="color: var(--danger-red);">Cluster ID: ${h.id}</h3>
                    <span class="badge badge-high">${h.count} Incidents</span>
                </div>
                <p style="color: var(--text-dim); margin-bottom: 10px;">Primary Type: <strong style="color: var(--text-white);">${h.primary_type}</strong></p>
                <p style="color: var(--text-dim); font-size: 0.9rem;">Lat/Lng: ${h.centroid[0].toFixed(4)}, ${h.centroid[1].toFixed(4)}</p>
            </div>
        `).join('');
    } catch(e) {
        console.error("Hotspots failed:", e);
    }
}
