function renderLikelihoodWidget(likelihood) {
    if (!likelihood) return '';

    // Determine colors based on probability
    let ringColor = '#4ADE80'; // Low / Green
    if (likelihood.probability >= 30) ringColor = '#FBBF24'; // Medium / Amber
    if (likelihood.probability >= 70) ringColor = '#FF3B5C'; // High / Red

    // Create a mini SHAP bar chart HTML
    const shapBars = likelihood.shap.map(s => {
        const width = Math.min(100, Math.abs(s.value) * 100);
        const color = s.value > 0 ? 'var(--danger-red)' : 'var(--accent-teal)'; // Red pushes risk up, Teal pushes down
        return `
            <div style="margin-bottom: 8px;">
                <div style="display: flex; justify-content: space-between; font-size: 0.7rem; color: var(--text-dim); text-transform: uppercase; margin-bottom: 3px;">
                    <span>${s.feature.replace(/_/g, ' ')}</span>
                    <span>${s.value > 0 ? '+' : ''}${s.value.toFixed(2)}</span>
                </div>
                <div style="background: rgba(255,255,255,0.05); height: 6px; border-radius: 3px; overflow: hidden;">
                    <div style="background: ${color}; height: 100%; width: ${width}%;"></div>
                </div>
            </div>
        `;
    }).join('');

    return `
        <div class="card" style="border: 1px solid var(--glass-border); padding: 25px;">
            <h3 style="color: var(--text-white); margin-bottom: 20px; font-size: 1.1rem;">AI LIKELIHOOD ANALYSIS</h3>
            
            <div style="display: flex; gap: 30px; align-items: center;">
                <!-- Circular Gauge -->
                <div style="position: relative; width: 120px; height: 120px; flex-shrink: 0;">
                    <svg width="120" height="120" viewBox="0 0 120 120">
                        <circle cx="60" cy="60" r="50" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="10" />
                        <circle cx="60" cy="60" r="50" fill="none" stroke="${ringColor}" stroke-width="10" 
                            stroke-dasharray="314" stroke-dashoffset="${314 - (314 * likelihood.probability / 100)}" 
                            stroke-linecap="round" transform="rotate(-90 60 60)" 
                            style="transition: stroke-dashoffset 1s ease-out;" />
                    </svg>
                    <div style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; display: flex; flex-direction: column; justify-content: center; align-items: center;">
                        <span style="font-family: var(--font-heading); font-size: 1.8rem; font-weight: bold; color: ${ringColor}; line-height: 1;">${likelihood.probability}%</span>
                        <span style="font-size: 0.6rem; color: var(--text-dim); text-transform: uppercase; margin-top: 2px;">Recidivism</span>
                    </div>
                </div>

                <!-- Text & SHAP -->
                <div style="flex: 1;">
                    <p style="font-family: var(--font-heading); font-size: 1.1rem; color: var(--text-white); margin-bottom: 15px;">
                        Predicted Time to Reoffend: <strong style="color: var(--danger-red);">${likelihood.predicted_days} days</strong>
                    </p>
                    <div>
                        <p style="font-size: 0.8rem; color: var(--text-dim); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 10px;">Top SHAP Feature Contributions</p>
                        ${shapBars}
                    </div>
                </div>
            </div>
        </div>
    `;
}
