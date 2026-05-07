document.addEventListener('DOMContentLoaded', () => {
    const runBtn = document.getElementById('run-analysis-btn');
    const btnText = runBtn.querySelector('.btn-text');
    const spinner = document.getElementById('btn-spinner');
    
    // Store uploaded files
    const uploadedFiles = {};
    const validUploads = {};
    const validationMessage = document.getElementById('validation-message');

    const setValidationMessage = (message, type = 'loading') => {
        if (!validationMessage) return;
        
        validationMessage.textContent = message;
        validationMessage.style.padding = '10px';
        validationMessage.style.borderRadius = '6px';
        validationMessage.style.marginTop = '12px';
        validationMessage.style.display = 'block';

        if (type === 'loading') {
            validationMessage.style.backgroundColor = 'rgba(59, 130, 246, 0.1)';
            validationMessage.style.color = '#3b82f6';
            validationMessage.style.border = '1px solid rgba(59, 130, 246, 0.2)';
        } else if (type === 'success') {
            validationMessage.style.backgroundColor = 'rgba(16, 185, 129, 0.1)';
            validationMessage.style.color = '#10b981';
            validationMessage.style.border = '1px solid rgba(16, 185, 129, 0.2)';
        } else if (type === 'error') {
            validationMessage.style.backgroundColor = 'rgba(239, 68, 68, 0.1)';
            validationMessage.style.color = '#ef4444';
            validationMessage.style.border = '1px solid rgba(239, 68, 68, 0.2)';
        } else {
            validationMessage.style.display = 'none';
        }
    };

    const updateAnalyzeButton = () => {
        const validCount = Object.values(validUploads).filter(Boolean).length;
        runBtn.disabled = validCount < 2;
    };

    // UI elements for results
    const aiResultCard = document.getElementById('ai-vision-result');
    const visionReasoning = document.getElementById('vision-reasoning');
    const visionRules = document.getElementById('vision-rules-container');
    const visionConf = document.getElementById('vision-conf');
    const visionRR = document.getElementById('vision-rr');
    const visionBadge = document.getElementById('vision-decision-badge');

    // Navigation Logic
    const navLinks = document.querySelectorAll('.nav-link');
    const pages = document.querySelectorAll('.page-content');

    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const targetPage = link.dataset.page;

            // Update Active Link
            navLinks.forEach(l => l.classList.remove('active'));
            link.classList.add('active');

            // Switch Page
            pages.forEach(page => {
                if (page.id === `page-${targetPage}`) {
                    page.classList.add('active');
                } else {
                    page.classList.remove('active');
                }
            });
        });
    });

    // Handle Timeframe Uploads
    document.querySelectorAll('.tf-input').forEach(input => {
        input.addEventListener('change', async (e) => {
            const file = e.target.files[0];
            const tf = input.dataset.tf;
            if (!file) return;

            uploadedFiles[tf] = null;
            validUploads[tf] = false;
            updateAnalyzeButton();
            setValidationMessage(`Validating image...`, 'loading');

            try {
                const formData = new FormData();
                formData.append('image', file);
                const response = await fetch('/api/validate-chart', {
                    method: 'POST',
                    body: formData
                });
                const result = await response.json();

                const dz = document.getElementById(`dz-${tf}`);
                if (result.valid) {
                    uploadedFiles[tf] = file;
                    validUploads[tf] = true;
                    setValidationMessage(`Valid chart uploaded for ${tf}. Confidence: ${result.confidence ?? '100'}%`, 'success');

                    if (dz) {
                        dz.classList.add('has-image');
                        dz.querySelector('.text').textContent = "Uploaded: " + file.name.substring(0, 10) + "...";
                        dz.querySelector('.icon').textContent = "✓";
                        dz.querySelector('.icon').style.opacity = "1";
                    }
                } else {
                    validUploads[tf] = false;
                    delete uploadedFiles[tf]; // remove invalid file
                    setValidationMessage('❌ This is not a trading chart. Please upload a valid chart image.', 'error');

                    if (dz) {
                        dz.classList.remove('has-image');
                        dz.querySelector('.text').textContent = "Invalid chart image";
                        dz.querySelector('.icon').textContent = "✕";
                        dz.querySelector('.icon').style.opacity = "1";
                    }
                    e.target.value = ''; // Reset input
                }
            } catch (error) {
                console.error('Validation failed:', error);
                setValidationMessage('Image validation failed. Please try again.', 'error');
                validUploads[tf] = false;
                delete uploadedFiles[tf];
            } finally {
                updateAnalyzeButton();
            }
        });
    });

    runBtn.addEventListener('click', async () => {
        const uploadedCount = Object.keys(uploadedFiles).length;
        if (uploadedCount < 2) {
            alert('Please upload at least 2 different timeframe charts (e.g. 4H and 15M).');
            return;
        }

        // UI Loading State
        runBtn.disabled = true;
        btnText.style.display = 'none';
        spinner.style.display = 'block';

        // Prepare Multi-Timeframe Data
        const formData = new FormData();
        Object.entries(uploadedFiles).forEach(([tf, file]) => {
            if (file) {
                formData.append(tf, file);
            }
        });

        try {
            // Show result card and set analyzing state
            aiResultCard.style.display = 'block';
            // Slight delay to allow display:block to render before adding .show for animation
            setTimeout(() => aiResultCard.classList.add('show'), 10);
            
            visionReasoning.textContent = "Synthesizing multi-timeframe market structure...";
            visionBadge.textContent = 'RUNNING...';

            const response = await fetch('/api/analyze-image', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();
            
            if(data.status === 'success') {
                // Update Dashboard Stats
                updateDashboard(data);
                
                // Update AI Result Panel
                visionReasoning.textContent = data.narrative;
                animateValue(visionConf, 0, Math.round(data.confidence.ltf), 1000, '%');
                visionRR.textContent = data.entry.valid ? '3.0R' : '--'; // Simplified for mock
                
                visionBadge.textContent = data.entry.valid ? 'BUY' : 'WAIT';
                visionBadge.className = 'decision-badge ' + (data.entry.valid ? 'decision-buy' : 'decision-wait');

                // Render Rules/Reasons
                visionRules.innerHTML = '';
                const allReasons = [...data.htf.reasons, ...data.ltf.reasons, ...data.entry.reasons];
                allReasons.slice(0, 4).forEach(reason => {
                    visionRules.innerHTML += `
                        <div style="background: rgba(124,58,237,0.03); padding: 16px; border-radius: 12px; border: 1px solid var(--border); transition: transform 0.2s ease;">
                            <div style="font-size: 0.75rem; color: var(--primary); font-weight: 700; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;">Observation</div>
                            <div style="font-size: 0.9rem; font-weight: 600; color: var(--text-main);">${reason}</div>
                        </div>
                    `;
                });

            } else {
                alert('Analysis failed: ' + data.message);
                visionBadge.textContent = 'ERROR';
            }
        } catch (error) {
            alert('Failed to connect to backend.');
            console.error(error);
        } finally {
            runBtn.disabled = false;
            btnText.style.display = 'block';
            spinner.style.display = 'none';
        }
    });

    // Count-up animation helper
    function animateValue(obj, start, end, duration, suffix = '') {
        let startTimestamp = null;
        const step = (timestamp) => {
            if (!startTimestamp) startTimestamp = timestamp;
            const progress = Math.min((timestamp - startTimestamp) / duration, 1);
            // easeOutQuart
            const easeProgress = 1 - Math.pow(1 - progress, 4);
            obj.innerHTML = (progress === 1 ? end : (start + (end - start) * easeProgress).toFixed(1)) + suffix;
            if (progress < 1) {
                window.requestAnimationFrame(step);
            } else {
                obj.innerHTML = end + suffix; // Ensure final integer if needed, or exact float
            }
        };
        window.requestAnimationFrame(step);
    }

    function updateDashboard(data) {
        // Context Stats (from image analysis)
        document.getElementById('val-htf').textContent = (data.htf?.bias || 'neutral').toUpperCase();
        document.getElementById('val-ctx').textContent = (data.ltf?.bias || 'neutral').toUpperCase();
        
        const pathConf = data.confidence?.ltf ? Math.round(data.confidence.ltf) : 0;
        animateValue(document.getElementById('val-path'), 0, pathConf, 1000, '%');
        
        document.getElementById('val-candles').textContent = data.visuals?.ltf_candles?.length || '--';
        document.getElementById('val-fvgs').textContent = data.fvgs?.length || '0';
        document.getElementById('val-swings').textContent = '--'; // Not extracted in vision mock

        // Backtest Report (Mocked for vision pipeline)
        const winRateTarget = data.entry?.valid ? 68 : 42;
        animateValue(document.getElementById('val-winrate'), 0, winRateTarget, 1200, '%');
        
        const pnlEl = document.getElementById('val-pnl');
        const pnlTarget = data.entry?.valid ? 4.2 : -1.0;
        animateValue(pnlEl, 0, pnlTarget, 1200, 'R');
        pnlEl.className = 'metric-value ' + (data.entry?.valid ? 'positive' : 'negative');
        
        document.getElementById('val-trades').textContent = '1 (Current)';
        document.getElementById('val-wins').textContent = data.entry?.valid ? '1' : '0';
        document.getElementById('val-losses').textContent = data.entry?.valid ? '0' : '1';

        // Progress Bar
        const winPct = data.entry?.valid ? 100 : 0;
        const lossPct = data.entry?.valid ? 0 : 100;
        
        document.getElementById('win-bar').style.width = `${winPct}%`;
        document.getElementById('loss-bar').style.width = `${lossPct}%`;

        // Signals Table
        const tbody = document.getElementById('signals-body');
        tbody.innerHTML = ''; // Clear existing

        if(!data.entry?.valid) {
            tbody.innerHTML = `<tr><td colspan="5" class="empty-state">No valid signals found in current context.</td></tr>`;
            return;
        }

        // Add the current detected signal
        const tr = document.createElement('tr');
        const direction = data.htf?.bias === 'bullish' ? 'bullish' : 'bearish';
        const badgeClass = direction === 'bullish' ? 'badge-bullish' : 'badge-bearish';
        const conf = Math.round(data.confidence?.entry || 85);
        
        tr.innerHTML = `
            <td><span class="badge ${badgeClass}">${direction}</span></td>
            <td style="text-transform: capitalize;">Vision Detected Entry</td>
            <td>Current</td>
            <td>3.0R</td>
            <td>
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span style="min-width: 40px">${conf}%</span>
                    <div style="flex:1; background: rgba(255,255,255,0.1); height: 6px; border-radius: 3px;">
                        <div class="conf-bar" style="width: ${conf}%"></div>
                    </div>
                </div>
            </td>
        `;
        tbody.appendChild(tr);
    }

    async function fetchNews() {
        const container = document.getElementById('news-container');
        try {
            const response = await fetch('/api/news');
            const data = await response.json();
            
            if (data.status === 'success' && data.events.length > 0) {
                container.innerHTML = '';
                data.events.forEach(event => {
                    const eventDiv = document.createElement('div');
                    eventDiv.className = 'news-item';
                    eventDiv.innerHTML = `
                        <div class="news-header">
                            <span class="news-country">${event.country}</span>
                            <span class="news-impact-high">HIGH IMPACT</span>
                        </div>
                        <div class="news-title">${event.title}</div>
                        <div class="news-time">${event.date}</div>
                    `;
                    container.appendChild(eventDiv);
                });
            } else {
                container.innerHTML = '<div class="empty-state">No high-impact news for today.</div>';
            }
        } catch (error) {
            console.error('Error fetching news:', error);
            container.innerHTML = '<div class="empty-state">Failed to load news feed.</div>';
        }
    }


    // ─────────────────────────────────────────────────────────────────────────
    // TRADE HISTORY MODULE
    // ─────────────────────────────────────────────────────────────────────────
    const TH_KEY = 'mmc_trade_history';

    function thLoad() {
        try { return JSON.parse(localStorage.getItem(TH_KEY)) || []; }
        catch { return []; }
    }

    function thSave(trades) {
        localStorage.setItem(TH_KEY, JSON.stringify(trades));
    }

    function thFilter(trades) {
        const filterEl = document.getElementById('th-filter');
        if (!filterEl) return trades;
        const val = filterEl.value;
        if (val === 'all') return trades;
        const cutoff = Date.now() - parseInt(val) * 86400000;
        return trades.filter(t => t.ts >= cutoff);
    }

    function thStats(trades) {
        const wins   = trades.filter(t => t.result === 'Win').length;
        const losses = trades.filter(t => t.result === 'Loss').length;
        const total  = trades.length;
        const wr     = total ? ((wins / total) * 100).toFixed(1) : 0;
        const pnl    = trades.reduce((s, t) => s + (parseFloat(t.pnl) || 0), 0);
        return { wins, losses, total, wr, pnl };
    }

    function thDrawEquity(trades) {
        const canvas = document.getElementById('th-equity-chart');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        canvas.width  = canvas.offsetWidth || 600;
        canvas.height = 120;
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        if (!trades.length) {
            ctx.fillStyle = '#94a3b8';
            ctx.font = '13px Inter, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('No trades yet – add your first trade above.', canvas.width / 2, 64);
            return;
        }

        // Build cumulative PnL series
        let running = 0;
        const pts = [0, ...trades.map(t => { running += parseFloat(t.pnl) || 0; return running; })];
        const min = Math.min(...pts);
        const max = Math.max(...pts);
        const range = max - min || 1;
        const w = canvas.width;
        const h = canvas.height;
        const pad = 20;

        const xStep = (w - pad * 2) / (pts.length - 1 || 1);
        const toY   = v => h - pad - ((v - min) / range) * (h - pad * 2);

        // Gradient fill
        const grad = ctx.createLinearGradient(0, 0, 0, h);
        grad.addColorStop(0, 'rgba(124,58,237,0.25)');
        grad.addColorStop(1, 'rgba(124,58,237,0.02)');

        ctx.beginPath();
        pts.forEach((v, i) => {
            const x = pad + i * xStep;
            const y = toY(v);
            i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        });
        ctx.lineTo(pad + (pts.length - 1) * xStep, h - pad);
        ctx.lineTo(pad, h - pad);
        ctx.closePath();
        ctx.fillStyle = grad;
        ctx.fill();

        // Line
        ctx.beginPath();
        pts.forEach((v, i) => {
            const x = pad + i * xStep;
            const y = toY(v);
            i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        });
        ctx.strokeStyle = '#7c3aed';
        ctx.lineWidth = 2.5;
        ctx.lineJoin = 'round';
        ctx.stroke();
    }

    function thRender() {
        const all      = thLoad();
        const filtered = thFilter(all);
        const s        = thStats(filtered);

        // Summary
        const totalEl   = document.getElementById('th-total');
        const wrEl      = document.getElementById('th-winrate');
        const pnlEl     = document.getElementById('th-pnl');
        const wlEl      = document.getElementById('th-wl');
        if (!totalEl) return;

        totalEl.textContent = s.total;
        wrEl.textContent    = s.wr + '%';
        pnlEl.textContent   = (s.pnl >= 0 ? '+' : '') + s.pnl.toFixed(2) + 'R';
        pnlEl.className     = s.pnl >= 0 ? 'th-win' : 'th-loss';
        wlEl.textContent    = s.wins + ' / ' + s.losses;

        // Table
        const tbody = document.getElementById('th-tbody');
        if (!filtered.length) {
            tbody.innerHTML = '<tr><td colspan="8" class="empty-state">No trades in this period.</td></tr>';
        } else {
            tbody.innerHTML = filtered.slice().reverse().map(t => {
                const isWin  = t.result === 'Win';
                const isBuy  = t.direction === 'Buy';
                const pnlNum = parseFloat(t.pnl) || 0;
                const date   = new Date(t.ts).toLocaleDateString('en-GB', { day:'2-digit', month:'short' });
                const chartCell = t.screenshot
                    ? `<img src="${t.screenshot}" class="th-thumb" data-img="${t.id}" title="Click to view chart" alt="chart">`
                    : `<span style="color:var(--border);font-size:1.1rem;">—</span>`;
                return `<tr>
                    <td>${date}</td>
                    <td><span class="th-badge ${isBuy ? 'th-badge-buy' : 'th-badge-sell'}">${t.direction}</span></td>
                    <td>${parseFloat(t.entry).toFixed(5)}</td>
                    <td>${parseFloat(t.exit).toFixed(5)}</td>
                    <td><span class="th-badge ${isWin ? 'th-badge-win' : 'th-badge-loss'}">${t.result}</span></td>
                    <td class="${pnlNum >= 0 ? 'th-win' : 'th-loss'}">${(pnlNum >= 0 ? '+' : '') + pnlNum.toFixed(2)}R</td>
                    <td>${chartCell}</td>
                    <td><span style="cursor:pointer;color:var(--accent-red);font-size:1.1rem;" data-del="${t.id}" title="Delete">✕</span></td>
                </tr>`;
            }).join('');

            // Thumbnail → lightbox
            tbody.querySelectorAll('[data-img]').forEach(thumb => {
                thumb.addEventListener('click', () => {
                    const trade = thLoad().find(t => t.id === thumb.dataset.img);
                    if (!trade || !trade.screenshot) return;
                    const lb    = document.getElementById('th-lightbox');
                    const lbImg = document.getElementById('th-lightbox-img');
                    lbImg.src   = trade.screenshot;
                    lb.classList.add('open');
                });
            });

            // Delete listeners
            tbody.querySelectorAll('[data-del]').forEach(btn => {
                btn.addEventListener('click', () => {
                    const id  = btn.dataset.del;
                    const upd = thLoad().filter(t => t.id !== id);
                    thSave(upd);
                    thRender();
                });
            });
        }

        thDrawEquity(filtered);
    }

    // Screenshot input: preview feedback + base64 storage
    let _screenshotBase64 = null;
    const thScreenInput = document.getElementById('th-screenshot-input');
    const thScreenLabel = document.getElementById('th-screenshot-label');
    const thScreenText  = document.getElementById('th-screenshot-text');
    const thScreenIcon  = document.getElementById('th-screenshot-icon');
    if (thScreenInput) {
        thScreenInput.addEventListener('change', () => {
            const file = thScreenInput.files[0];
            if (!file) return;
            const reader = new FileReader();
            reader.onload = e => {
                _screenshotBase64 = e.target.result;
                thScreenLabel.classList.add('has-image');
                thScreenIcon.textContent = '✅';
                thScreenText.textContent = file.name.length > 18 ? file.name.slice(0, 16) + '…' : file.name;
            };
            reader.readAsDataURL(file);
        });
    }

    // Add trade (with optional screenshot)
    const thAddBtn = document.getElementById('th-add-btn');
    if (thAddBtn) {
        thAddBtn.addEventListener('click', () => {
            const dir    = document.getElementById('th-dir').value;
            const entry  = parseFloat(document.getElementById('th-entry').value);
            const exit   = parseFloat(document.getElementById('th-exit').value);
            const result = document.getElementById('th-result').value;
            const manual = parseFloat(document.getElementById('th-pnl-input').value);

            if (!entry || !exit) { alert('Please enter both Entry and Exit prices.'); return; }

            let pnl = isNaN(manual) ? (dir === 'Buy' ? exit - entry : entry - exit) : manual;
            pnl = parseFloat(pnl.toFixed(5));

            const trade = {
                id:         Date.now().toString(36) + Math.random().toString(36).slice(2),
                ts:         Date.now(),
                direction:  dir,
                entry:      entry,
                exit:       exit,
                result:     result,
                pnl:        pnl,
                screenshot: _screenshotBase64 || null
            };

            const trades = thLoad();
            trades.push(trade);
            thSave(trades);

            // Reset form
            document.getElementById('th-entry').value     = '';
            document.getElementById('th-exit').value      = '';
            document.getElementById('th-pnl-input').value = '';
            if (thScreenInput)  thScreenInput.value = '';
            if (thScreenLabel)  thScreenLabel.classList.remove('has-image');
            if (thScreenIcon)   thScreenIcon.textContent  = '📷';
            if (thScreenText)   thScreenText.textContent  = 'Upload Chart';
            _screenshotBase64 = null;
            thRender();
        });
    }

    // Filter change
    const thFilterEl = document.getElementById('th-filter');
    if (thFilterEl) thFilterEl.addEventListener('change', thRender);

    // Clear all
    const thClearBtn = document.getElementById('th-clear-btn');
    if (thClearBtn) {
        thClearBtn.addEventListener('click', () => {
            if (confirm('Clear all trade history? This cannot be undone.')) {
                thSave([]);
                thRender();
            }
        });
    }

    // Lightbox close
    const thLightbox = document.getElementById('th-lightbox');
    if (thLightbox) {
        thLightbox.addEventListener('click', () => thLightbox.classList.remove('open'));
        document.getElementById('th-lightbox-close').addEventListener('click', e => {
            e.stopPropagation();
            thLightbox.classList.remove('open');
        });
        // ESC key closes lightbox
        document.addEventListener('keydown', e => {
            if (e.key === 'Escape') thLightbox.classList.remove('open');
        });
    }

    // Re-draw equity when tab becomes visible (canvas needs layout)
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', () => {
            if (link.dataset.page === 'trade-history') {
                setTimeout(thRender, 80);
            }
        });
    });

    // ─────────────────────────────────────────────────────────────────────────
    // CHATBOT MODULE (ChatGPT Style)
    // ─────────────────────────────────────────────────────────────────────────
    const chatContainer = document.getElementById('chat-container');
    const chatInput = document.getElementById('chat-input');
    const chatSendBtn = document.getElementById('chat-send-btn');
    const chatChips = document.querySelectorAll('.chip-btn');
    const chatFileInput = document.getElementById('chat-file-input');

    function appendMessage(role, content) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${role}-message`;
        msgDiv.innerHTML = `<div class="message-content">${content}</div>`;
        chatContainer.appendChild(msgDiv);
        
        // Use smooth scroll and slightly delay to ensure DOM is updated
        setTimeout(() => {
            chatContainer.scrollTo({
                top: chatContainer.scrollHeight,
                behavior: 'smooth'
            });
        }, 50);
    }

    function showTypingIndicator() {
        // Remove existing if any
        removeTypingIndicator();
        
        const indicator = document.createElement('div');
        indicator.className = 'typing-indicator';
        indicator.id = 'typing-indicator';
        indicator.innerHTML = `
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        `;
        chatContainer.appendChild(indicator);
        
        setTimeout(() => {
            chatContainer.scrollTo({
                top: chatContainer.scrollHeight,
                behavior: 'smooth'
            });
        }, 50);
    }

    function removeTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) indicator.remove();
    }

    async function handleSendMessage(text) {
        if (!text || text.trim() === '') return;
        
        // Add user message
        appendMessage('user', text);
        chatInput.value = '';

        // Show typing indicator
        showTypingIndicator();

        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text })
            });
            const data = await response.json();
            
            removeTypingIndicator();

            if (data.status === 'success') {
                appendMessage('ai', data.response);
            } else {
                appendMessage('ai', 'Sorry, I encountered an error: ' + data.message);
            }
        } catch (error) {
            removeTypingIndicator();
            appendMessage('ai', 'Error connecting to the trading brain. Please check your connection.');
            console.error('Chat error:', error);
        }
    }

    if (chatSendBtn) {
        chatSendBtn.addEventListener('click', () => handleSendMessage(chatInput.value));
    }

    if (chatInput) {
        chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') handleSendMessage(chatInput.value);
        });
    }

    // Handlers for quick chips
    chatChips.forEach(btn => {
        btn.addEventListener('click', () => handleSendMessage(btn.dataset.prompt));
    });

    if (chatFileInput) {
        chatFileInput.addEventListener('change', async () => {
            const file = chatFileInput.files[0];
            if (file) {
                appendMessage('user', `Uploaded chart: ${file.name}`);
                showTypingIndicator();

                try {
                    const formData = new FormData();
                    formData.append('image', file);
                    const response = await fetch('/api/validate-chart', {
                        method: 'POST',
                        body: formData
                    });
                    const result = await response.json();

                    if (!result.valid) {
                        removeTypingIndicator();
                        appendMessage('ai', `❌ This is not a trading chart. Please upload a valid chart image.`);
                        chatFileInput.value = '';
                        return;
                    }

                    // Valid chart, proceed with mock analysis
                    setTimeout(() => {
                        removeTypingIndicator();
                        appendMessage('ai', `I've received your chart "${file.name}". Analysis: Market is currently tapping a bullish FVG on the 4H timeframe. LTF structure shows a shift to bullish. Look for long entries above the displacement high.`);
                    }, 1800);

                } catch (error) {
                    removeTypingIndicator();
                    appendMessage('ai', `Error validating image: ${error.message}`);
                    chatFileInput.value = '';
                }
            }
        });
    }

    // Initial Load
    fetchNews();
    thRender();
});
