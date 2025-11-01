let videoStream = null;

// Weather Functions
async function getWeather() {
    const city = document.getElementById('city-input').value.trim();
    if (!city) {
        alert('Please enter a city name');
        return;
    }

    const weatherContent = document.getElementById('weather-content');
    weatherContent.innerHTML = '<div class="weather-card"><p class="loading">Loading weather data...</p></div>';

    try {
        const response = await fetch(`/api/weather?city=${encodeURIComponent(city)}`);
        const data = await response.json();

        if (response.ok) {
            displayWeather(data);
        } else {
            weatherContent.innerHTML = `<div class="weather-card"><p class="result-error">Error: ${data.error}</p></div>`;
        }
    } catch (error) {
        weatherContent.innerHTML = `<div class="weather-card"><p class="result-error">Error fetching weather: ${error.message}</p></div>`;
    }
}

function displayWeather(data) {
    const weatherContent = document.getElementById('weather-content');
    const current = data.current;
    const today = data.today;
    
    let html = `
        <div class="weather-card">
            <div class="weather-current">
                <div class="weather-location">📍 ${data.location.name}, ${data.location.country}</div>
                <div class="weather-temp">${current.temperature}°C</div>
            </div>
            <div class="weather-details">
                <div class="weather-detail-item">
                    <div class="weather-detail-label">Max Temp</div>
                    <div class="weather-detail-value">${today.max_temp}°C</div>
                </div>
                <div class="weather-detail-item">
                    <div class="weather-detail-label">Min Temp</div>
                    <div class="weather-detail-value">${today.min_temp}°C</div>
                </div>
                <div class="weather-detail-item">
                    <div class="weather-detail-label">Humidity</div>
                    <div class="weather-detail-value">${today.avg_humidity}%</div>
                </div>
                <div class="weather-detail-item">
                    <div class="weather-detail-label">Avg Temp</div>
                    <div class="weather-detail-value">${today.avg_temp}°C</div>
                </div>
                <div class="weather-detail-item">
                    <div class="weather-detail-label">Rainfall</div>
                    <div class="weather-detail-value">${today.total_rainfall} mm</div>
                </div>
            </div>
            <div class="weather-forecast">
                <div class="forecast-title">7-Day Forecast</div>
                <div class="forecast-items">
    `;
    
    data.forecast.forEach(day => {
        const date = new Date(day.date);
        const dayName = date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
        html += `
            <div class="forecast-item">
                <div class="forecast-date">${dayName}</div>
                <div class="forecast-temp">${day.max_temp}° / ${day.min_temp}°</div>
                <div style="font-size: 0.85rem; color: #666; margin-top: 5px;">${day.precipitation}mm</div>
            </div>
        `;
    });
    
    html += `
                </div>
            </div>
        </div>
    `;
    
    weatherContent.innerHTML = html;
}

// Load weather on page load
window.addEventListener('load', () => {
    getWeather();
    loadCropRotation();
    loadPaddyPrices();
});

// Camera Functions
async function startCamera() {
    const video = document.getElementById('video');
    const canvas = document.getElementById('canvas');
    const placeholder = document.getElementById('camera-placeholder');
    
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ 
            video: { facingMode: 'environment' } // Use back camera if available
        });
        videoStream = stream;
        video.srcObject = stream;
        video.style.display = 'block';
        placeholder.style.display = 'none';
    } catch (error) {
        alert('Error accessing camera: ' + error.message);
    }
}

function captureImage() {
    const video = document.getElementById('video');
    const canvas = document.getElementById('canvas');
    const placeholder = document.getElementById('camera-placeholder');
    
    if (!videoStream) {
        alert('Please start the camera first');
        return;
    }
    
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0);
    
    canvas.toBlob((blob) => {
        analyzeImage(blob);
    }, 'image/jpeg', 0.9);
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        analyzeImage(file);
    }
}

// Helper function to format disease name for display
function formatDiseaseName(disease) {
    return disease.replace(/___/g, ' - ').replace(/_/g, ' ');
}

// Helper function to get severity color
function getSeverityColor(severity) {
    const colors = {
        "None": "#4ade80",
        "Very Low": "#93c5fd",
        "Low": "#fbbf24",
        "Medium": "#f97316",
        "High": "#ef4444",
        "Unknown": "#6b7280"
    };
    return colors[severity] || "#6b7280";
}

// Helper function to get stage icon
function getStageIcon(stage) {
    const icons = {
        "healthy": "✅",
        "initial": "🔍",
        "early": "⚠️",
        "moderate": "🔶",
        "critical": "🚨",
        "unknown": "❓"
    };
    return icons[stage] || "❓";
}

