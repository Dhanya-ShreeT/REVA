# faq_parser.py
import re
from collections import namedtuple
from fuzzywuzzy import process

FAQ = namedtuple("FAQ", ["key", "variants", "answer"])

def load_faqs_from_md(path):
    text = open(path, "r", encoding="utf-8").read()
    # Split by top-level headings that start with '# '
    blocks = re.split(r'(?m)^\\#\\s+', text)
    faqs = []
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        lines = block.splitlines()
        key = lines[0].strip()
        variants = []
        answer_lines = []
        mode = None
        for ln in lines[1:]:
            ln = ln.strip()
            if ln.lower().startswith("## variants"):
                mode = "variants"
                continue
            if ln.lower().startswith("### answer"):
                mode = "answer"
                continue
            if mode == "variants":
                variants += [v.strip() for v in re.split(r'[,\\|]', ln) if v.strip()]
            elif mode == "answer":
                answer_lines.append(ln)
        answer = "\n".join(answer_lines).strip()
        all_variants = [key] + variants
        faqs.append(FAQ(key=key, variants=all_variants, answer=answer))
    return faqs

def add_faq_to_md(path, key, variants, answer):
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n\n# " + key + "\n")
        f.write("## variants\n")
        f.write(", ".join(variants) + "\n")
        f.write("### answer\n")
        f.write(answer + "\n")

def find_best_faq(faqs, query, min_score=60):
    # Builds mapping of candidate strings to FAQ object
    choices = []
    mapping = {}
    for faq in faqs:
        for v in faq.variants:
            choices.append(v)
            mapping[v] = faq
    match, score = process.extractOne(query, choices)
    if score >= min_score:
        return mapping[match], score
    return None, score
