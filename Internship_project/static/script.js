document.addEventListener('DOMContentLoaded', () => {
    const audioInput = document.getElementById('audioInput');
    const startBtn = document.getElementById('startBtn');
    const recordBtn = document.getElementById('recordBtn');
    const statusDiv = document.getElementById('status');
    const originalPlayer = document.getElementById('originalPlayer');
    const subtitleBox = document.getElementById('subtitleBox');
    const audioStatus = document.getElementById('audioStatus');
    const loadingSpinner = document.getElementById('loadingSpinner');

    let audioContext;
    let isProcessing = false;
    let mediaRecorder;
    let audioChunks = [];
    let currentEvtSource = null;
    let onPlaybackComplete = null;

    function toggleUI(disable) {
        startBtn.disabled = disable;
        recordBtn.disabled = disable;
        audioInput.disabled = disable;
        if (disable) {
            loadingSpinner.classList.remove('hidden');
        } else {
            loadingSpinner.classList.add('hidden');
        }
    }

    // --- File Upload Logic ---
    audioInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            const file = e.target.files[0];
            const url = URL.createObjectURL(file);
            originalPlayer.src = url;
            startBtn.disabled = false;
            statusDiv.textContent = "Audio loaded. Click Start.";
        }
    });

    startBtn.addEventListener('click', async () => {
        if (isProcessing) return;
        isProcessing = true;
        toggleUI(true);
        statusDiv.textContent = "Processing File...";
        
        initAudioContext();
        
        // Close previous SSE connection if exists
        if (currentEvtSource) {
            currentEvtSource.close();
        }
        setupSubtitleStream();
        
        const file = audioInput.files[0];
        await processAudioFile(file);
        
        // Reset state for next file
        isProcessing = false;
        toggleUI(false);
        statusDiv.textContent = "Upload complete. Ready for next file.";
    });

    // --- Voice Recording Logic ---
    recordBtn.addEventListener('mousedown', startRecording);
    recordBtn.addEventListener('mouseup', stopRecording);
    recordBtn.addEventListener('mouseleave', stopRecording); // Stop if mouse leaves button

    // Touch support for mobile
    recordBtn.addEventListener('touchstart', (e) => { e.preventDefault(); startRecording(); });
    recordBtn.addEventListener('touchend', (e) => { e.preventDefault(); stopRecording(); });

    async function startRecording() {
        if (isProcessing) return;
        
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            audioChunks = [];

            mediaRecorder.addEventListener("dataavailable", event => {
                audioChunks.push(event.data);
            });

            mediaRecorder.addEventListener("stop", async () => {
                const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
                await sendVoiceAudio(audioBlob);
                
                // Stop all tracks to release microphone
                stream.getTracks().forEach(track => track.stop());
            });

            mediaRecorder.start();
            recordBtn.classList.add('recording');
            recordBtn.textContent = "Recording...";
            statusDiv.textContent = "Recording...";
            
        } catch (err) {
            console.error("Error accessing microphone:", err);
            statusDiv.textContent = "Error: Could not access microphone.";
        }
    }

    function stopRecording() {
        if (mediaRecorder && mediaRecorder.state !== 'inactive') {
            mediaRecorder.stop();
            recordBtn.classList.remove('recording');
            recordBtn.textContent = "🎤 Hold to Speak";
            statusDiv.textContent = "Processing Voice...";
        }
    }

    async function sendVoiceAudio(blob) {
        isProcessing = true;
        toggleUI(true);
        initAudioContext();

        const formData = new FormData();
        formData.append("audio", blob, "recording.webm");

        try {
            const response = await fetch('/translate_voice', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error("Server error");

            const data = await response.json();
            
            // Render Subtitles
            renderSubtitle(data);
            
            // Play Audio
            if (data.audio) {
                // Wait for audio to finish playing before enabling UI
                onPlaybackComplete = () => {
                    toggleUI(false);
                    statusDiv.textContent = "Ready";
                };
                playAudioChunk(data.audio);
            } else {
                toggleUI(false);
            }
            
            statusDiv.textContent = "Voice Translation Complete.";

        } catch (error) {
            console.error("Voice translation failed:", error);
            statusDiv.textContent = "Error during translation.";
            toggleUI(false);
        } finally {
            isProcessing = false;
        }
    }

    function initAudioContext() {
        if (!audioContext) {
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
        }
    }

    function setupSubtitleStream() {
        currentEvtSource = new EventSource("/stream_subtitles");
        
        currentEvtSource.addEventListener("subtitle", (event) => {
            const data = JSON.parse(event.data);
            renderSubtitle(data);
            if (data.audio) {
                playAudioChunk(data.audio);
            }
        });

        currentEvtSource.onerror = (err) => {
            console.error("EventSource failed:", err);
        };
    }

    // Simple audio queue to play chunks sequentially
    let audioQueue = [];
    let isPlaying = false;
    async function playAudioChunk(base64Audio) {
        try {
            // Update status when audio starts arriving
            if (audioStatus.textContent === "Waiting for translation...") {
                audioStatus.textContent = "Playing translated audio...";
                audioStatus.style.color = "#27ae60"; // Green
                audioStatus.style.fontWeight = "bold";
            }

            // Convert base64 to ArrayBuffer
            // Convert base64 to ArrayBuffer
            const binaryString = window.atob(base64Audio);
            const len = binaryString.length;
            const bytes = new Uint8Array(len);
            for (let i = 0; i < len; i++) {
                bytes[i] = binaryString.charCodeAt(i);
            }
            
            // Decode audio data
            const audioBuffer = await audioContext.decodeAudioData(bytes.buffer);
            
            // Add to queue
            audioQueue.push(audioBuffer);
            processQueue();
            
        } catch (e) {
            console.error("Error decoding audio:", e);
        }
    }

    function processQueue() {
        if (isPlaying) return;
        
        if (audioQueue.length === 0) {
            if (onPlaybackComplete) {
                onPlaybackComplete();
                onPlaybackComplete = null;
            }
            return;
        }
        
        isPlaying = true;
        const buffer = audioQueue.shift();
        
        const source = audioContext.createBufferSource();
        source.buffer = buffer;
        source.connect(audioContext.destination);
        
        source.onended = () => {
            isPlaying = false;
            processQueue();
        };
        
        source.start(0);
    }

    function renderSubtitle(data) {
        // Clear placeholder
        if (subtitleBox.querySelector('.placeholder')) {
            subtitleBox.innerHTML = '';
        }

        const p = document.createElement('div');
        p.className = 'subtitle-line';
        
        const originalSpan = document.createElement('span');
        originalSpan.className = 'sub-original';
        originalSpan.textContent = data.original;

        const translatedSpan = document.createElement('span');
        translatedSpan.className = 'sub-translated';
        translatedSpan.textContent = data.translated;

        p.appendChild(originalSpan);
        p.appendChild(document.createElement('br'));
        p.appendChild(translatedSpan);

        subtitleBox.appendChild(p);
        subtitleBox.scrollTop = subtitleBox.scrollHeight;
    }

    async function processAudioFile(file) {
        // We slice the file into chunks and upload them
        const CHUNK_SIZE = 1024 * 1024; // 1MB chunks (approx 10-30 seconds of audio depending on format)
        // Smaller chunks = lower latency but more requests
        // For "Real-time" feel with a file, we want to send data fast enough.
        // Actually, for ASR, we need valid audio frames. 
        // Sending arbitrary byte chunks of a compressed file (MP3) might break the header.
        // Ideally, we decode and send PCM, or send the whole file.
        // BUT, the requirement is "Browser sends audio chunks".
        // If we send raw file bytes of an MP3, the backend ASR (ffmpeg) needs to handle partial streams.
        // faster-whisper/ffmpeg can handle streams usually.
        
        // Let's try sending 256KB chunks to simulate streaming
        const STREAM_CHUNK_SIZE = 256 * 1024; 
        let offset = 0;

        while (offset < file.size) {
            const chunk = file.slice(offset, offset + STREAM_CHUNK_SIZE);
            await uploadChunk(chunk);
            offset += STREAM_CHUNK_SIZE;
            
            // Small delay to simulate real-time upload if needed, 
            // but for a file we can just push as fast as possible 
            // and let the server queue handle it.
            // await new Promise(r => setTimeout(r, 100)); 
        }
        
        statusDiv.textContent = "Upload complete. Processing continues...";
    }

    async function uploadChunk(blob) {
        try {
            await fetch('/upload_chunk', {
                method: 'POST',
                body: blob
            });
        } catch (e) {
            console.error("Upload failed", e);
        }
    }
});