// Helper function to display disease detection results
function displayDiseaseResult(data, resultBox) {
    const diseaseName = formatDiseaseName(data.disease);
    const conditionStage = data.condition_stage || {};
    const severityLevel = data.severity_level || "Unknown";
    const remedies = data.remedies || {};
    
    const severityColor = getSeverityColor(severityLevel);
    const stageIcon = getStageIcon(conditionStage.stage || "unknown");
    
    let html = `
        <div class="result-success disease-result">
            <h3>🔬 Detection Result</h3>
            <div class="disease-info">
                <div class="disease-item">
                    <span class="disease-label">Disease:</span>
                    <span class="disease-value">${diseaseName}</span>
                </div>
                <div class="disease-item">
                    <span class="disease-label">Confidence:</span>
                    <span class="disease-value">${data.confidence}%</span>
                </div>
            </div>
            
            <div class="disease-status">
                <div class="status-card">
                    <div class="status-header">
                        ${stageIcon} <strong>Crop Condition/Stage</strong>
                    </div>
                    <div class="status-content">
                        <span class="stage-badge stage-${conditionStage.stage || 'unknown'}">${(conditionStage.stage || 'Unknown').charAt(0).toUpperCase() + (conditionStage.stage || 'Unknown').slice(1)}</span>
                        <p class="stage-description">${conditionStage.description || 'Not available'}</p>
                    </div>
                </div>
                
                <div class="status-card">
                    <div class="status-header">
                        📊 <strong>Severity Level</strong>
                    </div>
                    <div class="status-content">
                        <span class="severity-badge" style="background-color: ${severityColor};">
                            ${severityLevel}
                        </span>
                    </div>
                </div>
            </div>
            
            <div class="remedies-section">
                <h4>💊 Treatment & Recommendations</h4>
                <div class="remedies-grid">
    `;
    
    if (remedies.fungicide || remedies.maintenance) {
        html += `
                    <div class="remedy-item">
                        <div class="remedy-icon">🧪</div>
                        <div class="remedy-content">
                            <strong>${remedies.fungicide ? 'Fungicide/Pesticide:' : 'Maintenance:'}</strong>
                            <p>${remedies.fungicide || remedies.maintenance || 'Not specified'}</p>
                        </div>
                    </div>
        `;
    }
    
    if (remedies.application) {
        html += `
                    <div class="remedy-item">
                        <div class="remedy-icon">📅</div>
                        <div class="remedy-content">
                            <strong>Application Frequency:</strong>
                            <p>${remedies.application}</p>
                        </div>
                    </div>
        `;
    }
    
    if (remedies.duration) {
        html += `
                    <div class="remedy-item">
                        <div class="remedy-icon">⏱️</div>
                        <div class="remedy-content">
                            <strong>Duration:</strong>
                            <p>${remedies.duration}</p>
                        </div>
                    </div>
        `;
    }
    
    if (remedies.fertilizer) {
        html += `
                    <div class="remedy-item">
                        <div class="remedy-icon">🌿</div>
                        <div class="remedy-content">
                            <strong>Fertilizer Recommendation:</strong>
                            <p>${remedies.fertilizer}</p>
                        </div>
                    </div>
        `;
    }
    
    if (remedies.additional) {
        html += `
                    <div class="remedy-item">
                        <div class="remedy-icon">📝</div>
                        <div class="remedy-content">
                            <strong>Additional Measures:</strong>
                            <p>${remedies.additional}</p>
                        </div>
                    </div>
        `;
    }
    
    html += `
                </div>
            </div>
        </div>
    `;
    
    resultBox.innerHTML = html;
}

async function analyzeImage(imageBlob) {
    const resultBox = document.getElementById('disease-result');
    resultBox.innerHTML = '<p class="loading">Analyzing image...</p>';
    resultBox.classList.add('show');
    
    try {
        let response;
        
        // Handle File or Blob objects using FormData
        if (imageBlob instanceof File || imageBlob instanceof Blob) {
            const formData = new FormData();
            // Convert Blob to File if needed for proper filename
            const file = imageBlob instanceof File 
                ? imageBlob 
                : new File([imageBlob], 'capture.jpg', { type: 'image/jpeg' });
            formData.append('image', file);
            
            response = await fetch('/api/crop-disease', {
                method: 'POST',
                body: formData
            });
        } else if (typeof imageBlob === 'string') {
            // Handle base64 string
            response = await fetch('/api/crop-disease', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ image: imageBlob })
            });
        } else {
            // Convert to blob if needed
            const reader = new FileReader();
            reader.onloadend = async () => {
                const base64data = reader.result;
                const response = await fetch('/api/crop-disease', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ image: base64data })
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    displayDiseaseResult(data, resultBox);
                } else {
                    resultBox.innerHTML = `<div class="result-error">Error: ${data.error}</div>`;
                }
            };
            reader.readAsDataURL(imageBlob);
            return;
        }
        
        const data = await response.json();
        
        if (response.ok) {
            displayDiseaseResult(data, resultBox);
        } else {
            resultBox.innerHTML = `<div class="result-error">Error: ${data.error}</div>`;
        }
    } catch (error) {
        resultBox.innerHTML = `<div class="result-error">Error: ${error.message}</div>`;
    }
}

