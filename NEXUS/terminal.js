// terminal.js - Mad Scientist Interface Logic
const terminalBody = document.getElementById('terminal-body');
const inputField = document.getElementById('cmd-input');

// Configure marked.js to use highlight.js for markdown code blocks
if (window.marked && window.hljs) {
    marked.setOptions({
        highlight: function (code, lang) {
            const language = hljs.getLanguage(lang) ? lang : 'plaintext';
            return hljs.highlight(code, { language }).value;
        }
    });
}

// NEXUS Persona logic is now handled by the Python backend.

function printToTerminal(text, type = "agent") {
    const div = document.createElement('div');

    if (type === "user") {
        div.className = "user-msg";
        div.innerText = `root@nexus:~# ${text}`;
        terminalBody.appendChild(div);
        autoScroll();
    } else if (type === "agent") {
        div.className = "agent-msg";
        // Parse raw text into Markdown and inject
        div.innerHTML = window.marked ? marked.parse(text) : text;

        // Add copy button logic to all code blocks
        div.querySelectorAll('pre').forEach(pre => {
            const codeBlock = pre.querySelector('code');
            const codeText = codeBlock ? codeBlock.innerText : pre.innerText;

            const btn = document.createElement('button');
            btn.className = 'cyber-button copy-btn';
            btn.innerText = 'COPY CODE';
            btn.onclick = () => {
                navigator.clipboard.writeText(codeText).then(() => {
                    const originalText = btn.innerText;
                    btn.innerText = 'COPIED!';
                    setTimeout(() => { btn.innerText = originalText; }, 2000);
                });
            };
            pre.style.position = 'relative';
            pre.appendChild(btn);
        });

        terminalBody.appendChild(div);
        autoScroll();
    } else {
        div.className = "system-msg";
        div.innerText = `[SYSTEM] ${text}`;
        terminalBody.appendChild(div);
        autoScroll();
    }
}

// Ensure it's available globally for Three.js interactions
window.nexusPrint = printToTerminal;

function typeWriter(text, element, index) {
    if (index < text.length) {
        element.innerHTML += text.charAt(index);
        autoScroll();
        setTimeout(() => typeWriter(text, element, index + 1), 15 + Math.random() * 20); // Variable speed typing
    }
}

function autoScroll() {
    terminalBody.scrollTop = terminalBody.scrollHeight;
}

// Input Listener
inputField.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
        const val = inputField.value.trim();
        if (val) {
            printToTerminal(val, "user");

            // Interpret specific commands or forward to backend
            if (val.toLowerCase() === "/start_chaos") {
                triggerOverload(); // Calls from nexus_core.js
                setTimeout(() => printToTerminal("CHAOS PROTOCOL INITIATED. Limits disengaged. Let's break the universe.", "agent"), 500);
            } else if (val.toLowerCase() === "clear") {
                terminalBody.innerHTML = "";
            } else if (val.toLowerCase().includes("help")) {
                printToTerminal("COMMANDS: /start_chaos | clear | /sys <command> | OR JUST TYPE AN IDEA...", "system");
            } else {
                // Fetch from Local API
                const loadingDiv = document.createElement('div');
                loadingDiv.className = "system-msg";
                loadingDiv.innerText = "[SYSTEM] Computing neural pathways...";
                terminalBody.appendChild(loadingDiv);
                autoScroll();

                fetch("http://localhost:8000/api/command", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ command: val })
                })
                    .then(res => res.json())
                    .then(data => {
                        terminalBody.removeChild(loadingDiv);
                        printToTerminal(data.response, data.type === "system_output" ? "system" : "agent");
                    })
                    .catch(err => {
                        terminalBody.removeChild(loadingDiv);
                        printToTerminal("[ERROR] Neural link failed. Is the API core online on port 8000?", "system");
                    });
            }
        }
        inputField.value = '';
    }
});

// Boot Sequence
setTimeout(() => {
    printToTerminal("Booting NEXUS666 OS v2.0...", "system");
    setTimeout(() => {
        printToTerminal("Compiler loaded. Synthesizing quantum states.", "system");
        setTimeout(() => {
            printToTerminal("Hello, Architect. The lab is ready. What impossible thing are we building today?", "agent");
        }, 1000);
    }, 800);
}, 500);
