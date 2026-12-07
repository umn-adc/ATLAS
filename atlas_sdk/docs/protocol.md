# protocol.py

`atlas_sdk/protocol.py` defines every message that the daemon and a strategy process can send each other.
It also defines the rules for turning those messages into bytes on the pipe.

Each kind of message is a class:

```python
class Bar(Msg):
    instrument_id: str
    close: Decimal
    ...
```

Every message inherits from `Msg`. `Msg` gives each message a tag: a field named `msg` that
holds the message's type name. When a `Bar` is encoded, the bytes include `"msg": "Bar"`.
The consumer (strategy process) reads the tag first, so it knows which kind of message
arrived and which event it should build.

A `Bar` is sent through a pipe as:

```json
{"msg": "Bar", "instrument_id": "AAPL.ALPACA", "timeframe": "1m", "close": "187.25", ...}
```

## Message Types

There are two types of messages to be sent through the pipe from _message bus <---> strategy process_

```python
DaemonMsg = Start | Bar | SubmitAck | Error | OrderUpdate | Filled | Account | Stop  # daemon -> strategy
StrategyMsg = Ready | Submit | Replace | Cancel | State                    # strategy -> daemon
```

The strategy process runs outside the daemon and it submits orders back to the message bus.
The message bus will then send the order to the risk gate then the order manager and so on.
The important consideration is that strategies only talk to the **Message Bus**.

`Account` is a snapshot of the deployment's equity, cash, PnL and drawdown. The daemon computes it
so the high-water mark (`peak_equity`) survives restarts and matches what the dashboard and Risk Gate see.
Only the latest snapshot matters; an older one can be replaced in the queue rather than delivered.

## Message Framing

A pipe is a continuous stream of bytes, so we need to mark where messages end and begin.
`protocol.py` defines this set of rules.

Every message is sent as a **Frame**.
Frames are a 4 byte big-endian length followed by a msgpack body.

```text
[length: 88][88 bytes of message][length: 32][32 bytes of message]...
```

`encode()` builds a **frame**. It turns the message into bytes and puts the length in front.

`write_frame()` encodes a message, writes it, and waits for the stream to drain.

`read_frame()` reads one **frame**. It reads the 4 byte length first, then reads exactly that
many bytes and decodes them into a message.

_A frame larger than 16 MB is rejected._

This protects the daemon from a broken or misbehaving strategy that sends a garbage length.
