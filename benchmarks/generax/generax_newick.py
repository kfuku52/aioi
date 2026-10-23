"""Development-only, explicit GeneRax Newick representation adapter."""
import re

from trees import parse

IDENTIFIER = 'safe-unquote-v1'


def safe_unquote(text):
    # Native Newick deliberately quotes every label. GeneRax2.1.3 rejects these
    # trees, including ordinary S0/g0 identifiers. Remove only redundant quotes;
    # never rename taxa, round lengths or change topology/root/child order.
    def replace(match):
        label = match.group()[1:-1].replace("''", "'")
        return label if re.fullmatch(r'[A-Za-z0-9_.-]+', label) else match.group()
    converted = re.sub(r"'(?:[^']|'')*'", replace, text)
    if "'" in converted:
        raise ValueError('GeneRax adapter cannot represent a label requiring quotes')
    if parse(text) != parse(converted):
        raise ValueError('GeneRax Newick adapter changed the parsed tree')
    return converted
