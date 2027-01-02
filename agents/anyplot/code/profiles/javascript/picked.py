"""What a JavaScript file reads by a key that only the run knows, and the names under which it can call it.

`page[key]` can be any function of the page, so a rule about the functions that a file calls has to know where such a
value goes. `picked_nodes` walks the file once, notes for every place where its value goes next, and follows these
notes from the reads on, so its cost grows with the file and not with the number of names that lead to each other.

A place is a node (an expression), the node that binds a name, a member's name, or what a function takes or gives. The
notes go through names, choices, lists and objects, members, the parameters and the results of the file's own
functions, and the methods that hand on what a list holds. Each step says how deep the value then lies: a list that
holds such a value can't be called, and its parts can. A table that the file writes out (`const fs = { a: f }`) gives
only what the file put into it, so a read from it is no such value by itself.

What isn't followed: what a function of the page or of the library makes of its arguments, and what stands under a name
that code computes.
"""

from collections import defaultdict
from collections.abc import Hashable, Iterator, Mapping
from dataclasses import dataclass

from tree_sitter import Node

from ...treesitter import (
    JS_FUNCTIONS,
    JS_TYPE_WRAPPERS,
    JsBinding,
    Source,
    js_arguments,
    js_named,
    js_object,
    js_property,
    js_string,
    js_unwrap,
    walk,
)


_SAME, _INTO, _OUT = 0, 1, -1
"""The steps of a value to its next place: it stays what it is, a list or an object holds it there, or it is taken out
of what holds it, by any number of levels, because a `Map` has its values deeper than it gives them."""
_DEEPEST = 4
"""The levels told apart; what lies deeper counts as this deep."""

FUNCTION_METHODS = frozenset({"call", "apply", "bind"})
_RESULTS = {"flatMap": _INTO, "from": _INTO, "map": _INTO, "reduce": _SAME, "reduceRight": _SAME, "then": _INTO}
"""Methods whose result is made of what their function returns."""
CALLBACK_METHODS = frozenset(
    {*_RESULTS, "each", "every", "filter", "find", "findIndex", "findLast", "findLastIndex", "forEach", "some"}
)
"""Methods that call the function they get with the values of a list (`Array.from` takes it second)."""
_HANDED_ON = {
    **dict.fromkeys(("at", "find", "findLast", "get", "pop", "shift"), _OUT),
    **dict.fromkeys(("bind", "concat", "entries", "filter", "flat", "reverse", "slice", "sort", "splice"), _SAME),
    "values": _SAME,
}
"""Methods whose result is, or comes out of, the list, the map or the function they are called on."""
_FILLS = frozenset({"concat", "push", "set", "splice", "unshift"})
_BUILT_IN = frozenset({"Array", "Object", "Promise"})
"""Globals whose functions give back what they take (`Object.values`, `Array.of`, `Promise.resolve`)."""
_CHOICES = frozenset({"||", "&&", "??"})
_WRAPPERS = frozenset({"parenthesized_expression", "sequence_expression", "spread_element", *JS_TYPE_WRAPPERS})
_WRITES = frozenset({"assignment_expression", "augmented_assignment_expression"})
_MEMBERS = frozenset({"member_expression", "subscript_expression"})
_POSITIONS = range(10)
"""The parameters told apart; a later one counts as the last of them."""
_READ, _THIS = ("read",), ("this",)
"""Where a read by a key that only the run knows starts, and the object of every class and method of the file."""


@dataclass(frozen=True, slots=True)
class _Filled:
    """An object that gets a value inside, which it then has under every name that leads to it. No tuple, which would
    be equal to another place."""

    place: Hashable


def picked_nodes(source: Source, resolved: Mapping[int, JsBinding | None]) -> set[Hashable]:
    """The `id` of every expression whose value can be one that a key only the run knows took off an object. `resolved`
    has the binding that each name of the file reads, by the name's node."""
    notes = _Notes(source, resolved)
    for node in walk(source.root):
        notes.take(node)
    return notes.follow()


