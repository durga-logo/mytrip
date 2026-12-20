(function () {
    'use strict';

    const fab = document.getElementById('vhChatFab');
    const panel = document.getElementById('vhChatPanel');
    const closeBtn = document.getElementById('vhChatClose');
    const form = document.getElementById('vhChatForm');
    const input = document.getElementById('vhChatInput');
    const messagesEl = document.getElementById('vhChatMessages');
    const chipsEl = document.getElementById('vhChatChips');
    const endpoint = panel ? panel.dataset.endpoint : '';

    if (!fab || !panel || !form || !input || !messagesEl) {
        return;
    }

    function getCookie(name) {
        const value = `; ${document.cookie}`;
        const parts = value.split(`; ${name}=`);
        if (parts.length === 2) {
            return parts.pop().split(';').shift();
        }
        return '';
    }

    function scrollToBottom() {
        messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function appendMessage(text, isUser) {
        const bubble = document.createElement('div');
        bubble.className = `vh-msg ${isUser ? 'vh-msg-user' : 'vh-msg-bot'}`;
        bubble.textContent = text;
        messagesEl.appendChild(bubble);
        scrollToBottom();
    }

    function appendCards(cards) {
        if (!Array.isArray(cards) || cards.length === 0) {
            return;
        }
        const wrap = document.createElement('div');
        wrap.className = 'd-flex flex-column gap-2 align-self-stretch';
        cards.forEach((card) => {
            const link = document.createElement('a');
            link.className = 'vh-chat-card';
            link.href = card.url || '#';

            const top = document.createElement('div');
            top.className = 'd-flex justify-content-between align-items-start gap-2';

            const title = document.createElement('span');
            title.className = 'fw-semibold small';
            title.textContent = card.title || '';

            const badge = document.createElement('span');
            badge.className = 'badge bg-light text-dark border';
            badge.style.fontSize = '0.68rem';
            badge.textContent = card.badge || 'Info';

            top.appendChild(title);
            top.appendChild(badge);
            link.appendChild(top);

            if (card.subtitle) {
                const sub = document.createElement('div');
                sub.className = 'text-muted mt-1';
                sub.style.fontSize = '0.75rem';
                sub.textContent = card.subtitle;
                link.appendChild(sub);
            }

            wrap.appendChild(link);
        });
        messagesEl.appendChild(wrap);
        scrollToBottom();
    }

    function renderQuickReplies(replies) {
        if (!chipsEl || !Array.isArray(replies)) {
            return;
        }
        chipsEl.innerHTML = '';
        replies.forEach((label) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'vh-chip';
            btn.textContent = label;
            btn.addEventListener('click', () => {
                sendMessage(label);
            });
            chipsEl.appendChild(btn);
        });
    }

    async function sendMessage(text) {
        const clean = (text || '').trim();
        if (!clean) {
            return;
        }
        appendMessage(clean, true);
        input.value = '';
        input.disabled = true;

        try {
            const response = await fetch(endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken') || panel.dataset.csrf || '',
                },
                body: JSON.stringify({ message: clean }),
            });
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            const data = await response.json();
            appendMessage(data.reply || 'Here is what I found.', false);
            appendCards(data.cards || []);
            if (data.quick_replies) {
                renderQuickReplies(data.quick_replies);
            }
        } catch (err) {
            appendMessage('Sorry, I could not reach the assistant right now. Please try again.', false);
        } finally {
            input.disabled = false;
            input.focus();
        }
    }

    function togglePanel(show) {
        if (show) {
            panel.classList.remove('d-none');
            input.focus();
            scrollToBottom();
        } else {
            panel.classList.add('d-none');
        }
    }

    fab.addEventListener('click', () => {
        togglePanel(panel.classList.contains('d-none'));
    });

    if (closeBtn) {
        closeBtn.addEventListener('click', () => togglePanel(false));
    }

    form.addEventListener('submit', (event) => {
        event.preventDefault();
        sendMessage(input.value);
    });

    // Attach starter chips rendered server-side
    document.querySelectorAll('#vhChatChips .vh-chip').forEach((btn) => {
        btn.addEventListener('click', () => {
            sendMessage(btn.textContent);
        });
    });
})();
