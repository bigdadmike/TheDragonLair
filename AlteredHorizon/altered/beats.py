"""beats.py - one line of story for each beat of a job (0.1.18). The words are data/beats.json.

line(st, job, beat, way, how) -> a sentence, or '' when there is none. how: clean, loud, hurt or short. No roll and no dice stream:
the lines for one thing come round in turn, from a place the life's own city picks, so nobody reads the same one twice running."""
import json
import os
import zlib

_WORDS = {}


def words():
    if not _WORDS:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'beats.json'), encoding='utf-8') as h:
            _WORDS.update(json.load(h))
    return _WORDS


def lines(job, beat, way, how):
    """(the key they are counted under, the lines)."""
    w = words()
    if beat != 1:
        side = ('in', 'out')[beat // 2]
        return '%s %s %s' % (side, way, how), (w[side].get(way) or {}).get(how) or []
    if how == 'clean':
        thing = next((t for t in sorted(w['take'], key=len, reverse=True) if job['Text'].endswith(t)), '')
        return thing, w['take'].get(thing) or []
    return '%s %s' % (job['Kind'], how), (w['missed'].get(job['Kind']) or {}).get(how) or []


def in_turn(st, key, said):
    if not said:
        return ''
    turn = st.setdefault('BeatLines', {})
    n = turn.get(key, zlib.crc32(('%s|%s' % (st['City']['Seed'], key)).encode('utf-8')) % len(said))
    turn[key] = (n + 1) % len(said)
    return said[n % len(said)]


def line(st, job, beat, way, how):
    return in_turn(st, *lines(job, beat, way, how))


def fight(st, way, how):
    """A round of a fight. how: crew (one of them is out of it), alone (a rival runner, or the last of them), miss."""
    return in_turn(st, 'fight %s %s' % (way, how), (words()['fight'].get(way) or {}).get(how) or [])