class _Notes:
    """Where the value of each place goes."""

    def __init__(self, source: Source, resolved: Mapping[int, JsBinding | None]) -> None:
        self.source = source
        self.resolved = resolved
        self.goes: dict[Hashable, list[tuple[Hashable, int]]] = defaultdict(list)
        self.members: dict[Hashable, list[tuple[Hashable, str, Hashable]]] = defaultdict(list)
        """The reads of a member (its object, its name, the place its value goes to), by the object and by the name."""
        self.functions: list[Node] = []
        """The functions around the current node."""
        self.own_methods = {
            self.key_text(node)
            for node in walk(source.root)
            if node.type == "method_definition"
            or (node.type == "pair" and js_unwrap(node.child_by_field_name("value") or node).type in JS_FUNCTIONS)
        }
        """Method names that the file gives a meaning of its own."""

    def follow(self) -> set[Hashable]:
        """The places that can have such a value themselves, by following the places together with its depth there."""
        start: tuple[Hashable, int] = (_READ, 0)
        found, stack = {start}, [start]
        while stack:
            origin, depth = stack.pop()
            reached: list[tuple[Hashable, int]] = []
            for place, step in self.goes.get(origin, ()):
                if step != _OUT:
                    reached.append((place, min(depth + step, _DEEPEST)))
                elif depth:
                    reached += [(place, level) for level in range(depth + 1)]
            for holder, name, place in self.members.get(origin, ()):  # an object holds a member one level deeper
                levels = [level for level in range(_DEEPEST + 1) if (name, level) in found]
                reached += [(place, level) for level in levels if (holder, min(level + 1, _DEEPEST)) in found]
            if isinstance(origin, _Filled):
                reached.append((origin.place, depth))
            for state in reached:
                if state not in found:
                    found.add(state)
                    stack.append(state)
        return {place for place, depth in found if not depth}

    def note(self, origin: Hashable, place: Hashable, step: int = _SAME) -> None:
        if origin is not None and place is not None:
            self.goes[origin].append((place, step))
            if step == _SAME:
                self.goes[_Filled(place)].append((_Filled(origin), _SAME))

    def note_member(self, holder: Hashable, name: str | None, place: Hashable) -> None:
        """`place` gets the member `name` of `holder`: such a value if the file wrote one under that name and the
        object holds one, whichever of the two is found last."""
        if name is not None:
            for half in (holder, name):
                self.members[half].append((holder, name, place))
            self.goes[_Filled(place)] += [(_Filled(name), _SAME), (_Filled(holder), _INTO)]

    # -- places ----------------------------------------------------------------------------

    def key_text(self, node: Node) -> str | None:
        """The name that a pair, a field or a method writes its value to, None for one that code computes."""
        keys = (node.child_by_field_name(field) for field in ("key", "name", "property"))
        key = next((one for one in keys if one is not None), node)
        if key.type == "computed_property_name" and js_named(key):
            return js_string(self.source, js_unwrap(js_named(key)[0]))
        return js_string(self.source, key) if key.type == "string" else self.source.text(key)

    def place_of(self, node: Node) -> Hashable:
        """Where a name or a member keeps its value; the node itself for anything else, such as a function."""
        node = js_unwrap(node)
        if node.type in _MEMBERS:
            return js_property(self.source, node)
        if node.type == "this":
            return _THIS
        binding = self.resolved.get(node.id)
        return binding.node.id if binding is not None else node.id

    def is_own_table(self, node: Node) -> bool:
        """Whether an object is a list or an object that the file writes out, or a `const` declared with one or with
        the list that `map` makes."""
        node = js_unwrap(node)
        binding = self.resolved.get(node.id)
        if binding is not None and binding.kind == "const" and binding.declaration.type == "variable_declarator":
            name, value = (binding.declaration.child_by_field_name(field) for field in ("name", "value"))
            if value is None or name is None or name.type != "identifier":
                return False
            node = js_unwrap(value)
            callee = node.child_by_field_name("function")
            if callee is not None:
                return js_property(self.source, js_unwrap(callee)) == "map" and "map" not in self.own_methods
        return node.type in ("array", "object")

    def parameters(self, function: Node) -> Iterator[tuple[range, Node, Node]]:
        """Each parameter: the positions it takes, its node, and the pattern in it, which TSX wraps with its type."""
        alone, listed = (function.child_by_field_name(field) for field in ("parameter", "parameters"))
        given = [alone] if alone is not None else js_named(listed) if listed is not None else []
        for index, parameter in enumerate(given):
            first = min(index, _POSITIONS[-1])
            pattern = parameter.child_by_field_name("pattern") or parameter
            last = len(_POSITIONS) if pattern.type == "rest_pattern" else first + 1
            yield range(first, last), parameter, pattern

    # -- notes -----------------------------------------------------------------------------

    def fill(self, origin: Hashable, target: Node) -> None:
        """A value goes into a name, a member or the names of a pattern."""
        stack: list[tuple[Hashable, Node]] = [(origin, target)]
        while stack:
            origin, target = stack.pop()
            target = js_unwrap(target)
            kind, part = target.type, ("part", target.id)
            if kind in ("assignment_pattern", "object_assignment_pattern"):
                left, right = target.child_by_field_name("left"), target.child_by_field_name("right")
                if left is not None and right is not None:
                    stack += [(origin, left), (right.id, left)]
            elif kind == "shorthand_property_identifier_pattern":
                self.note_member(origin, self.source.text(target), self.place_of(target))
            elif kind == "pair_pattern":
                value = target.child_by_field_name("value")
                if value is not None:
                    self.note_member(origin, self.key_text(target), part)
                    stack.append((part, value))
            elif kind == "array_pattern":
                self.note(origin, part, _OUT)
                stack += [(origin if one.type == "rest_pattern" else part, one) for one in js_named(target)]
            elif kind in ("object_pattern", "rest_pattern"):
                stack += [(origin, one) for one in js_named(target)]
            else:
                self.fill_member(origin, target, _SAME)

    def fill_member(self, origin: Hashable, target: Node, step: int) -> None:
        """A name or a member gets a value, or holds one, and every object on the way to it holds it deeper. Such an
        object holds it under each of its names."""
        current = js_unwrap(target)
        while current.type in _MEMBERS:
            name, inner = js_property(self.source, current), js_object(current)
            if name is not None:
                self.goes[origin].append((name, step))
            if inner is None:
                return
            step, current = min(step + 1, _DEEPEST), js_unwrap(inner)
        if step:
            self.goes[origin].append((_Filled(self.place_of(current)), step))
        else:
            self.note(origin, self.place_of(current))

    def name_function(self, place: Hashable, value: Node) -> None:
        """A function gets a name, so a call of the name fills its parameters and has its results."""
        function = js_unwrap(value)
        if function.type in JS_FUNCTIONS:
            self.note(("gives", function.id), ("gives", place))
            for position in _POSITIONS:
                self.note(("takes", place, position), ("takes", function.id, position))

    def take(self, node: Node) -> None:
        """Notes what one node says."""
        kind = node.type
        while self.functions and node.start_byte >= self.functions[-1].end_byte:
            self.functions.pop()
        if kind in JS_FUNCTIONS:
            self.take_function(node)
        elif kind == "return_statement":
            if self.functions and js_named(node):
                self.note(js_named(node)[0].id, ("gives", self.functions[-1].id))
        elif kind in ("array", "object"):
            for part in js_named(node):
                self.note(part.id, node.id, _SAME if part.type == "spread_element" else _INTO)
        elif kind == "binary_expression":
            operator = node.child_by_field_name("operator")
            for part in js_named(node) if operator is not None and self.source.text(operator) in _CHOICES else []:
                self.note(part.id, node.id)
        elif kind in _WRAPPERS or kind in ("await_expression", "ternary_expression"):
            for part in js_named(node)[1:] if kind == "ternary_expression" else js_named(node):
                self.note(part.id, node.id)
                if kind == "await_expression":
                    self.note(part.id, node.id, _OUT)
        elif kind in ("pair", "field_definition", "public_field_definition"):
            value = node.child_by_field_name("value")
            if value is not None:
                self.note(value.id, node.id)
                self.note(value.id, self.key_text(node))
                self.name_function(self.key_text(node), value)
                if kind != "pair":
                    self.note(value.id, _THIS, _INTO)
        elif kind in ("class_declaration", "class"):
            name = node.child_by_field_name("name")
            for place in (node.id, self.place_of(name) if name is not None else None):
                self.note(_THIS, place)
        elif kind in _MEMBERS:
            self.take_member(node)
        elif kind in ("identifier", "shorthand_property_identifier", "this"):
            if self.place_of(node) != node.id:
                self.note(self.place_of(node), node.id)
            if kind == "shorthand_property_identifier":
                self.note(node.id, self.source.text(node))
        elif kind in ("call_expression", "new_expression"):
            self.take_call(node)
        elif kind == "for_in_statement":
            left, right = node.child_by_field_name("left"), node.child_by_field_name("right")
            if left is not None and right is not None:
                self.note(right.id, ("each", node.id), _OUT)
                self.fill(("each", node.id), left)
        elif kind == "variable_declarator" or kind in _WRITES:
            fields = ("name", "value") if kind == "variable_declarator" else ("left", "right")
            target, value = (node.child_by_field_name(field) for field in fields)
            if target is not None and value is not None:
                self.note(value.id, node.id)
                self.fill(value.id, target)
                self.name_function(self.place_of(target), value)

    def take_member(self, node: Node) -> None:
        name, holder = js_property(self.source, node), js_object(node)
        if holder is not None and name is not None:
            self.note_member(holder.id, name, node.id)
        elif holder is not None and self.is_own_table(holder):
            self.note(holder.id, node.id, _OUT)
        else:
            self.note(_READ, node.id)

    def take_function(self, node: Node) -> None:
        self.functions.append(node)
        body, name = node.child_by_field_name("body"), node.child_by_field_name("name")
        if body is not None and body.type != "statement_block":
            self.note(body.id, ("gives", node.id))
        for positions, parameter, pattern in self.parameters(node):
            for position in positions:
                step = _INTO if pattern.type == "rest_pattern" else _SAME
                self.note(("takes", node.id, position), ("parameter", parameter.id), step)
            self.fill(("parameter", parameter.id), pattern)
            default = parameter.child_by_field_name("value")
            if default is not None:
                self.fill(default.id, pattern)
        if node.type == "method_definition":
            self.name_function(self.key_text(node), node)
            if any(child.type == "get" for child in node.children):  # a read of the member has what it returns
                self.note(("gives", node.id), node.id)
                self.note(("gives", node.id), self.key_text(node))
        elif name is not None:
            self.name_function(self.place_of(name), node)

    def take_call(self, node: Node) -> None:
        callee = node.child_by_field_name("function") or node.child_by_field_name("constructor")
        if callee is None:
            return
        callee, given = js_unwrap(callee), js_arguments(node)
        place = self.place_of(callee)
        self.note(("gives", place), node.id)
        if node.type == "new_expression":
            self.note(_THIS, node.id)
        for index, argument in enumerate(given):
            spread = argument.type == "spread_element"
            for position in _POSITIONS if spread else (min(index, _POSITIONS[-1]),):
                self.note(argument.id, ("takes", place, position), _OUT if spread else _SAME)
            if node.type == "new_expression":
                self.note(argument.id, node.id, _INTO)
        name, holder = js_property(self.source, callee), js_object(callee)
        if name is None or holder is None:
            return
        built_in = holder.type == "identifier" and self.source.text(holder) in _BUILT_IN
        if name in _HANDED_ON and name not in self.own_methods:
            self.note(holder.id, node.id, _HANDED_ON[name])
        for argument in given:
            if built_in or name in _FILLS:
                self.note(argument.id, node.id)
                self.note(argument.id, node.id, _INTO)
            if name in _FILLS:
                self.fill_member(argument.id, holder, _INTO)
            if name == "assign" and argument != given[0]:
                self.fill_member(argument.id, given[0], _SAME)
            if name in CALLBACK_METHODS:
                function = self.place_of(argument)
                for position in _POSITIONS[:3]:
                    self.note(node.id if built_in else holder.id, ("takes", function, position), _OUT)
                if name in _RESULTS:
                    self.note(("gives", function), node.id, _RESULTS[name])
