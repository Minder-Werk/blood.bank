"""Static facts from declarations, never behavioral guarantees."""
import re


def facts(sig):
    def effect(name):
        m = re.search(r'\b'+name+r'\s*\{([^}]*)\}',sig)
        return m[1].strip() if m else None
    return effect('needs'), effect('fails')