// Soil Report PDF Extraction
async function handleSoilReportUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const statusDiv = document.getElementById('pdf-extraction-status');
    statusDiv.innerHTML = '<p class="loading">Extracting data from PDF...</p>';
    statusDiv.classList.add('show');
    
    try {
        const formData = new FormData();
        formData.append('pdf', file);
        
        const response = await fetch('/api/extract-soil-report', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (response.ok && result.success) {
            const data = result.data;
            
            // Auto-fill form fields
            if (data.crop) {
                document.getElementById('crop-name').value = data.crop;
            }
            if (data.soil_type) {
                document.getElementById('soil-type').value = data.soil_type;
            }
            if (data.nitrogen !== null && data.nitrogen !== undefined) {
                document.getElementById('nitrogen').value = data.nitrogen;
            }
            if (data.phosphorus !== null && data.phosphorus !== undefined) {
                document.getElementById('phosphorus').value = data.phosphorus;
            }
            if (data.potassium !== null && data.potassium !== undefined) {
                document.getElementById('potassium').value = data.potassium;
            }
            
            statusDiv.innerHTML = `
                <div class="result-success">
                    <h4>✅ Data Extracted Successfully!</h4>
                    <p>Form fields have been auto-filled. Please review and adjust if needed.</p>
                    <details style="margin-top: 10px;">
                        <summary style="cursor: pointer; color: #2e7d32;">View extracted data</summary>
                        <pre style="margin-top: 10px; padding: 10px; background: #f5f5f5; border-radius: 5px; font-size: 0.85rem; overflow-x: auto;">${JSON.stringify(data, null, 2)}</pre>
                    </details>
                </div>
            `;
        } else {
            statusDiv.innerHTML = `
                <div class="result-error">
                    <h4>❌ Extraction Failed</h4>
                    <p>${result.error || 'Could not extract data from PDF'}</p>
                    <p style="font-size: 0.9rem; margin-top: 10px;">Please enter data manually or try a different PDF format.</p>
                </div>
            `;
        }
    } catch (error) {
        statusDiv.innerHTML = `<div class="result-error">Error: ${error.message}</div>`;
    }
}

// Soil Image Recognition
let soilVideoStream = null;
const soilVideo = document.createElement('video');
const soilCanvas = document.createElement('canvas');

async function captureSoilImage() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ 
            video: { facingMode: 'environment' }
        });
        soilVideoStream = stream;
        soilVideo.srcObject = stream;
        soilVideo.autoplay = true;
        soilVideo.playsinline = true;
        
        // Show video in a modal or overlay
        showSoilCaptureModal();
    } catch (error) {
        alert('Error accessing camera: ' + error.message);
    }
}

function showSoilCaptureModal() {
    // Create modal
    const modal = document.createElement('div');
    modal.id = 'soil-capture-modal';
    modal.style.cssText = `
        position: fixed; top: 0; left: 0; width: 100%; height: 100%;
        background: rgba(0,0,0,0.8); z-index: 10000; display: flex;
        flex-direction: column; align-items: center; justify-content: center;
    `;
    
    const container = document.createElement('div');
    container.style.cssText = `
        background: white; border-radius: 15px; padding: 20px;
        max-width: 90%; max-height: 90%; text-align: center;
    `;
    
    soilVideo.style.cssText = 'width: 100%; max-width: 500px; border-radius: 10px; margin-bottom: 15px;';
    soilVideo.id = 'soil-video-preview';
    
    const captureBtn = document.createElement('button');
    captureBtn.textContent = '📸 Capture & Analyze';
    captureBtn.className = 'btn-primary';
    captureBtn.onclick = () => {
        soilCanvas.width = soilVideo.videoWidth;
        soilCanvas.height = soilVideo.videoHeight;
        const ctx = soilCanvas.getContext('2d');
        ctx.drawImage(soilVideo, 0, 0);
        
        soilCanvas.toBlob((blob) => {
            analyzeSoilImage(blob);
            closeSoilModal();
        }, 'image/jpeg', 0.9);
    };
    
    const closeBtn = document.createElement('button');
    closeBtn.textContent = 'Cancel';
    closeBtn.className = 'btn-secondary';
    closeBtn.style.marginLeft = '10px';
    closeBtn.onclick = closeSoilModal;
    
    container.appendChild(soilVideo);
    container.appendChild(document.createElement('br'));
    container.appendChild(captureBtn);
    container.appendChild(closeBtn);
    modal.appendChild(container);
    document.body.appendChild(modal);
}

