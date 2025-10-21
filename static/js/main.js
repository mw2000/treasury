// Main JavaScript for Alcohol Label Verifier

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // File upload handling
    const fileInput = document.getElementById('fileInput');
    if (fileInput) {
        fileInput.addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                // Validate file size
                const maxSize = 10 * 1024 * 1024; // 10MB
                if (file.size > maxSize) {
                    alert('File size too large. Maximum size is 10MB.');
                    e.target.value = '';
                    return;
                }

                // Validate file type
                const allowedTypes = ['image/png', 'image/jpeg', 'image/jpg', 'image/gif', 'image/bmp', 'image/tiff'];
                if (!allowedTypes.includes(file.type)) {
                    alert('Invalid file type. Please upload PNG, JPG, JPEG, GIF, BMP, or TIFF.');
                    e.target.value = '';
                    return;
                }

                // Show file preview
                showFilePreview(file);
            }
        });
    }

    // Confidence threshold slider
    const thresholdSlider = document.getElementById('confidenceThreshold');
    const thresholdValue = document.getElementById('thresholdValue');
    
    if (thresholdSlider && thresholdValue) {
        thresholdSlider.addEventListener('input', function() {
            thresholdValue.textContent = this.value;
        });
    }

    // Form submission handling
    const uploadForm = document.getElementById('uploadForm');
    if (uploadForm) {
        uploadForm.addEventListener('submit', handleFormSubmission);
    }

    // Auto-dismiss alerts
    setTimeout(function() {
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert) {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);
});

function showFilePreview(file) {
    const reader = new FileReader();
    reader.onload = function(e) {
        // Create preview element if it doesn't exist
        let preview = document.getElementById('filePreview');
        if (!preview) {
            preview = document.createElement('div');
            preview.id = 'filePreview';
            preview.className = 'mt-3';
            document.getElementById('fileInput').parentNode.appendChild(preview);
        }

        preview.innerHTML = `
            <div class="card">
                <div class="card-body">
                    <h6><i class="fas fa-image"></i> File Preview</h6>
                    <img src="${e.target.result}" class="img-fluid rounded" style="max-height: 200px;" alt="Preview">
                    <p class="mt-2 mb-0 text-muted">
                        <small>File: ${file.name} (${formatFileSize(file.size)})</small>
                    </p>
                </div>
            </div>
        `;
    };
    reader.readAsDataURL(file);
}

function handleFormSubmission(e) {
    e.preventDefault();
    
    const fileInput = document.getElementById('fileInput');
    const uploadBtn = document.getElementById('uploadBtn');
    const loadingModal = new bootstrap.Modal(document.getElementById('loadingModal'));
    
    if (!fileInput.files[0]) {
        showAlert('Please select a file to upload', 'warning');
        return;
    }
    
    // Show loading modal
    loadingModal.show();
    
    // Disable upload button
    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
    
    // Create FormData
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    
    const thresholdSlider = document.getElementById('confidenceThreshold');
    if (thresholdSlider) {
        formData.append('confidence_threshold', thresholdSlider.value);
    }
    
    // Send request
    fetch('/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        loadingModal.hide();
        
        if (data.success) {
            displayResults(data);
            const resultsModal = new bootstrap.Modal(document.getElementById('resultsModal'));
            resultsModal.show();
        } else {
            showAlert('Error: ' + data.error, 'danger');
        }
    })
    .catch(error => {
        loadingModal.hide();
        console.error('Error:', error);
        showAlert('An error occurred while processing the image', 'danger');
    })
    .finally(() => {
        // Re-enable upload button
        uploadBtn.disabled = false;
        uploadBtn.innerHTML = '<i class="fas fa-search"></i> Verify Label';
    });
}

