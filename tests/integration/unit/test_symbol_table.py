from integration.symbol_table import RESERVED_CATEGORY, SymbolEntry, SymbolTable


def test_reserved_words_are_loaded_first_with_the_pr_category():
    table = SymbolTable(["se", "entao"])
    assert table.entries == (
        SymbolEntry(0, "se", RESERVED_CATEGORY),
        SymbolEntry(1, "entao", RESERVED_CATEGORY),
    )
    assert RESERVED_CATEGORY == "PR"


def test_duplicate_reserved_words_are_kept_once():
    assert len(SymbolTable(["se", "se", "entao"])) == 2


def test_new_lexemes_get_the_next_address():
    table = SymbolTable(["se"])
    first = table.register("x", "id")
    second = table.register("10", "num_int")
    assert (first.address, second.address) == (1, 2)
    assert len(table) == 3


def test_registering_a_known_lexeme_returns_the_existing_entry():
    table = SymbolTable()
    first = table.register("x", "id")
    assert table.register("x", "id") is first
    assert len(table) == 1


def test_existing_category_wins_over_the_requested_one():
    table = SymbolTable(["se"])
    assert table.register("se", "id").category == "PR"


def test_lookup():
    table = SymbolTable(["se"])
    assert table.lookup("se") == SymbolEntry(0, "se", "PR")
    assert table.lookup("x") is None


def test_empty_table():
    table = SymbolTable()
    assert len(table) == 0
    assert table.entries == ()
