import pytest
from quantum_swarm.expression import Expression, ExpressionError, MAX_VALUE


@pytest.mark.parametrize("source,values,expected", [
    ("abs(a-b)", {"a":2,"b":5}, 3),
    ("a if a >= b else b", {"a":-4,"b":-2}, -2),
    ("min(a,b)", {"a":3,"b":1}, 1),
    ("a < b and b <= 10", {"a":1,"b":5}, True),
    ("not (a == b)", {"a":1,"b":1}, False),
    ("0 if a == 0 else b // a", {"a":0,"b":5}, 0),
    ("a == 0 or b // a > 1", {"a":0,"b":5}, True),
    ("a != 0 and b // a > 1", {"a":0,"b":5}, False),
    ("a % b", {"a":-3,"b":2}, 1),
])
def test_allowed_operations(source, values, expected):
    result = Expression.parse(source, ("a","b")).evaluate(values)
    assert result == expected and type(result) is type(expected)


@pytest.mark.parametrize("source", [
    "open('file')", "__import__('os')", "a.__class__", "a[0]", "[a for a in range(10)]",
    "lambda: 1", "exec('pass')", "a ** 100", "1.0", "'string'", "None", "(a := 1)",
    "unknown", "max(a,b,key=abs)", "abs(a,b)", "min(a)", "abs(*[a])", "a; b",
    "1 << 20", "1000000000001", "f'{a}'", "a+"*40+"b", "a"*513,
])
def test_restricted_constructs_rejected(source):
    with pytest.raises(ExpressionError):
        Expression.parse(source, ("a","b"))


@pytest.mark.parametrize("source,values", [
    ("a // b", {"a":1, "b":0}),
    ("a * b", {"a":10**9,"b":10**9}),
    ("a+1", {"a":True,"b":1}),
    ("b if a else 0", {"a":1,"b":0}),
    ("a+b", {"a":10**9+1, "b":0}),
    ("a+b", {"a":1}),
])
def test_runtime_boundaries(source, values):
    with pytest.raises(ExpressionError):
        Expression.parse(source, ("a","b")).evaluate(values)
