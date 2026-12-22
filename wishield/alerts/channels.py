"""Injected connectivity and simulated transports. No sockets or device access."""
from dataclasses import dataclass, field
import hmac
import json
import os
import re
import ssl
from typing import Protocol

ONLINE = ("mqtt", "https", "email", "push")
CHANNELS = ONLINE + ("sms", "buzzer")


def tls_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


class AT(Protocol):
    def exchange(self, command: str, timeout_s: float) -> str: ...


class SMS(Protocol):
    def submit(self, key: str, alias: str, text: str, timeout_s: float) -> str: ...


@dataclass
class Adapter:
    """Map a logical notification to an injected transport, never a live endpoint."""
    channel: str
    transport: object
    available: bool = True
    secret: bytes = field(default=b"", repr=False)

    @classmethod
    def environment(cls, channel, transport):
        if channel not in ONLINE:
            raise ValueError("online adapter required")
        return cls(channel, transport, secret=os.environ["WISHIELD_TRANSPORT_KEY"].encode())

    def submit(self, key, alias, text, timeout_s):
        payload = {
            "mqtt": dict(topic="alerts/"+alias, qos=1, payload=text),
            "https": dict(method="POST", body={"message":text}),
            "email": dict(subject="WiShield review", body=text),
            "push": dict(title="WiShield", body=text),
            "buzzer": dict(pattern="warning"),
            "sms": dict(body=text),
        }[self.channel]
        if self.channel in ONLINE:
            if len(self.secret)<32:
                raise ValueError("missing transport key")
            body = json.dumps([self.channel,key,alias,payload],sort_keys=True).encode()
            payload = dict(message=payload,signature=hmac.digest(self.secret,body,"sha256").hex())
        return self.transport(self.channel,key,alias,payload,timeout_s,
                              tls_context() if self.channel in ONLINE else None)


@dataclass
class Modem:
    port: AT
    gateway: SMS
    timeout_s: float = 3

    def probe(self) -> str:
        try:
            if self.port.exchange("AT", self.timeout_s).strip() != "OK":
                return "absent"
            status = self.port.exchange("AT+CEREG?", self.timeout_s)
            if re.search(r"(?m)^\+CEREG:\s*\d+,\s*[15](?:,|\s|$)", status):
                return "registered"
            return "unregistered"
        except (OSError, UnicodeError):
            return "serial_error"


@dataclass
class MockAT:
    registration: int = 1
    present: bool = True

    def exchange(self, command, timeout_s):
        if not self.present:
            raise TimeoutError()
        return "OK" if command == "AT" else f"+CEREG: 0,{self.registration}\r\nOK"


@dataclass
class MockProvider:
    channel: str
    available: bool = True
    failures: int = 0
    accepted: dict = field(default_factory=dict)

    def submit(self, key, alias, text, timeout_s):
        if key in self.accepted:
            return "accepted"
        if not self.available or self.failures:
            self.failures = max(0, self.failures-1)
            return "failed"
        self.accepted[key] = (alias, text)
        return "accepted"


class Network:
    """Probe callbacks must be bounded. No online route is enabled implicitly."""
    def __init__(self, internet, providers, modem=None):
        self.internet, self.providers, self.modem = internet, providers, modem

    def sample(self) -> dict:
        try:
            online = self.internet() is True
        except OSError:
            online = False
        cellular = self.modem.probe() if self.modem else "absent"
        routes = [name for name in ONLINE if online and name in self.providers
                  and self.providers[name].available]
        if cellular == "registered" and getattr(self.modem.gateway, "available", True):
            routes.append("sms")
        local = "buzzer" in self.providers and self.providers["buzzer"].available
        return dict(internet=online, cellular=cellular, routes=routes, local=local,
                    all_unavailable=not routes and not local)

    def send(self, channel, key, alias, text, timeout):
        adapter = self.modem.gateway if channel == "sms" else self.providers[channel]
        try:
            status = adapter.submit(key, alias, text, timeout)
            return status if status in ("failed","accepted","delivered") else "unknown"
        except (OSError, UnicodeError, ValueError):
            return "unknown"


def simulated(online=lambda: True) -> Network:
    providers = {name: MockProvider(name) for name in CHANNELS}
    return Network(online, providers, Modem(MockAT(), providers["sms"]))
