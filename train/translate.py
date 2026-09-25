"""Machine translation of our English lines, without losing them.

Translating a whole line with asterisk narration in it went wrong often (review, 2026-09-25): 12.6% of
such lines lost most of their content, against 2.3% of plain ones; Japanese turned the asterisks into
music notes; German "*wipes the counter* The furnace is lit. Would you cook the beef?" came back as
"Der Ofen ist angezündet.", still labelled COOK. So narration and speech are translated as separate
pieces and put back together, and a translation that plainly lost the line is dropped rather than
trained on under the English line's label.
"""
import re

NARRATION = re.compile(r"\*([^*]+)\*")
# Characters of translation per character of English below which the line was plainly cut short.
FLOOR = 0.45
# Chinese and Japanese write a word in one or two characters ("A while later", 稍后): there, characters
# per English word.
DENSE = {"zh-CN", "ja"}
DENSE_FLOOR = 0.5
CEILING = 3.0


def pieces(text):
    """The line as (is narration, text) pieces, in order; narration without its asterisks."""
    text = re.sub(r"\*{2,}", "*", text)
    parts, position = [], 0
    for match in NARRATION.finditer(text):
        before = text[position:match.start()].strip()
        if before:
            parts.append((False, before))
        parts.append((True, match.group(1).strip()))
        position = match.end()
    rest = text[position:].strip()
    if rest:
        parts.append((False, rest))
    return parts


def assemble(parts, translations):
    """The translated pieces joined again, narration back between asterisks."""
    line = ""
    for (narration, _), text in zip(parts, translations):
        piece = f"*{text}*" if narration else text
        line += piece if not line or re.match(r"[,.!?;:]", piece) else " " + piece
    return line


def _junk(text):
    """What NLLB writes when it has nothing: nothing, a run of dialogue dashes, music notes for asterisks."""
    text = text.strip()
    return not text or text.count(" - ") >= 2 or "♪" in text


def _clean(text):
    """NLLB learnt from subtitles and lyrics: it often puts a dialogue dash before a good translation,
    and in Japanese wraps narration in music notes."""
    return re.sub(r"^\s*-\s+", "", text.replace("♪", " ")).strip()


def _variety(text):
    words = text.split()
    return len(set(words)) / len(words) if len(words) >= 4 else 1.0


def lost(source, translated, locale):
    """Whether a translation plainly lost the line: empty, cut short, rambling, or the model's junk."""
    if _junk(translated) and not ("♪" in source and translated.strip()):
        return True
    text, english = translated.replace("*", "").strip(), source.replace("*", "").strip()
    if not text:
        return True
    # Short commands grow ("sit", "Setzen Sie sich"): the ceiling has slack in characters.
    floor = DENSE_FLOOR * len(english.split()) if locale in DENSE else FLOOR * len(english)
    if len(text) < floor or len(text) > CEILING * len(english) + 12:
        return True
    return _variety(text) < 0.4 <= _variety(english)


def translate_lines(lines, locale, translate_batch):
    """Each line translated piece by piece; None where the translation lost a piece or the line.

    Each piece is checked on its own as well: "*By the campfire* hey take cover" came back with the
    scene whole and the request as "Desculpa." (sorry), long enough overall to pass.

    Leading punctuation (", good morning" after a narration) stays as it was and is not translated.

    @param translate_batch turns a list of English texts into the locale's, in order (NLLB in build_data)
    """
    def split_lead(text):
        return re.match(r"^([,.!?;:\s]*)(.*)$", text, re.S).groups()

    unique = sorted({split_lead(text)[1] for line in lines for _, text in pieces(line)} - {""})
    translated = dict(zip(unique, translate_batch(unique))) if unique else {}
    out = []
    for line in lines:
        parts = pieces(line)
        done, broken = [], False
        for _, text in parts:
            lead, core = split_lead(text)
            if not core:
                done.append(lead)
                continue
            piece = _clean(translated[core])
            broken = broken or lost(core, piece, locale)
            done.append(lead + piece)
        whole = assemble(parts, done)
        out.append(None if broken or lost(line, whole, locale) else whole)
    return out


def nllb(batch_size=32):
    """NLLB-200 (distilled, 600M), loaded once: a function (English texts, NLLB code) to translations."""
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    name = "facebook/nllb-200-distilled-600M"
    tok = AutoTokenizer.from_pretrained(name, src_lang="eng_Latn")
    model = AutoModelForSeq2SeqLM.from_pretrained(name).to("cuda" if torch.cuda.is_available() else "cpu").eval()

    def translate_batch(texts, code):
        out = []
        for start in range(0, len(texts), batch_size):
            encoded = tok(texts[start:start + batch_size], return_tensors="pt", padding=True).to(model.device)
            with torch.no_grad():
                generated = model.generate(**encoded, max_new_tokens=48,
                                           forced_bos_token_id=tok.convert_tokens_to_ids(code))
            out.extend(tok.batch_decode(generated, skip_special_tokens=True))
        return out
    return translate_batch