function closeSoilModal() {
    if (soilVideoStream) {
        soilVideoStream.getTracks().forEach(track => track.stop());
        soilVideoStream = null;
    }
    const modal = document.getElementById('soil-capture-modal');
    if (modal) modal.remove();
}

async function handleSoilImageUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    analyzeSoilImage(file);
}

async function analyzeSoilImage(imageBlob) {
    const resultDiv = document.getElementById('soil-detection-result');
    resultDiv.innerHTML = '<p class="loading" style="font-size: 0.9rem;">Analyzing soil image...</p>';
    resultDiv.classList.add('show');
    
    try {
        const formData = new FormData();
        const file = imageBlob instanceof File 
            ? imageBlob 
            : new File([imageBlob], 'soil.jpg', { type: 'image/jpeg' });
        formData.append('image', file);
        
        const response = await fetch('/api/recognize-soil', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (response.ok) {
            // Check if image was rejected
            if (result.rejected) {
                let validationDetails = '';
                if (result.validation_score !== undefined) {
                    validationDetails = `<p style="margin: 5px 0 0 0; font-size: 0.8rem; color: #666;">Validation Score: ${result.validation_score}/100</p>`;
                }
                if (result.detected_issues && result.detected_issues.length > 0) {
                    const issuesText = result.detected_issues.join(', ').replace(/_/g, ' ');
                    validationDetails += `<p style="margin: 5px 0 0 0; font-size: 0.8rem; color: #666;">Issues: ${issuesText}</p>`;
                }
                
                resultDiv.innerHTML = `
                    <div class="soil-detection-rejected">
                        <span style="color: #f44336;">⚠</span>
                        <strong>${result.error || 'Image Rejected'}</strong>
                        ${result.detailed_error ? `<p style="margin: 5px 0 0 0; font-size: 0.85rem;">${result.detailed_error}</p>` : ''}
                        ${validationDetails}
                        <p style="margin: 5px 0 0 0; font-size: 0.8rem; color: #666;">Please upload a clear photo of soil for accurate classification.</p>
                    </div>
                `;
                // Don't update dropdown if rejected
                return;
            }
            
            // Check validation score display
            let validationHtml = '';
            if (result.validation_score !== undefined) {
                let validationColor = '#4caf50';
                if (result.validation_score < 70) {
                    validationColor = '#fbbf24';
                } else if (result.validation_score < 85) {
                    validationColor = '#4caf50';
                }
                validationHtml = `<span style="font-size: 0.75rem; color: ${validationColor}; margin-left: 10px;">(Validation: ${result.validation_score}/100)</span>`;
            }
            
            // Check for warnings
            let warningHtml = '';
            if (result.warning) {
                warningHtml = `<div style="margin-top: 8px; padding: 8px; background: #fff3cd; border-left: 3px solid #ffc107; border-radius: 4px; font-size: 0.85rem; color: #856404;">
                    <strong>⚠ Note:</strong> ${result.warning}
                </div>`;
            }
            
            // Update soil type dropdown only if not rejected
            const soilSelect = document.getElementById('soil-type');
            if (result.soil_type && result.soil_type !== 'Invalid' && result.soil_type !== 'Unknown') {
                soilSelect.value = result.soil_type;
            }
            
            // Determine confidence color
            let confidenceColor = '#4caf50'; // Green for high confidence
            if (result.confidence < 50) {
                confidenceColor = '#f44336'; // Red for low confidence
            } else if (result.confidence < 70) {
                confidenceColor = '#fbbf24'; // Yellow for medium confidence
            }
            
            resultDiv.innerHTML = `
                <div class="soil-detection-success">
                    <span style="color: ${confidenceColor};">✓</span>
                    <strong>Detected: ${result.soil_type}</strong>
                    <span style="font-size: 0.85rem; color: #666;">(${result.confidence}% confidence)</span>
                    ${validationHtml}
                    ${result.message ? `<p style="margin: 5px 0 0 0; font-size: 0.8rem; color: #666;">${result.message}</p>` : ''}
                </div>
                ${warningHtml}
            `;
        } else {
            resultDiv.innerHTML = `
                <div class="soil-detection-error">
                    <span style="color: #f44336;">✗</span>
                    Error: ${result.error || 'Unknown error occurred'}
                </div>
            `;
        }
    } catch (error) {
        resultDiv.innerHTML = `
            <div class="soil-detection-error">
                <span style="color: #f44336;">✗</span>
                Error: ${error.message}
            </div>
        `;
    }
}

// Report-Based Fertilizer Recommendation
function handleReportFileSelect(event) {
    const file = event.target.files[0];
    const fileNameDisplay = document.getElementById('file-name-display');
    if (file) {
        fileNameDisplay.textContent = file.name;
    } else {
        fileNameDisplay.textContent = 'Choose PDF or Text file';
    }
}

document.getElementById('report-fertilizer-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const crop = document.getElementById('report-crop-name').value.trim();
    const fileInput = document.getElementById('soil-report-file');
    const file = fileInput.files[0];
    
    if (!crop) {
        alert('Please enter a crop name');
        return;
    }
    
    if (!file) {
        alert('Please select a soil report file (PDF or Text)');
        return;
    }
    
    const resultBox = document.getElementById('report-analysis-result');
    resultBox.innerHTML = '<p class="loading">Analyzing soil report and comparing with crop standards...</p>';
    resultBox.classList.add('show');
    
    try {
        const formData = new FormData();
        formData.append('crop', crop);
        formData.append('soil_report', file);
        
        const response = await fetch('/api/fertilizer/recommend', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (response.ok && result.success) {
            displayReportAnalysis(result, resultBox);
        } else {
            resultBox.innerHTML = `<div class="result-error">Error: ${result.error || 'Failed to analyze report'}</div>`;
        }
    } catch (error) {
        resultBox.innerHTML = `<div class="result-error">Error: ${error.message}</div>`;
    }
});

function displayReportAnalysis(result, resultBox) {
    const comparison = result.comparison || {};
    const recommendations = result.recommendations || {};
    const analysis = comparison.analysis || {};
    
    // Check if soil is balanced
    if (recommendations.is_balanced) {
        resultBox.innerHTML = `
            <div class="result-success balanced-soil-result">
                <div class="balanced-icon">✅</div>
                <h3>${recommendations.message || 'Soil is Balanced!'}</h3>
                <p class="balanced-description">${recommendations.explanation || 'All NPK values are within ±5% of the standard values for this crop.'}</p>
                <div class="npk-comparison-table">
                    <table>
                        <thead>
                            <tr>
                                <th>Nutrient</th>
                                <th>Soil Value</th>
                                <th>Standard Value</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td>Nitrogen (N)</td>
                                <td>${analysis.nitrogen?.soil_value ?? 'N/A'} kg/ha</td>
                                <td>${analysis.nitrogen?.standard_value ?? 'N/A'} kg/ha</td>
                                <td><span class="status-badge status-sufficient">Sufficient</span></td>
                            </tr>
                            <tr>
                                <td>Phosphorus (P)</td>
                                <td>${analysis.phosphorus?.soil_value ?? 'N/A'} kg/ha</td>
                                <td>${analysis.phosphorus?.standard_value ?? 'N/A'} kg/ha</td>
                                <td><span class="status-badge status-sufficient">Sufficient</span></td>
                            </tr>
                            <tr>
                                <td>Potassium (K)</td>
                                <td>${analysis.potassium?.soil_value ?? 'N/A'} kg/ha</td>
                                <td>${analysis.potassium?.standard_value ?? 'N/A'} kg/ha</td>
                                <td><span class="status-badge status-sufficient">Sufficient</span></td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
        return;
    }
    
    // Display recommendations for unbalanced soil
    let comparisonHtml = '';
    if (comparison.analysis) {
        comparisonHtml = '<div class="npk-comparison-table"><h4>📊 NPK Comparison with Standards:</h4><table><thead><tr><th>Nutrient</th><th>Soil Value</th><th>Standard</th><th>Difference</th><th>Status</th></tr></thead><tbody>';
        
        ['nitrogen', 'phosphorus', 'potassium'].forEach(nutrient => {
            const nutrient_data = comparison.analysis[nutrient] || {};
            const status = nutrient_data.status || 'unknown';
            const statusClass = status === 'sufficient' ? 'status-sufficient' : 
                              status === 'deficient' ? 'status-deficient' : 'status-excess';
            const statusText = status.charAt(0).toUpperCase() + status.slice(1);
            
            comparisonHtml += `
                <tr>
                    <td>${nutrient.charAt(0).toUpperCase()} (${nutrient.charAt(0).toUpperCase() === 'N' ? 'N' : nutrient.charAt(0).toUpperCase() === 'P' ? 'P' : 'K'})</td>
                    <td>${nutrient_data.soil_value ?? 'N/A'} kg/ha</td>
                    <td>${nutrient_data.standard_value ?? 'N/A'} kg/ha</td>
                    <td>${nutrient_data.difference_absolute !== null ? (nutrient_data.difference_absolute > 0 ? '+' : '') + nutrient_data.difference_absolute.toFixed(1) : 'N/A'} kg/ha</td>
                    <td><span class="status-badge ${statusClass}">${statusText}</span></td>
                </tr>
            `;
        });
        comparisonHtml += '</tbody></table></div>';
    }
    
    let reasoningHtml = '';
    if (recommendations.reasoning && recommendations.reasoning.length > 0) {
        reasoningHtml = '<div class="fertilizer-reasoning"><h4>💡 Recommendation Reasoning:</h4><ul>';
        recommendations.reasoning.forEach(reason => {
            reasoningHtml += `<li>${reason}</li>`;
        });
        reasoningHtml += '</ul></div>';
    }
    
    let fertilizerHtml = '';
    if (recommendations.fertilizer_details && recommendations.fertilizer_details.length > 0) {
        fertilizerHtml = '<div class="fertilizer-info"><h4>📦 Recommended Fertilizer:</h4>';
        recommendations.fertilizer_details.forEach(fert => {
            fertilizerHtml += `
                <div class="fertilizer-card">
                    <h5>${fert.name}</h5>
                    <p>${fert.description}</p>
                    <p><strong>NPK Content:</strong> N: ${fert.nitrogen}% | P: ${fert.phosphorus || 0}% | K: ${fert.potassium || 0}%</p>
                </div>
            `;
        });
        fertilizerHtml += '</div>';
    }
    
    resultBox.innerHTML = `
        <div class="result-success fertilizer-result-enhanced">
            <div class="fertilizer-header">
                <h3>🌾 Fertilizer Recommendation</h3>
                <div class="confidence-badge" style="background-color: #4caf50;">
                    ${recommendations.confidence || 85}% Confidence
                </div>
            </div>
            ${comparisonHtml}
            ${reasoningHtml}
            ${fertilizerHtml}
        </div>
    `;
}

// Fertilizer Functions
document.getElementById('fertilizer-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const data = {
        crop: document.getElementById('crop-name').value,
        nitrogen: parseInt(document.getElementById('nitrogen').value),
        phosphorus: parseInt(document.getElementById('phosphorus').value),
        potassium: parseInt(document.getElementById('potassium').value),
        temperature: parseFloat(document.getElementById('temperature').value),
        humidity: parseFloat(document.getElementById('humidity').value),
        soil_type: document.getElementById('soil-type').value,
        rainfall: parseFloat(document.getElementById('rainfall').value)
    };
    
    const resultBox = document.getElementById('fertilizer-result');
    resultBox.innerHTML = '<p class="loading">Analyzing soil conditions and getting recommendation...</p>';
    resultBox.classList.add('show');
    
    try {
        const response = await fetch('/api/fertilizer', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            // Check if soil is balanced
            if (result.is_balanced) {
                const comparison = result.comparison || {};
                const analysis = comparison.analysis || {};
                
                resultBox.innerHTML = `
                    <div class="result-success balanced-soil-result">
                        <div class="balanced-icon">✅</div>
                        <h3>${result.message || 'Soil is Balanced!'}</h3>
                        <p class="balanced-description">All NPK values are within ±5% of the standard values for ${result.crop || 'this crop'}.</p>
                        <div class="npk-comparison-table">
                            <table>
                                <thead>
                                    <tr>
                                        <th>Nutrient</th>
                                        <th>Soil Value</th>
                                        <th>Standard Value</th>
                                        <th>Status</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr>
                                        <td>Nitrogen (N)</td>
                                        <td>${analysis.nitrogen?.soil_value ?? 'N/A'} kg/ha</td>
                                        <td>${analysis.nitrogen?.standard_value ?? 'N/A'} kg/ha</td>
                                        <td><span class="status-badge status-sufficient">Sufficient</span></td>
                                    </tr>
                                    <tr>
                                        <td>Phosphorus (P)</td>
                                        <td>${analysis.phosphorus?.soil_value ?? 'N/A'} kg/ha</td>
                                        <td>${analysis.phosphorus?.standard_value ?? 'N/A'} kg/ha</td>
                                        <td><span class="status-badge status-sufficient">Sufficient</span></td>
                                    </tr>
                                    <tr>
                                        <td>Potassium (K)</td>
                                        <td>${analysis.potassium?.soil_value ?? 'N/A'} kg/ha</td>
                                        <td>${analysis.potassium?.standard_value ?? 'N/A'} kg/ha</td>
                                        <td><span class="status-badge status-sufficient">Sufficient</span></td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                `;
                return;
            }
            
            // Determine confidence color
            let confidenceColor = '#4caf50'; // Green
            if (result.confidence < 70) {
                confidenceColor = '#fbbf24'; // Yellow
            } else if (result.confidence < 85) {
                confidenceColor = '#4caf50'; // Green
            } else {
                confidenceColor = '#2e7d32'; // Dark green
            }
            
            // Build explanations HTML (with comparison if available)
            let explanationsHtml = '';
            if (result.comparison && result.comparison.analysis) {
                const analysis = result.comparison.analysis;
                explanationsHtml = '<div class="fertilizer-explanations"><h4>📊 NPK Comparison with Crop Standards:</h4><ul>';
                
                ['nitrogen', 'phosphorus', 'potassium'].forEach(nutrient => {
                    const data = analysis[nutrient] || {};
                    if (data.soil_value !== null && data.soil_value !== undefined) {
                        const status = data.status || 'unknown';
                        const diff = data.difference_absolute !== null ? ` (${data.difference_absolute > 0 ? '+' : ''}${data.difference_absolute.toFixed(1)} kg/ha)` : '';
                        explanationsHtml += `<li>${nutrient.charAt(0).toUpperCase()}: ${data.soil_value} vs standard ${data.standard_value} kg/ha - ${status.charAt(0).toUpperCase() + status.slice(1)}${diff}</li>`;
                    }
                });
                explanationsHtml += '</ul></div>';
            } else if (result.explanations && result.explanations.length > 0) {
                explanationsHtml = '<div class="fertilizer-explanations"><h4>📊 Soil Analysis:</h4><ul>';
                result.explanations.forEach(exp => {
                    explanationsHtml += `<li>${exp}</li>`;
                });
                explanationsHtml += '</ul></div>';
            }
            
            // Build reasoning HTML
            let reasoningHtml = '';
            if (result.reasoning && result.reasoning.length > 0) {
                reasoningHtml = '<div class="fertilizer-reasoning"><h4>💡 Recommendation Reasoning:</h4><ul>';
                result.reasoning.forEach(reason => {
                    reasoningHtml += `<li>${reason}</li>`;
                });
                reasoningHtml += '</ul></div>';
            }
            
            // Fertilizer info
            let fertilizerInfoHtml = '';
            if (result.fertilizer_info) {
                const info = result.fertilizer_info;
                fertilizerInfoHtml = `
                    <div class="fertilizer-info">
                        <h4>📦 Fertilizer Details:</h4>
                        <p><strong>${result.fertilizer}</strong></p>
                        <p>${info.description}</p>
                        ${info.n_content !== undefined ? `<p>N: ${info.n_content}% | P: ${info.p_content || 0}% | K: ${info.k_content || 0}%</p>` : ''}
                    </div>
                `;
            } else if (result.fertilizer_details && result.fertilizer_details.length > 0) {
                fertilizerInfoHtml = '<div class="fertilizer-info"><h4>📦 Recommended Fertilizer:</h4>';
                result.fertilizer_details.forEach(fert => {
                    fertilizerInfoHtml += `
                        <div class="fertilizer-card">
                            <h5>${fert.name}</h5>
                            <p>${fert.description}</p>
                            <p><strong>NPK Content:</strong> N: ${fert.nitrogen}% | P: ${fert.phosphorus || 0}% | K: ${fert.potassium || 0}%</p>
                        </div>
                    `;
                });
                fertilizerInfoHtml += '</div>';
            }
            
            resultBox.innerHTML = `
                <div class="result-success fertilizer-result-enhanced">
                    <div class="fertilizer-header">
                        <h3>🌾 Recommended Fertilizer</h3>
                        <div class="confidence-badge" style="background-color: ${confidenceColor};">
                            ${result.confidence}% Confidence
                        </div>
                    </div>
                    <div class="fertilizer-main">
                        <p class="fertilizer-name">${result.fertilizer || 'None'}</p>
                    </div>
                    ${explanationsHtml}
                    ${reasoningHtml}
                    ${fertilizerInfoHtml}
                    ${result.recommendations && result.recommendations.length > 1 ? 
                        `<div class="alternative-recommendations">
                            <h4>🔄 Alternative Options:</h4>
                            <p>${result.recommendations.slice(1).join(', ')}</p>
                        </div>` : ''
                    }
                </div>
            `;
        } else {
            resultBox.innerHTML = `<div class="result-error">Error: ${result.error}</div>`;
        }
    } catch (error) {
        resultBox.innerHTML = `<div class="result-error">Error: ${error.message}</div>`;
    }
});

// Crop Schedule Functions
async function getCropSchedule() {
    const crop = document.getElementById('schedule-crop').value.trim();
    if (!crop) {
        alert('Please enter a crop name');
        return;
    }
    
    const resultBox = document.getElementById('schedule-result');
    resultBox.innerHTML = '<p class="loading">Loading schedule...</p>';
    
    try {
        const response = await fetch(`/api/crop-schedule?crop=${encodeURIComponent(crop)}`);
        const data = await response.json();
        
        if (response.ok) {
            let html = `
                <div class="schedule-card">
                    <div class="schedule-season">Season: ${data.schedule.season}</div>
                    <ul class="task-list">
            `;
            
            data.schedule.tasks.forEach(task => {
                html += `
                    <li class="task-item">
                        <div class="task-period">📅 ${task.period}</div>
                        <div class="task-description">${task.task}</div>
                    </li>
                `;
            });
            
            html += `
                    </ul>
                </div>
            `;
            
            resultBox.innerHTML = html;
        } else {
            resultBox.innerHTML = `<div class="result-error">Error: ${data.error}</div>`;
        }
    } catch (error) {
        resultBox.innerHTML = `<div class="result-error">Error: ${error.message}</div>`;
    }
}

// Crop Rotation Functions
async function loadCropRotation() {
    try {
        const response = await fetch('/api/crop-rotation');
        const data = await response.json();
        
        if (response.ok) {
            const rotationContent = document.getElementById('rotation-content');
            let html = '';
            
            data.rotations.forEach(rotation => {
                html += `
                    <div class="rotation-card">
                        <div class="rotation-pattern">${rotation.pattern}</div>
                        <div class="rotation-season">🌾 ${rotation.season1}</div>
                        <div class="rotation-season">🌾 ${rotation.season2}</div>
                        ${rotation.season3 ? `<div class="rotation-season">🌾 ${rotation.season3}</div>` : ''}
                        <div class="rotation-benefits">
                            <strong>Benefits:</strong> ${rotation.benefits}
                        </div>
                        <div class="rotation-regions">
                            <strong>Common in:</strong> ${rotation.regions}
                        </div>
                    </div>
                `;
            });
            
            rotationContent.innerHTML = html;
        }
    } catch (error) {
        console.error('Error loading crop rotation:', error);
    }
}

// Profit/Loss Calculator
function calculateProfitLoss() {
    const yield_qty = parseFloat(document.getElementById('yield').value) || 0;
    const pricePerQuintal = parseFloat(document.getElementById('price-per-quintal').value) || 0;
    
    const costs = {
        landPrep: parseFloat(document.getElementById('land-prep').value) || 0,
        seeds: parseFloat(document.getElementById('seeds').value) || 0,
        fertilizers: parseFloat(document.getElementById('fertilizers-cost').value) || 0,
        pesticides: parseFloat(document.getElementById('pesticides').value) || 0,
        irrigation: parseFloat(document.getElementById('irrigation').value) || 0,
        labor: parseFloat(document.getElementById('labor').value) || 0,
        machinery: parseFloat(document.getElementById('machinery').value) || 0,
        other: parseFloat(document.getElementById('other-costs').value) || 0
    };
    
    const totalRevenue = yield_qty * pricePerQuintal;
    const totalCosts = Object.values(costs).reduce((sum, cost) => sum + cost, 0);
    const profit = totalRevenue - totalCosts;
    const profitMargin = totalRevenue > 0 ? (profit / totalRevenue * 100) : 0;
    
    const resultBox = document.getElementById('calculator-result');
    let html = `
        <div class="calc-summary">📊 Profit/Loss Analysis</div>
        <div class="calc-breakdown">
            <div class="breakdown-item">
                <span>Total Revenue:</span>
                <span>₹${totalRevenue.toLocaleString('en-IN', {minimumFractionDigits: 2})}</span>
            </div>
            <div class="breakdown-item">
                <span>Total Costs:</span>
                <span>₹${totalCosts.toLocaleString('en-IN', {minimumFractionDigits: 2})}</span>
            </div>
        </div>
        <div class="calc-total" style="color: ${profit >= 0 ? '#4ade80' : '#ef4444'}">
            ${profit >= 0 ? 'Profit' : 'Loss'}: ₹${Math.abs(profit).toLocaleString('en-IN', {minimumFractionDigits: 2})}
        </div>
        <div class="calc-summary">
            Profit Margin: ${profitMargin.toFixed(2)}%
        </div>
    `;
    
    resultBox.innerHTML = html;
}

// Paddy Prices Functions
async function loadPaddyPrices() {
    try {
        const response = await fetch('/api/paddy-prices');
        const data = await response.json();
        
        if (response.ok) {
            const pricesContent = document.getElementById('prices-content');
            let html = '';
            
            data.prices.forEach(price => {
                html += `
                    <div class="price-card">
                        <div class="price-state">${price.state}</div>
                        <div class="price-amount">₹${price.price_per_quintal}</div>
                        <div class="price-grade">Grade: ${price.grade}</div>
                        <div class="price-updated">Updated: ${price.last_updated}</div>
                    </div>
                `;
            });
            
            pricesContent.innerHTML = html;
        }
    } catch (error) {
        console.error('Error loading paddy prices:', error);
    }
}

