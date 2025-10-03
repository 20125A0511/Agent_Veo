// AI Video Generation Agent - Web Interface

$(document).ready(function() {
    // Load video history on page load
    loadVideoHistory();
    
    // Check configuration status
    checkConfig();
    
    // Form submission handler
    $('#videoForm').on('submit', async function(e) {
        e.preventDefault();
        
        // Get form data
        const prompt = $('#prompt').val().trim();
        const duration = parseInt($('#duration').val());
        const caption = $('#caption').val().trim() || prompt;
        const hashtagsInput = $('#hashtags').val().trim();
        const hashtags = hashtagsInput ? hashtagsInput.split(',').map(tag => tag.trim()) : [];
        
        // Get selected platforms
        const platforms = [];
        $('.platform-check:checked').each(function() {
            platforms.push($(this).val());
        });
        
        // Validate input
        if (!prompt) {
            showError('Please enter a video prompt');
            return;
        }
        
        // Prepare request data
        const requestData = {
            prompt: prompt,
            duration: duration,
            caption: caption,
            hashtags: hashtags,
            platforms: platforms
        };
        
        // Start generation process
        await runWorkflow(requestData);
    });
});

async function runWorkflow(data) {
    // Show progress section
    $('#progressSection').removeClass('d-none');
    $('#resultsSection').addClass('d-none');
    $('#generateBtn').prop('disabled', true);
    
    // Update progress
    updateProgress(20, 'Generating video with AI...');
    
    try {
        const response = await $.ajax({
            url: '/api/workflow',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify(data)
        });
        
        if (response.success) {
            updateProgress(100, 'Complete!');
            showResults(response);
            loadVideoHistory(); // Refresh video list
        } else {
            throw new Error(response.error || 'Workflow failed');
        }
    } catch (error) {
        showError(error.responseJSON?.error || error.message || 'An error occurred');
    } finally {
        $('#generateBtn').prop('disabled', false);
        setTimeout(() => {
            $('#progressSection').addClass('d-none');
        }, 2000);
    }
}

function updateProgress(percent, status) {
    $('#progressBar').css('width', percent + '%').attr('aria-valuenow', percent);
    $('#progressStatus').html(status + '<span class="loading-dots"></span>');
}

function showResults(response) {
    $('#resultsSection').removeClass('d-none');
    
    // Show video preview
    if (response.video && response.video.file_path) {
        const filename = response.video.file_path.split('/').pop();
        $('#videoPreview').html(`
            <video controls class="w-100">
                <source src="/api/video/${filename}" type="video/mp4">
                Your browser does not support the video tag.
            </video>
            <div class="mt-2">
                <small class="text-muted">
                    Video ID: ${response.video.video_id} | 
                    Duration: ${response.video.duration}s | 
                    Resolution: ${response.video.resolution}
                </small>
            </div>
        `);
    }
    
    // Show posting results
    if (response.posts && Object.keys(response.posts).length > 0) {
        let postsHtml = '<h6 class="mb-3">Social Media Posts:</h6>';
        
        for (const [platform, result] of Object.entries(response.posts)) {
            const platformName = platform.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
            
            if (result.success) {
                postsHtml += `
                    <div class="post-result success">
                        <i class="fas fa-check-circle text-success me-2"></i>
                        <strong>${platformName}:</strong> 
                        ${result.post_url ? `<a href="${result.post_url}" target="_blank">View Post</a>` : 'Posted successfully'}
                    </div>
                `;
            } else {
                postsHtml += `
                    <div class="post-result error">
                        <i class="fas fa-times-circle text-danger me-2"></i>
                        <strong>${platformName}:</strong> ${result.error || 'Failed to post'}
                    </div>
                `;
            }
        }
        
        $('#postResults').html(postsHtml);
    } else {
        $('#postResults').html('<p class="text-muted">No social media posts were made.</p>');
    }
}

async function loadVideoHistory() {
    try {
        const videos = await $.get('/api/videos');
        
        if (videos.length === 0) {
            $('#videoHistory').html('<p class="text-muted text-center">No videos generated yet.</p>');
            return;
        }
        
        let historyHtml = '';
        videos.slice(0, 6).forEach(video => {
            const date = new Date(video.created * 1000).toLocaleDateString();
            const sizeMB = (video.size / (1024 * 1024)).toFixed(2);
            
            historyHtml += `
                <div class="col-md-4 col-sm-6 mb-3">
                    <div class="video-thumbnail" onclick="playVideo('${video.filename}')">
                        <img src="https://via.placeholder.com/400x300/4a90e2/ffffff?text=Video" alt="${video.filename}">
                        <div class="video-overlay">
                            <i class="fas fa-play-circle play-icon"></i>
                        </div>
                    </div>
                    <div class="mt-2">
                        <small class="text-muted d-block">${video.filename}</small>
                        <small class="text-muted">${date} • ${sizeMB} MB</small>
                    </div>
                </div>
            `;
        });
        
        $('#videoHistory').html(historyHtml);
    } catch (error) {
        console.error('Failed to load video history:', error);
    }
}

function playVideo(filename) {
    // Create modal to play video
    const modalHtml = `
        <div class="modal fade" id="videoModal" tabindex="-1">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">${filename}</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <video controls class="w-100">
                            <source src="/api/video/${filename}" type="video/mp4">
                            Your browser does not support the video tag.
                        </video>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove any existing modal
    $('#videoModal').remove();
    
    // Add and show new modal
    $('body').append(modalHtml);
    const modal = new bootstrap.Modal(document.getElementById('videoModal'));
    modal.show();
    
    // Clean up when modal is hidden
    $('#videoModal').on('hidden.bs.modal', function() {
        $(this).remove();
    });
}

async function checkConfig() {
    try {
        const status = await $.get('/api/config/status');
        
        let statusHtml = '';
        const services = {
            gemini: 'Gemini AI',
            twitter: 'Twitter/X',
            instagram: 'Instagram',
            facebook: 'Facebook'
        };
        
        for (const [key, name] of Object.entries(services)) {
            const isConfigured = status[key];
            statusHtml += `
                <span class="config-status-item ${isConfigured ? 'configured' : 'not-configured'}">
                    <i class="fas fa-${isConfigured ? 'check' : 'times'} me-1"></i>
                    ${name}
                </span>
            `;
            
            // Enable/disable platform checkboxes based on configuration
            if (key !== 'gemini') {
                $(`#${key}`).prop('disabled', !isConfigured);
                if (!isConfigured) {
                    $(`#${key}`).prop('checked', false);
                }
            }
        }
        
        $('#configStatus').html(statusHtml);
        
        // Show alert if Gemini is not configured
        if (!status.gemini) {
            $('#configAlert').removeClass('d-none alert-info').addClass('alert-warning');
            $('#configStatus').prepend('<p class="mb-2"><strong>Warning:</strong> Gemini AI is not configured. Video generation will use placeholder mode.</p>');
        }
        
    } catch (error) {
        console.error('Failed to check configuration:', error);
    }
}

function showError(message) {
    $('#errorMessage').text(message);
    const modal = new bootstrap.Modal(document.getElementById('errorModal'));
    modal.show();
}