function displayResults(data) {
    const resultsContent = document.getElementById('resultsContent');
    
    // Determine status color and icon
    let statusClass, statusIcon;
    switch(data.verification.status) {
        case 'Compliant':
            statusClass = 'success';
            statusIcon = 'check-circle';
            break;
        case 'Non-Compliant':
            statusClass = 'danger';
            statusIcon = 'times-circle';
            break;
        case 'Warning':
            statusClass = 'warning';
            statusIcon = 'exclamation-triangle';
            break;
        default:
            statusClass = 'secondary';
            statusIcon = 'question-circle';
    }
    
    // Create issues and warnings HTML
    let issuesHtml = '';
    if (data.verification.issues.length > 0) {
        issuesHtml = `
            <div class="alert alert-danger">
                <h6><i class="fas fa-exclamation-circle"></i> Issues Found</h6>
                <ul class="mb-0">
                    ${data.verification.issues.map(issue => `<li>${escapeHtml(issue)}</li>`).join('')}
                </ul>
            </div>
        `;
    }
    
    let warningsHtml = '';
    if (data.verification.warnings.length > 0) {
        warningsHtml = `
            <div class="alert alert-warning">
                <h6><i class="fas fa-exclamation-triangle"></i> Warnings</h6>
                <ul class="mb-0">
                    ${data.verification.warnings.map(warning => `<li>${escapeHtml(warning)}</li>`).join('')}
                </ul>
            </div>
        `;
    }
    
    if (data.verification.issues.length === 0 && data.verification.warnings.length === 0) {
        issuesHtml = '<div class="alert alert-success"><i class="fas fa-check-circle"></i> No issues found!</div>';
    }
    
    // Create extracted info HTML
    let extractedInfoHtml = '';
    if (data.verification.extracted_info && Object.keys(data.verification.extracted_info).length > 0) {
        extractedInfoHtml = `
            <div class="row mt-3">
                <div class="col-12">
                    <h6><i class="fas fa-info-circle"></i> Extracted Information</h6>
                    <div class="row">
                        ${Object.entries(data.verification.extracted_info).map(([key, value]) => `
                            <div class="col-md-6 mb-2">
                                <div class="metric-card">
                                    <strong>${formatKey(key)}:</strong><br>
                                    <span class="text-muted">${escapeHtml(value)}</span>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>
            </div>
        `;
    }
    
    resultsContent.innerHTML = `
        <div class="fade-in">
            <!-- Images -->
            <div class="row">
                <div class="col-md-6">
                    <h6><i class="fas fa-image"></i> Original Image</h6>
                    <img src="${data.original_image}" class="img-fluid rounded shadow" alt="Original Image">
                </div>
                <div class="col-md-6">
                    <h6><i class="fas fa-eye"></i> Text Detection</h6>
                    <img src="${data.visualization_image || data.original_image}" class="img-fluid rounded shadow" alt="Text Detection">
                </div>
            </div>
            
            <!-- Status -->
            <div class="row mt-4">
                <div class="col-12">
                    <div class="alert alert-${statusClass}">
                        <h5><i class="fas fa-${statusIcon}"></i> Status: ${data.verification.status}</h5>
                        <p class="mb-0">
                            <i class="fas fa-chart-line"></i> 
                            Confidence Score: <strong>${(data.verification.confidence_score * 100).toFixed(1)}%</strong>
                        </p>
                    </div>
                </div>
            </div>
            
            <!-- Text and Issues -->
            <div class="row">
                <div class="col-md-6">
                    <h6><i class="fas fa-file-text"></i> Extracted Text</h6>
                    <div class="bg-light p-3 rounded" style="max-height: 200px; overflow-y: auto;">
                        <pre class="mb-0" style="white-space: pre-wrap; font-family: inherit;">${escapeHtml(data.full_text || 'No text extracted')}</pre>
                    </div>
                </div>
                <div class="col-md-6">
                    <h6><i class="fas fa-clipboard-check"></i> Issues & Warnings</h6>
                    <div style="max-height: 200px; overflow-y: auto;">
                        ${issuesHtml}
                        ${warningsHtml}
                    </div>
                </div>
            </div>
            
            ${extractedInfoHtml}
        </div>
    `;
}

function showAlert(message, type = 'info') {
    const alertContainer = document.getElementById('alertContainer') || createAlertContainer();
    
    const alertId = 'alert-' + Date.now();
    const alertHtml = `
        <div id="${alertId}" class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    alertContainer.insertAdjacentHTML('beforeend', alertHtml);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        const alert = document.getElementById(alertId);
        if (alert) {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }
    }, 5000);
}

function createAlertContainer() {
    const container = document.createElement('div');
    container.id = 'alertContainer';
    container.className = 'position-fixed top-0 end-0 p-3';
    container.style.zIndex = '9999';
    document.body.appendChild(container);
    return container;
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatKey(key) {
    return key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Utility functions
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        showAlert('Copied to clipboard!', 'success');
    }, function(err) {
        console.error('Could not copy text: ', err);
        showAlert('Failed to copy to clipboard', 'danger');
    });
}

function downloadResults(data) {
    const resultsText = `
Alcohol Label Verification Results
================================

Status: ${data.verification.status}
Confidence Score: ${(data.verification.confidence_score * 100).toFixed(1)}%

Extracted Text:
${data.full_text || 'No text extracted'}

Issues:
${data.verification.issues.length > 0 ? data.verification.issues.map(issue => `- ${issue}`).join('\n') : 'None'}

Warnings:
${data.verification.warnings.length > 0 ? data.verification.warnings.map(warning => `- ${warning}`).join('\n') : 'None'}

Extracted Information:
${Object.entries(data.verification.extracted_info || {}).map(([key, value]) => `${formatKey(key)}: ${value}`).join('\n')}
    `;
    
    const blob = new Blob([resultsText], { type: 'text/plain' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'alcohol-label-verification-results.txt';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
}
