"""Chat apps people use to reach Kaaval, behind one port (non-negotiable 8).

An adapter only translates: it checks that a request really came from its service, turns it into
an `InboundEvent`, and sends an `OutboundMessage`. What happens is decided in `bot.py`, through the
same services the web uses, so a chat has no permission of its own.
"""
