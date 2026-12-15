"""Shared by the build and by scripts/check-source.py: how a stored TempleOS line is shown on a page.

A TempleOS document (.DD) stores formatting as commands between dollar signs (colours, links, layout). The site shows a
"plain" view: the commands are removed, a command that carries text (a link or a text command) is replaced by that text,
and "$$" is a literal dollar. HolyC sources (.HC, .HH) and other files are shown "raw", exactly as stored.
The checker recomputes this view from the files in source/ and compares it with what a page prints.
"""
import re

_TEXT_CMD = re.compile(r'\$(?:TX|LK|MA|FI|BI|HL)[^,$"]*,"((?:[^"\\]|\\.)*)"[^$]*\$')
_ANY_CMD = re.compile(r'\$[A-Za-z0-9+\-]+[^$]*\$')


def plain(text: str) -> str:
    out = []
    for line in text.split("\n"):
        line = line.replace("$$", "\x00")
        line = _TEXT_CMD.sub(lambda m: m.group(1).replace('\\"', '"'), line)
        line = _ANY_CMD.sub("", line)
        out.append(line.replace("\x00", "$"))
    return "\n".join(out)


def view(text: str, mode: str) -> str:
    if mode == "plain":
        return plain(text)
    if mode == "raw":
        return text
    raise ValueError("unknown view " + mode)
