"""Pastellfärger för hus, gränssnitt och effekter (aldrig för hundarna).

Alla färger som ritas med `pdraw` blandas mot vitt. Huset ritas först i vanliga färger och
får sedan ett vitt täckskikt (se house.py). Hundbilderna går aldrig genom detta.
"""
import pygame

AMOUNT = 0.45           # 0 = originalfärger, 1 = helt vitt


def pastel(c, amount=AMOUNT):
    c = tuple(c)
    rgb = tuple(int(v + (255 - v) * amount) for v in c[:3])
    return rgb + tuple(c[3:])


class _PDraw:
    """Som pygame.draw men med pastellfärger."""

    def __getattr__(self, name):
        fn = getattr(pygame.draw, name)

        def wrapper(surface, color, *a, **k):
            return fn(surface, pastel(color), *a, **k)
        return wrapper


pdraw = _PDraw()
