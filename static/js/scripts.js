  const fileInput    = document.getElementById('fileInput');
  const chosenFile   = document.getElementById('chosenFile');
  const uploadBtn    = document.getElementById('uploadBtn');
  const uploadStatus = document.getElementById('uploadStatus');
  const dropZone     = document.getElementById('dropZone');
  const chatWindow   = document.getElementById('chatWindow');
  const chatInput    = document.getElementById('chatInput');
  const sendBtn      = document.getElementById('sendBtn');

  fileInput.addEventListener('change', () => {
    if (fileInput.files[0]) {
      chosenFile.textContent = fileInput.files[0].name;
      uploadBtn.disabled = false;
    }
  });

  dropZone.addEventListener('dragover',  e => { e.preventDefault(); dropZone.classList.add('dragover'); });
  dropZone.addEventListener('dragleave', ()  => dropZone.classList.remove('dragover'));
  dropZone.addEventListener('drop', e => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    const f = e.dataTransfer.files[0];
    if (f && f.type === 'application/pdf') {
      fileInput.files = e.dataTransfer.files;
      chosenFile.textContent = f.name;
      uploadBtn.disabled = false;
    }
  });

  function setStatus(msg, type) {
    uploadStatus.textContent = msg;
    uploadStatus.className = 'upload-badge ' + type;
  }

  async function doUpload() {
    if (!fileInput.files[0]) return;
    uploadBtn.disabled = true;
    setStatus('Building graph — this may take a moment…', 'loading');
    const fd = new FormData();
    fd.append('file', fileInput.files[0]);
    try {
      const res  = await fetch('/upload', { method: 'POST', body: fd });
      const data = await res.json();
      if (res.ok) {
        setStatus(data.message || 'Graph created successfully.', 'success');
      } else {
        setStatus(data.error || 'Upload failed.', 'error');
        uploadBtn.disabled = false;
      }
    } catch {
      setStatus('Network error — is the Flask server running?', 'error');
      uploadBtn.disabled = false;
    }
  }

  function addMessage(text, role) {
    const empty = document.getElementById('chatEmpty');
    if (empty) empty.remove();
    const wrap = document.createElement('div');
    wrap.className = 'msg ' + role;
    const av  = document.createElement('div');
    av.className = 'avatar ' + (role === 'bot' ? 'av-bot' : 'av-user');
    av.textContent = role === 'bot' ? 'AI' : 'You';
    const bub = document.createElement('div');
    bub.className = 'bubble';
    bub.textContent = text;
    wrap.appendChild(av);
    wrap.appendChild(bub);
    chatWindow.appendChild(wrap);
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }

  function showTyping() {
    const empty = document.getElementById('chatEmpty');
    if (empty) empty.remove();
    const wrap = document.createElement('div');
    wrap.id = 'typingIndicator';
    wrap.className = 'msg bot';
    const av  = document.createElement('div');
    av.className = 'avatar av-bot';
    av.textContent = 'AI';
    const bub = document.createElement('div');
    bub.className = 'bubble';
    bub.innerHTML = '<div class="typing-dots"><span></span><span></span><span></span></div>';
    wrap.appendChild(av);
    wrap.appendChild(bub);
    chatWindow.appendChild(wrap);
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }

  function removeTyping() {
    const t = document.getElementById('typingIndicator');
    if (t) t.remove();
  }

  function handleKey(e) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); doAsk(); }
  }

  async function doAsk() {
    const q = chatInput.value.trim();
    if (!q) return;
    chatInput.value = '';
    sendBtn.disabled = true;
    addMessage(q, 'user');
    showTyping();
    try {
      const res = await fetch('/chat', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ question: q })
      });
      removeTyping();
      let answer;
      const raw = await res.text();
      try { const d = JSON.parse(raw); answer = d.answer || d.error || raw; }
      catch { answer = raw; }
      addMessage(answer, 'bot');
    } catch {
      removeTyping();
      addMessage('Could not reach the server. Is Flask running?', 'bot');
    } finally {
      sendBtn.disabled = false;
      chatInput.focus();
    }
  }