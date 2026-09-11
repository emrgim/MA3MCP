"""Send grandMA3 command-line strings via OSC /cmd (official 2.4 remote OSC).

Requires onPC/console running, Enable Input + Receive Command = Yes.
https://help.malighting.com/grandMA3/2.1/HTML/remote_inputs_osc.html
"""

from __future__ import annotations

from pythonosc.udp_client import SimpleUDPClient


def send_cmd(ip: str, port: int, command: str) -> None:
    text = command.strip()
    if not text:
        raise ValueError("empty command")
    client = SimpleUDPClient(ip, port)
    client.send_message("/cmd", text)
