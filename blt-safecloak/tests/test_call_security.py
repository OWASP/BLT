"""Who may use the data channel, and where page scripts may come from."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
VIDEO_JS = (ROOT / 'public/js/video.js').read_text(encoding='utf-8')
PAGES = sorted((ROOT / 'src/pages').glob('*.html'))
SHARED_HOSTS = ('https://owaspblt.org/', 'https://git.owaspblt.org/')


def _block(start: str, end: str) -> str:
    """The source from `start` to the first `end` line after it."""
    begin = VIDEO_JS.index(start)
    return VIDEO_JS[begin:VIDEO_JS.index(end, begin) + len(end)]


def _run(scenario: str) -> dict:
    node = shutil.which('node')
    if not node:
        pytest.skip('node is not installed')
    source = '\n'.join([
        """
        const sent = [], received = [], handlers = {};
        const state = { peerId: "HHHHHH" }, walkieTalkieMode = false;
        const activeCalls = new Map(), activeDataConns = new Map(), lastProfileBroadcastAt = new Map();
        const peer = { on: (name, fn) => { handlers[name] = fn; } };
        const sendProfileTo = (id) => sent.push(["profile", id]);
        const sendChatHistoryTo = (id) => sent.push(["history", id]);
        const handleIncomingChatMessage = (data) => received.push(data.type);
        const handleIncomingChatHistory = () => received.push("chat-history");
        const callPeer = (id) => received.push("call:" + id);
        let prompts = 0;
        let consentGiven = false;
        const askConsent = async () => { prompts++; return false; };
        const glareResolvingPeers = new Set();
        function connect(id) {
          const on = {};
          const conn = { peer: id, closed: false, close() { this.closed = true; }, on: (n, f) => { on[n] = f; } };
          handlers.connection(conn);
          return { conn, emit: (n, d) => on[n] && on[n](d) };
        }
        """,
        _block('  function isValidRoomId(', '\n  }\n'),
        _block('  function isCallPeer(', '\n  }\n'),
        _block('  function setupDataConn(', '\n  }\n'),
        _block('    peer.on("call", ', '\n    });\n'),
        _block('    peer.on("connection", ', '\n    });\n'),
        '(async () => {',
        scenario,
        'console.log(JSON.stringify({ closed: c.conn.closed, sent, received, prompts }));',
        '})();',
    ])
    result = subprocess.run([node, '-e', source], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


SEND_ALL = """
  c.emit("open");
  c.emit("data", { type: "chat", text: "hi" });
  c.emit("data", { type: "chat-history", messages: [{ text: "forged" }] });
  c.emit("data", { type: "peers", ids: ["CCCCCC"] });
"""


@pytest.mark.parametrize('peer_id', ['AAAAAA', 'local', '<img src=x>', 'x-wrapper'])
def test_peer_outside_the_call_gets_and_sends_nothing(peer_id):
    result = _run(f'const c = connect({json.dumps(peer_id)});{SEND_ALL}')
    assert result == {'closed': True, 'sent': [], 'received': [], 'prompts': 0}


def test_peer_in_the_call_can_chat():
    result = _run(f'activeCalls.set("AAAAAA", {{}}); const c = connect("AAAAAA");{SEND_ALL}')
    assert result['closed'] is False
    assert result['sent'] == [['profile', 'AAAAAA'], ['history', 'AAAAAA']]
    assert result['received'] == ['chat', 'chat-history', 'call:CCCCCC']


def test_channel_stops_working_when_the_call_ends():
    result = _run('activeCalls.set("AAAAAA", {}); const c = connect("AAAAAA");'
                  f'activeCalls.delete("AAAAAA");{SEND_ALL}')
    assert (result['closed'], result['sent'], result['received']) == (True, [], [])


@pytest.mark.parametrize('peer_id,prompts', [('local', 0), ('<b>x</b>', 0), ('AAAAAA', 1)])
def test_calls_from_malformed_ids_are_refused_without_a_prompt(peer_id, prompts):
    result = _run(f'const c = {{ conn: {{ peer: {json.dumps(peer_id)}, closed: false,'
                  ' close() { this.closed = true; } } }; await handlers.call(c.conn);')
    assert (result['closed'], result['prompts']) == (True, prompts)


@pytest.mark.parametrize('page', PAGES, ids=lambda page: page.name)
def test_pages_only_load_scripts_from_blt(page):
    for src in re.findall(r'<script\b[^>]*\bsrc="([^"]+)"', page.read_text(encoding='utf-8')):
        if '//' in src:
            assert src.startswith(SHARED_HOSTS), src
        else:
            assert (ROOT / 'public' / src.lstrip('/')).is_file(), src
