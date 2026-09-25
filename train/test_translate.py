"""Checks for translate.py's pure parts: python test_translate.py (no test runner needed)."""
from translate import assemble, lost, pieces, translate_lines


def test_narration_and_speech_are_separate_pieces():
    assert pieces("*Back from the hunt* we got venison, can you roast it?") == [
        (True, "Back from the hunt"), (False, "we got venison, can you roast it?")]
    assert pieces("love, *kiss* good morning") == [(False, "love,"), (True, "kiss"), (False, "good morning")]
    assert pieces("plain line") == [(False, "plain line")]
    assert pieces("*hug*") == [(True, "hug")]


def test_an_unclosed_asterisk_is_just_text():
    assert pieces("5 * 3 is fifteen") == [(False, "5 * 3 is fifteen")]


def test_narration_comes_back_between_asterisks():
    parts = pieces("*Back from the hunt* we got venison")
    assert assemble(parts, ["De volta da caça", "temos carne de veado"]) == "*De volta da caça* temos carne de veado"


def test_a_translation_that_lost_the_line_is_caught():
    source = "*Back from the hunt* we got venison, can you roast it on the furnace?"
    assert lost(source, "- Não. - Não. - Não.", "pt")
    assert lost(source, "Der Ofen.", "de")
    assert lost("*wipes the counter* The furnace is lit. Would you cook the beef?", "Der Ofen ist angezündet.", "de")
    assert not lost(source, "*De volta da caça* temos carne de veado, podes assá-la na fornalha?", "pt")
    # Chinese and Japanese are shorter in characters: their floor is lower.
    assert not lost("can you roast it on the furnace?", "你能在炉子上烤吗？", "zh-CN")
    assert lost("can you roast it on the furnace?", "", "ja")


def test_chinese_and_japanese_are_measured_against_english_words():
    assert not lost("A while later", "稍后", "zh-CN")
    assert not lost("After the battle", "戦後", "ja")
    assert lost("could you bring me the iron from the chest, please", "铁", "zh-CN")


def test_a_translation_that_rambles_is_caught():
    assert lost("hug me", "abrace-me abrace-me abrace-me abrace-me abrace-me abrace-me", "pt")
    assert not lost("no no no no no no", "não não não não não não", "pt")


def test_short_commands_may_grow_in_translation():
    assert not lost("*hug*", "*Umarmung*", "de")
    assert not lost("ok", "d'accord", "fr")
    assert not lost("sit", "Setzen Sie sich", "de")
    assert not lost("thx", "Danke schön", "de")


def test_doubled_asterisks_are_one_narration():
    assert pieces("**hug**") == [(True, "hug")]


def test_punctuation_stays_where_it_was():
    parts = pieces("*kiss*, good morning")
    assert parts == [(True, "kiss"), (False, ", good morning")]
    canned = {"kiss": "beijo", "good morning": "bom dia"}
    assert translate_lines(["*kiss*, good morning"], "pt", lambda texts: [canned[t] for t in texts]) == ["*beijo*, bom dia"]


def test_a_subtitle_dash_is_removed_not_dropped():
    canned = {"A while later": "Um tempo depois", "hey, collect the potatoes": "- Ei, colete as batatas."}
    assert translate_lines(["*A while later* hey, collect the potatoes"], "pt",
                           lambda texts: [canned[t] for t in texts]) == ["*Um tempo depois* Ei, colete as batatas."]


def test_music_notes_around_a_piece_are_removed():
    canned = {"At the market": "♪市場へ♪", "hey, please come along": "♪ お願いして来い"}
    assert translate_lines(["*At the market* hey, please come along"], "ja",
                           lambda texts: [canned[t] for t in texts]) == ["*市場へ* お願いして来い"]


def test_a_piece_cut_short_loses_the_line():
    canned = {"By the campfire": "Pelo fogo de acampamento", "hey take cover, please": "- Desculpa."}
    assert translate_lines(["*By the campfire* hey take cover, please"], "pt",
                           lambda texts: [canned[t] for t in texts]) == [None]


def test_a_lost_piece_loses_the_line():
    canned = {"kiss": "", "waves": "acena", "hi": "", "can you cook the meat?": "pode cozinhar a carne?",
              "wipes the counter": "- Não."}
    lines = ["*kiss*", "*waves* hi", "*wipes the counter* can you cook the meat?"]
    assert translate_lines(lines, "pt", lambda texts: [canned[t] for t in texts]) == [None, None, None]


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
