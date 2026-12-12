"""Reviewable, explicitly approved edits to the authoritative SVG.

Approval references are operator attestations, not proof of consent. The caller
must obtain the decision outside this module; neither draft creation nor
validation grants permission to apply. Only apply_draft() and rollback() write
planas/map.svg. The JSONL audit stores changed fragments, not whole-map copies.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
import uuid
from xml.etree import ElementTree as ET
from xml.parsers import expat
from xml.sax.saxutils import escape

from .validation import SOURCE_STATUSES

SOURCE = "planas/map.svg"
LEDGER = "map_engine/ledger.jsonl"
SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
SCHEMA = "ravylume.map-patch.v1"
_LOCAL_URL = re.compile(r"url\(\s*['\"]?#([^\s)'\"]+)['\"]?\s*\)", re.I)
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_ATTR = re.compile(rb"\s+([^\s=/>]+)\s*=\s*(['\"])(.*?)\2", re.S)
_ALLOWED = set("svg g defs title desc metadata path rect circle ellipse line polyline polygon clipPath pattern linearGradient radialGradient stop mask symbol use text tspan textPath image a marker filter feBlend feColorMatrix feComponentTransfer feComposite feConvolveMatrix feDiffuseLighting feDisplacementMap feDistantLight feDropShadow feFlood feFuncA feFuncB feFuncG feFuncR feGaussianBlur feImage feMerge feMergeNode feMorphology feOffset fePointLight feSpecularLighting feSpotLight feTile feTurbulence switch view".split())
_GEOMETRY = {"x", "y", "x1", "x2", "y1", "y2", "cx", "cy", "r", "rx", "ry", "width", "height", "stroke-width", "opacity", "fill-opacity", "stroke-opacity", "offset", "pathLength"}
_DEFINITIONS = {"defs", "style", "clipPath", "mask", "pattern", "marker", "symbol", "linearGradient", "radialGradient", "filter"}


class PatchError(ValueError):
    """An operation refused without silently discarding an integrity gate."""

    def __init__(self, code: str, message: str, **details):
        self.code, self.details = code, details
        super().__init__(f"{code}: {message}")


def _utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _sha(data: bytes):
    return hashlib.sha256(data).hexdigest()


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _identifier(prefix):
    return f"{prefix}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:16]}"


def _repo(repo):
    result = Path(repo).resolve()
    if not result.is_dir():
        raise PatchError("repository", "Repository directory does not exist")
    return result


def _path(repo: Path, relative: str):
    path = repo / relative
    current = repo
    for part in Path(relative).parts:
        if part in ("..", ""):
            raise PatchError("path", "Path traversal is not allowed")
        current = current / part
        if current.is_symlink():
            raise PatchError("symlink", f"Refusing symbolic link: {current.relative_to(repo)}")
    if not path.resolve().is_relative_to(repo):
        raise PatchError("path", "Path leaves repository")
    return path


def _atomic(path: Path, data: bytes, mode=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode if mode is not None else (path.stat().st_mode & 0o777 if path.exists() else 0o600))
        os.replace(temporary, path)
        try:
            parent = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)
        except OSError:
            pass
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@contextmanager
def _locked(repo):
    lock = _path(repo, ".map-work/patches.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise PatchError("locked", "Another patch operation is active; inspect a stale lock manually") from exc
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(_json({"pid": os.getpid(), "created_at": _utc()}))
        yield
    finally:
        lock.unlink(missing_ok=True)


def _tag_end(data, start):
    quote = None
    for index in range(start, len(data)):
        char = data[index]
        if quote:
            if char == quote:
                quote = None
        elif char in (34, 39):
            quote = char
        elif char == 62:
            return index + 1
    raise PatchError("xml", "Unterminated XML tag")


@dataclass
class _Node:
    tag: str
    attributes: dict
    start: int
    open_end: int
    parent: "_Node | None" = None
    children: list = field(default_factory=list)
    close_start: int = 0
    end: int = 0
    self_closing: bool = False

    @property
    def local(self):
        return self.tag.rsplit(":", 1)[-1]

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


class _Document:
    def __init__(self, data: bytes):
        self.data = data
        _safe_text(data)
        self.nodes, stack = [], []
        parser = expat.ParserCreate()
        parser.ExternalEntityRefHandler = lambda *args: 0

        def start(name, attrs):
            begin = parser.CurrentByteIndex
            finish = _tag_end(data, begin)
            node = _Node(name, attrs, begin, finish, stack[-1] if stack else None,
                         self_closing=data[begin:finish].rstrip().endswith(b"/>"))
            if stack:
                stack[-1].children.append(node)
            self.nodes.append(node)
            stack.append(node)

        def end(name):
            node = stack.pop()
            node.close_start = node.open_end - 2 if node.self_closing else parser.CurrentByteIndex
            node.end = node.open_end if node.self_closing else _tag_end(data, node.close_start)

        parser.StartElementHandler, parser.EndElementHandler = start, end
        try:
            parser.Parse(data, True)
            self.tree = ET.fromstring(data)
        except (expat.ExpatError, ET.ParseError) as exc:
            raise PatchError("xml", str(exc)) from exc
        if not self.nodes or self.tree.tag != f"{{{SVG_NS}}}svg":
            raise PatchError("svg_root", "Expected one SVG root in the SVG namespace")
        self.root = self.nodes[0]
        self.ids, self.objects = {}, {}
        for node in self.nodes:
            for key, index in (("id", self.ids), ("data-object-id", self.objects)):
                value = node.attributes.get(key)
                if value is not None:
                    if not value.strip() or value in index:
                        raise PatchError("duplicate_id", f"Empty or duplicate {key}: {value!r}")
                    if key == "data-object-id" and (node.local != "g" or value.startswith("svg:")):
                        raise PatchError("object_id", "Stable object IDs belong to g elements and must not start with svg:")
                    index[value] = node
        _check_elements(self.tree)

    def resolve(self, identity):
        if not isinstance(identity, str) or not identity:
            raise PatchError("object_id", "An explicit object_id is required")
        node = self.ids.get(identity[4:]) if identity.startswith("svg:") else self.objects.get(identity)
        if node is None:
            raise PatchError("missing_object", f"Object does not exist: {identity}")
        return node

    def fragment(self, node):
        return self.data[node.start:node.end]


def _safe_text(data):
    try:
        text = data.decode("utf-8")
    except UnicodeError as exc:
        raise PatchError("encoding", "Only UTF-8 XML is supported") from exc
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.I):
        raise PatchError("xml_entity", "DTD and entity declarations are forbidden")
    if re.search(r"<\?(?!xml\s)[\s\S]*?\?>", text, re.I):
        raise PatchError("xml_instruction", "XML processing instructions are forbidden")
    return text


def _check_css(text):
    if "\\" in text or re.search(r"@|expression\s*\(|javascript\s*:|vbscript\s*:|behavior\s*:|-moz-binding", text, re.I):
        raise PatchError("active_style", "Active or escaped CSS is forbidden")
    remainder = _LOCAL_URL.sub("", text)
    if re.search(r"url\s*\(", remainder, re.I):
        raise PatchError("external_resource", "Only url(#local-id) resources are allowed")


def _check_elements(root):
    for element in root.iter():
        local = element.tag.rsplit("}", 1)[-1]
        if not element.tag.startswith("{" + SVG_NS + "}") or local not in _ALLOWED:
            raise PatchError("active_svg", f"Unsupported SVG element: {local}")
        if local == "style":
            _check_css("".join(element.itertext()))
        for name, value in element.attrib.items():
            key = name.rsplit("}", 1)[-1]
            if name == "{http://www.w3.org/XML/1998/namespace}base":
                raise PatchError("external_resource", "xml:base can redirect local references and is forbidden")
            if key.lower().startswith("on"):
                raise PatchError("event_handler", f"Event attributes are forbidden: {key}")
            if key.lower() == "href" and (not value.startswith("#") or len(value) < 2):
                raise PatchError("external_resource", "Only nonempty local fragment hrefs are allowed")
            if key == "style" or re.search(r"url\s*\(", value, re.I):
                _check_css(value)
            if key in _GEOMETRY:
                scalar = re.sub(r"(?:px|%|em|ex|pt|pc|cm|mm|in)$", "", value.strip())
                try:
                    number = float(scalar)
                    if not math.isfinite(number):
                        raise ValueError()
                    if key in {"r", "rx", "ry", "width", "height", "stroke-width", "pathLength"} and number < 0:
                        raise ValueError()
                except ValueError as exc:
                    raise PatchError("finite_geometry", f"Invalid {key}: {value!r}") from exc
            if key in {"d", "points", "viewBox", "transform", "patternTransform", "gradientTransform"}:
                if re.search(r"(?:nan|inf(?:inity)?)", value, re.I):
                    raise PatchError("finite_geometry", f"Non-finite {key}")
                for token in re.findall(_NUMBER, value):
                    if not math.isfinite(float(token)):
                        raise PatchError("finite_geometry", f"Non-finite {key}")


def _references(document):
    references = []

    def owners(node):
        ancestors = list(_ancestors(node))
        native = next((ancestor.attributes["data-object-id"] for ancestor in ancestors
                       if ancestor.attributes.get("data-object-id")), None)
        nearest = next(("svg:" + ancestor.attributes["id"] for ancestor in ancestors
                        if ancestor.attributes.get("id")), "svg:root")
        result = {native or nearest}
        # A reference on a layer is inherited/applied by all its child objects.
        # A nested definition contributes to the containing pattern/gradient.
        if not native:
            result.update(descendant.attributes["data-object-id"] for descendant in node.walk()
                          if descendant.attributes.get("data-object-id"))
            result.update("svg:" + descendant.attributes["id"] for descendant in node.walk()
                          if descendant.attributes.get("id") and not _is_definition(descendant)
                          and not any("data-object-id" in ancestor.attributes for ancestor in _ancestors(descendant)))
        result.update("svg:" + ancestor.attributes["id"] for ancestor in ancestors
                      if ancestor.attributes.get("id") and _is_definition(ancestor))
        return sorted(result)

    for node in document.nodes:
        values = list(node.attributes.values())
        if node.local == "style":
            values.append(document.data[node.open_end:node.close_start].decode("utf-8"))
        targets = {match.group(1) for value in values for match in _LOCAL_URL.finditer(value)}
        for name, value in node.attributes.items():
            if name.rsplit(":", 1)[-1] == "href" and value.startswith("#"):
                targets.add(value[1:])
            if name in {"aria-labelledby", "aria-describedby"}:
                targets.update(value.split())
        if targets:
            references.extend({"owner": owner, "definition_id": target}
                              for owner in owners(node) for target in sorted(targets))
    return references


def _fragment(xml, source_document):
    if not isinstance(xml, str) or not xml.strip():
        raise PatchError("fragment", "A nonempty XML fragment is required")
    data = xml.encode("utf-8")
    if len(data) > 4_000_000:
        raise PatchError("fragment_size", "A single changed fragment exceeds 4 MB")
    _safe_text(data)
    if b"<?" in data:
        raise PatchError("fragment", "Fragments cannot contain XML declarations")
    declarations = {"xmlns": SVG_NS, "xmlns:xlink": XLINK_NS}
    declarations.update({k: v for k, v in source_document.root.attributes.items() if k.startswith("xmlns:")})
    start = "<svg " + " ".join(f'{key}="{escape(value, {chr(34): "&quot;"})}"' for key, value in declarations.items()) + ">"
    wrapped = _Document(start.encode("utf-8") + data + b"</svg>")
    if len(wrapped.root.children) != 1 or (wrapped.tree.text or "").strip() or (list(wrapped.tree)[0].tail or "").strip():
        raise PatchError("fragment", "Exactly one SVG element is required per fragment")
    node = wrapped.root.children[0]
    return data, node


def _structural_guard(node):
    nested = [n for n in node.walk() if n is not node and "data-object-id" in n.attributes]
    if node.parent is None or node.local == "defs" or nested:
        raise PatchError("container_scope", "Edit individual objects; a container of identified objects cannot be treated as one object")
    if _is_definition(node):
        raise PatchError("definition_scope", "Use replace_definition for definitions")


def _is_definition(node):
    return any(ancestor.local in _DEFINITIONS for ancestor in _ancestors(node))


def _target(document, scope, selector):
    if selector in (None, ".", "self"):
        return scope
    if isinstance(selector, list) and all(isinstance(index, int) and not isinstance(index, bool) and index >= 0 for index in selector):
        node = scope
        try:
            for index in selector:
                node = node.children[index]
            return node
        except IndexError as exc:
            raise PatchError("target", "Child-index target does not exist") from exc
    if isinstance(selector, str) and selector.startswith(("svg:", "#")):
        identity = selector[4:] if selector.startswith("svg:") else selector[1:]
        node = document.ids.get(identity)
        if node and any(node is descendant for descendant in scope.walk()):
            return node
    raise PatchError("target", "Target must be self, an in-object svg:id, or a zero-based child-index list")


def _attributes(opening, attributes):
    if not isinstance(attributes, dict) or not attributes:
        raise PatchError("attributes", "attributes must be a nonempty object; null removes an attribute")
    replacements = {}
    for name, value in attributes.items():
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.:-]*", name):
            raise PatchError("attribute_name", "Invalid attribute name")
        if name in {"id", "data-object-id", "xmlns"} or name.startswith("xmlns:") or name.rsplit(":", 1)[-1].lower().startswith("on"):
            raise PatchError("attribute_identity", f"Attribute cannot be changed through set_attributes: {name}")
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int, float))):
            raise PatchError("attribute_value", f"Attribute {name} must be a string, finite number or null")
        if isinstance(value, float) and not math.isfinite(value):
            raise PatchError("finite_geometry", f"Non-finite attribute {name}")
        replacements[name.encode()] = None if value is None else str(value)
    seen = set()

    def replace(match):
        name = match.group(1)
        if name not in replacements:
            return match.group(0)
        seen.add(name)
        value = replacements[name]
        return b"" if value is None else b" " + name + b'="' + escape(value, {'"': "&quot;"}).encode("utf-8") + b'"'

    changed = _ATTR.sub(replace, opening)
    extra = b"".join(b" " + name + b'="' + escape(value, {'"': "&quot;"}).encode("utf-8") + b'"'
                     for name, value in replacements.items() if name not in seen and value is not None)
    close = changed.rfind(b"/>") if changed.rstrip().endswith(b"/>") else changed.rfind(b">")
    return changed[:close] + extra + changed[close:]


def _operation(data, operation):
    if not isinstance(operation, dict):
        raise PatchError("operation", "Each operation must be an object")
    kind, identity = operation.get("op"), operation.get("object_id")
    fields = {"set_attributes": {"target", "attributes"}, "replace_object": {"xml"},
              "add_object": {"target", "xml", "before"}, "remove_object": set(),
              "replace_definition": {"xml", "create", "remove"}}
    if not isinstance(kind, str) or kind not in fields:
        raise PatchError("operation", f"Unsupported operation: {kind!r}")
    allowed = {"op", "object_id"} | fields[kind]
    if set(operation) - allowed:
        raise PatchError("operation_field", "Unknown operation fields: " + ", ".join(sorted(set(operation) - allowed)))
    document = _Document(data)
    if not isinstance(identity, str) or not identity:
        raise PatchError("object_id", "Every operation requires an object_id")
    before_node = None
    if kind == "add_object":
        if identity in document.objects or (identity.startswith("svg:") and identity[4:] in document.ids):
            raise PatchError("duplicate_object", f"Object already exists: {identity}")
        replacement, fragment = _fragment(operation.get("xml"), document)
        key, value = ("id", identity[4:]) if identity.startswith("svg:") else ("data-object-id", identity)
        if fragment.attributes.get(key) != value or (key == "data-object-id" and fragment.local != "g"):
            raise PatchError("object_identity", "Added XML root must carry the requested stable identity")
        if any(not fragment.attributes.get(name, "").strip() for name in ("data-name", "data-kind", "data-source")):
            raise PatchError("object_metadata", "New objects require nonempty data-name, data-kind and data-source")
        if fragment.attributes.get("data-source-status") not in SOURCE_STATUSES:
            raise PatchError("object_metadata", "New objects require data-source-status: " + ", ".join(sorted(SOURCE_STATUSES)))
        if any(n is not fragment and "data-object-id" in n.attributes for n in fragment.walk()):
            raise PatchError("container_scope", "Add identified objects individually")
        anchor = None
        if "before" in operation:
            anchor_id = operation["before"]
            if not isinstance(anchor_id, str) or not anchor_id or anchor_id == identity:
                raise PatchError("add_anchor", "before must name another existing native or svg: object ID")
            anchor = document.resolve(anchor_id)
        parent = (anchor.parent if anchor is not None and "target" not in operation
                  else document.resolve(operation.get("target") or "svg:map-drawing"))
        if parent is None or parent.local not in {"g", "svg"} or parent.self_closing:
            raise PatchError("add_parent", "Addition requires an existing open SVG group")
        if any("data-object-id" in n.attributes for n in _ancestors(parent)):
            raise PatchError("add_parent", "Do not nest an object inside another identified object")
        if anchor is not None and anchor.parent is not parent:
            raise PatchError("add_anchor", "before must be a direct child of the chosen target parent")
        start = end = anchor.start if anchor is not None else parent.close_start
    elif kind == "replace_definition":
        if not identity.startswith("svg:"):
            raise PatchError("definition_id", "Definitions use object_id='svg:<id>'")
        before_node = document.ids.get(identity[4:])
        if before_node is not None:
            if not _is_definition(before_node):
                raise PatchError("definition_scope", "The target is not a definition or style element")
            if any("data-object-id" in n.attributes for n in before_node.walk()):
                raise PatchError("container_scope", "A definition cannot contain identified map objects")
            start, end = before_node.start, before_node.end
        else:
            if operation.get("create") is not True or operation.get("remove"):
                raise PatchError("missing_definition", "Set create=true to add a new named definition")
            definitions = [n for n in document.nodes if n.local == "defs" and n.parent is document.root]
            if len(definitions) != 1 or definitions[0].self_closing:
                raise PatchError("definitions", "Adding a definition requires one existing open defs element")
            start = end = definitions[0].close_start
        if operation.get("remove") is True:
            if "xml" in operation and operation["xml"] is not None:
                raise PatchError("definition", "remove=true cannot also supply XML")
            replacement = b""
        else:
            replacement, fragment = _fragment(operation.get("xml"), document)
            if fragment.attributes.get("id") != identity[4:] or any("data-object-id" in n.attributes for n in fragment.walk()):
                raise PatchError("definition_identity", "Definition root must keep its requested id and contain no map objects")
    elif kind in {"set_attributes", "replace_object", "remove_object"}:
        before_node = document.resolve(identity)
        if identity.startswith("svg:") and any("data-object-id" in node.attributes for node in _ancestors(before_node)):
            raise PatchError("object_scope", "Address the owning stable object; select its child with target")
        _structural_guard(before_node)
        start, end = before_node.start, before_node.end
        if kind == "remove_object":
            replacement = b""
        elif kind == "replace_object":
            replacement, fragment = _fragment(operation.get("xml"), document)
            key, value = ("id", identity[4:]) if identity.startswith("svg:") else ("data-object-id", identity)
            if fragment.attributes.get(key) != value or (key == "data-object-id" and fragment.local != "g"):
                raise PatchError("object_identity", "Replacement must preserve the stable object identity")
            if any(n is not fragment and "data-object-id" in n.attributes for n in fragment.walk()):
                raise PatchError("container_scope", "Replacement cannot introduce nested identified objects")
        else:
            target = _target(document, before_node, operation.get("target"))
            opening = _attributes(data[target.start:target.open_end], operation.get("attributes"))
            replacement = data[start:target.start] + opening + data[target.open_end:end]
    else:
        raise PatchError("operation", f"Unsupported operation: {kind!r}")
    before = data[start:end]
    changed = data[:start] + replacement + data[end:]
    _Document(changed)
    record = {"op": kind, "object_id": identity, "target": operation.get("target"),
              "start": start, "before": before.decode("utf-8"), "after": replacement.decode("utf-8"),
              "before_hash": _sha(data), "after_hash": _sha(changed)}
    if kind == "add_object" and "before" in operation:
        record["insertion_before"] = operation["before"]
    return changed, record


def _ancestors(node):
    while node:
        yield node
        node = node.parent


def _linear_batch(data, operations):
    """Index once for path-only edits. Preserve each sequential ledger entry.

    Only existing d attributes on separate path tags with numeric linear data
    qualify. No operation can change node identity, order or XML structure.
    """
    if len(operations) < 2 or not all(
        isinstance(op, dict) and set(op) == {"op", "object_id", "target", "attributes"}
        and op["op"] == "set_attributes" and isinstance(op["object_id"], str)
        and op["object_id"] and not op["object_id"].startswith("svg:")
        and isinstance(op["target"], list) and isinstance(op["attributes"], dict)
        and set(op["attributes"]) == {"d"} and isinstance(op["attributes"]["d"], str)
        and re.fullmatch(r"[MLZ0-9. \-]+", op["attributes"]["d"]) for op in operations
    ):
        return None
    doc = _Document(data)
    edits, changes = {}, []
    for op in operations:
        owner = doc.resolve(op["object_id"])
        _structural_guard(owner)
        node = _target(doc, owner, op["target"])
        if node.local != "path" or "d" not in node.attributes or node.start in edits:
            return None
        def offset(pos):
            return pos + sum(delta for at, delta in edits.items() if at < pos)
        start, end = offset(owner.start), offset(owner.end)
        left, right = offset(node.start), offset(node.open_end)
        opening = _attributes(data[left:right], op["attributes"])
        edits[node.start] = len(opening) - (right-left)
        if not edits[node.start] and opening == data[left:right]:
            continue
        replacement = data[start:left] + opening + data[right:end]
        changed = data[:start] + replacement + data[end:]
        changes.append({"op": op["op"], "object_id": op["object_id"], "target": op["target"],
                        "start": start, "before": data[start:end].decode("utf-8"),
                        "after": replacement.decode("utf-8"), "before_hash": _sha(data),
                        "after_hash": _sha(changed)})
        data = changed
    _Document(data)
    return data, changes


def _build(data, request):
    if not isinstance(request, dict) or not isinstance(request.get("title"), str) or not request["title"].strip():
        raise PatchError("request", "A nonempty title is required")
    if not isinstance(request.get("reason"), str) or not request["reason"].strip():
        raise PatchError("request", "A nonempty reason is required")
    operations = request.get("operations")
    if not isinstance(operations, list) or not 1 <= len(operations) <= 100:
        raise PatchError("request", "Provide 1 to 100 explicit operations")
    changes = []
    split = next((i for i, op in enumerate(operations)
                  if not isinstance(op, dict) or op.get("op") != "set_attributes"), len(operations))
    batch = _linear_batch(data, operations[:split])
    if batch is not None:
        data, changes = batch
        operations = operations[split:]
    for operation in operations:
        candidate, change = _operation(data, operation)
        if candidate != data:
            changes.append(change)
        data = candidate
    if not changes:
        raise PatchError("no_change", "The requested operations do not change the drawing")
    return data, changes


def _policies(repo):
    directory = _path(repo, "map_engine")
    files = sorted(directory.glob("*.json"))
    # A proposal records the code used to regenerate its derived layers.
    files.extend(sorted(directory.glob("*.py")))
    if (directory / "DESIGN-DNA.md").exists():
        files.append(directory / "DESIGN-DNA.md")
    return {str(path.relative_to(repo)): _sha(_path(repo, str(path.relative_to(repo))).read_bytes()) for path in files}


def _registry(repo):
    path = _path(repo, "map_engine/registry.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _impact(before, after, changes, registry):
    old, new = _Document(before), _Document(after)
    touched = sorted({c["object_id"] for c in changes})
    roots = []
    for document in (old, new):
        for identity in touched:
            node = document.ids.get(identity[4:]) if identity.startswith("svg:") else document.objects.get(identity)
            if node:
                roots.append(node)
    changed_ids = {node.attributes["id"] for root in roots for node in root.walk() if node.attributes.get("id")}
    definitions = {node.attributes["id"] for root in roots for node in root.walk()
                   if node.attributes.get("id") and _is_definition(node)}
    definitions.update(c["object_id"][4:] for c in changes if c["op"] == "replace_definition")
    refs = _references(old) + _references(new)
    # Resource and <use> dependencies are transitive, including references on
    # ancestor groups and definitions nested inside other definitions.
    impacted = changed_ids | definitions
    consumers = set()
    changed = True
    while changed:
        changed = False
        for reference in refs:
            if reference["definition_id"] in impacted:
                owner = reference["owner"]
                consumers.add(owner)
                if owner.startswith("svg:") and owner[4:] not in impacted:
                    impacted.add(owner[4:]); changed = True
                if not owner.startswith("svg:"):
                    for document in (old, new):
                        root = document.objects.get(owner)
                        if root:
                            owned = {node.attributes["id"] for node in root.walk() if node.attributes.get("id")}
                            if owned - impacted:
                                impacted.update(owned); changed = True
    style_change = ([old.fragment(node) for node in old.nodes if node.local == "style"] !=
                    [new.fragment(node) for node in new.nodes if node.local == "style"])
    if style_change:
        consumers.update(old.objects); consumers.update(new.objects)
        consumers.update("svg:" + node.attributes["id"] for document in (old, new) for node in document.nodes
                         if node.attributes.get("id") and not _is_definition(node)
                         and not any("data-object-id" in ancestor.attributes for ancestor in _ancestors(node)))
    constraints = [item for item in registry.get("constraints", []) if set(item.get("object_ids", [])) & (set(touched) | consumers) or set(item.get("definition_ids", [])) & impacted or item.get("object_id") in touched]
    return {"touched_object_ids": touched, "changed_definition_ids": sorted(definitions), "changed_svg_ids": sorted(changed_ids),
            "dependent_ids": sorted(consumers - set(touched)), "global_style_change": style_change,
            "references_before": [r for r in _references(old) if r["owner"] in touched or r["definition_id"] in impacted],
            "references_after": [r for r in _references(new) if r["owner"] in touched or r["definition_id"] in impacted],
            "constraints": constraints,
            "limits": ["Reference consumers may change appearance; this does not assert a geometric collision.",
                       "Nearby shapes and shared edges require explicit spatial constraints or visual review; arbitrary overlaps are not certified."]}


def _constraint_errors(registry, operations, impact=None):
    errors = []
    affected = set((impact or {}).get("touched_object_ids", [])) | set((impact or {}).get("dependent_ids", []))
    affected.update("svg:" + identity for identity in (impact or {}).get("changed_svg_ids", []))
    for constraint in registry.get("constraints", []):
        if constraint.get("enforcement") != "required" and constraint.get("enforced") is not True:
            continue
        kind = constraint.get("type", constraint.get("check"))
        targets = set(constraint.get("object_ids", []))
        targets.update("svg:" + identity for identity in constraint.get("definition_ids", []))
        if constraint.get("object_id"):
            targets.add(constraint["object_id"])
        if constraint.get("definition_id"):
            targets.add("svg:" + constraint["definition_id"])
        relevant = [op for op in operations if op.get("object_id") in targets]
        if not relevant and targets & affected:
            relevant = operations
        if kind in {"locked", "protected", "geometry_locked"}:
            if relevant:
                errors.append({"code": "constraint", "message": f"Required {kind} constraint forbids edits: {constraint.get('id', targets)}"})
        elif kind == "allowed_operations":
            allowed = constraint.get("operations", constraint.get("allowed_operations", []))
            if any(op.get("op") not in allowed for op in relevant):
                errors.append({"code": "constraint", "message": f"Operation forbidden by {constraint.get('id', kind)}"})
        elif kind not in {"object_exists", "required_object", "definition_exists", "reference_exists"}:
            errors.append({"code": "unsupported_required_constraint", "message": f"Required constraint is not implemented: {kind}"})
    return errors


def _validate(repo, path, operations, request=None):
    errors, warnings = [], []
    zone_report = None
    try:
        document = _Document(path.read_bytes())
        for reference in _references(document):
            if reference["definition_id"] not in document.ids:
                errors.append({"code": "missing_reference", "message": f"Missing #{reference['definition_id']}", "object_id": reference["owner"]})
        registry = _registry(repo)
        required = any(constraint.get("enforcement") == "required" or constraint.get("enforced") is True
                       for constraint in registry.get("constraints", []))
        impact = _impact(_path(repo, SOURCE).read_bytes(), document.data, operations, registry) if required else None
        errors.extend(_constraint_errors(registry, operations, impact))
        from .zones import validate_zone_change
        zone_report = validate_zone_change(_path(repo, SOURCE).read_bytes(), document.data,
                                           registry, request or {"operations": operations})
        errors.extend(zone_report["errors"])
        warnings.extend(zone_report["warnings"])
    except (OSError, ValueError, PatchError) as exc:
        errors.append({"code": getattr(exc, "code", "candidate"), "message": str(exc)})
    shared = None
    try:
        module = importlib.import_module("map_engine.validation")
        shared = module.validate_map(repo, map_path=path)
        errors.extend(shared.get("errors", [])); warnings.extend(shared.get("warnings", []))
    except ModuleNotFoundError as exc:
        if exc.name not in {"map_engine.validation", "map_engine.geometry", "map_engine.catalog"}:
            raise
        errors.append({"code": "validation_unavailable", "message": "Shared map validation must be installed before approval or apply"})
    except (OSError, ValueError, TypeError) as exc:
        errors.append({"code": "shared_validation", "message": str(exc)})
    quality = None
    if not errors and registry.get("objects"):
        from .quality import audit, compare
        before = audit(_path(repo, SOURCE).read_bytes(), registry)
        after = audit(document.data, registry)
        quality = compare(before, after)
        if quality["coverage_reductions"]:
            warnings.append({"code": "quality_coverage_reduced",
                             "message": "Sumažėjo atpažintų elementų skaičius. Patikrinkite, ar pašalinimas numatytas.",
                             "counts": quality["coverage_reductions"]})
        for finding in quality["added"]:
            (errors if finding["severity"] == "error" else warnings).append(finding)
        if request is not None and not errors:
            from .automation import draft_findings
            errors.extend(draft_findings(repo, document.data, registry))
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "checks": {"local_xml_safety_and_references": not errors, "shared": shared.get("checks", {}) if shared else {},
                       "zones": zone_report.get("checks", {}) if zone_report else {}},
            "zone_validation": zone_report,
            "quality": quality,
            "limits": list(dict.fromkeys((shared.get("limits", []) if shared else []) +
                                          (zone_report.get("limits", []) if zone_report else [])))}


def _draft_dir(repo, draft_id):
    if not isinstance(draft_id, str) or not re.fullmatch(r"draft-[A-Za-z0-9-]+", draft_id):
        raise PatchError("draft_id", "Invalid draft identifier")
    path = _path(repo, ".map-work/drafts/" + draft_id)
    if not path.is_dir():
        raise PatchError("draft_missing", "Draft does not exist in this working copy")
    return path


def _load_draft(repo, draft_id):
    folder = _draft_dir(repo, draft_id)
    raw = _path(repo, str((folder / "draft.json").relative_to(repo))).read_bytes()
    draft = json.loads(raw)
    if draft.get("schema") != SCHEMA or draft.get("draft_id") != draft_id or draft.get("source") != SOURCE:
        raise PatchError("draft_integrity", "Invalid draft envelope")
    return folder, draft, _sha(raw)


def _preview_documents(before, after, impact):
    # Use original/final objects, not intermediate operation fragments: a draft
    # may edit one object twice. Keep ancestor transforms/paint and definitions.
    result = {}
    for name, source in (("before", before), ("after", after)):
        identities = set(impact["touched_object_ids"]) | set(impact["dependent_ids"])
        document = _Document(source)
        selected = set()
        for identity in identities:
            node = document.ids.get(identity[4:]) if identity.startswith("svg:") else document.objects.get(identity)
            if node:
                selected.add(node.start)
        # A selected <use> can target visible geometry outside its object.
        added = True
        while added:
            added = False
            for reference in _references(document):
                if reference["owner"] in identities:
                    node = document.ids.get(reference["definition_id"])
                    if node and node.start not in selected:
                        selected.add(node.start)
                        identities.add("svg:" + reference["definition_id"])
                        added = True

        def fragment(node):
            if node.start in selected or node.local == "defs":
                return document.fragment(node)
            content = b"".join(fragment(child) for child in node.children)
            if not content and node is not document.root:
                return b""
            if node is document.root:
                content = b"<title>Changed objects and reference consumers; not a full overlap check</title>" + content
            return document.data[node.start:node.open_end] + content + document.data[node.close_start:node.end]

        result[f"{name}.svg"] = fragment(document.root)
    return result


def _patch_digest(draft):
    return _sha(_json({key: draft[key] for key in (
        "base_hash", "candidate_hash", "request", "changes", "policy_hashes", "impact")}))


def create_draft(repo: Path, request: dict, *, expected_hash=None) -> dict:
    """Create and validate a candidate; do not approve or alter map.svg."""
    repo = _repo(repo)
    original = _path(repo, SOURCE).read_bytes()
    if expected_hash is not None and _sha(original) != expected_hash:
        raise PatchError("stale_base", "Map changed during the scan. Regenerate the proposal.")
    request = json.loads(_json(request))
    if isinstance(request, dict) and "automatic_repairs" in request:
        raise PatchError("request", "automatic_repairs is generated by the draft workflow")
    if isinstance(request, dict) and "shared_moves" in request:
        from .topology import expand_request
        request = expand_request(original, _registry(repo), request)
    candidate, changes = _build(original, request)
    from .automation import prepare
    prepared = prepare(candidate, request, changes, _registry(repo))
    if prepared is not request:
        request = prepared
        candidate, changes = _build(original, request)
        if candidate == original:
            raise PatchError("no_change", "The requested edit only displaced generated elements. Change their driving profile.")
    draft_id = _identifier("draft")
    folder = _path(repo, ".map-work/drafts/" + draft_id)
    folder.mkdir(parents=True, exist_ok=False)
    draft = {"schema": SCHEMA, "draft_id": draft_id, "created_at": _utc(), "source": SOURCE,
             "base_hash": _sha(original), "candidate_hash": _sha(candidate), "request": request,
             "request_hash": _sha(_json(request)), "changes": changes, "policy_hashes": _policies(repo),
             "impact": _impact(original, candidate, changes, _registry(repo))}
    draft["patch_digest"] = _patch_digest(draft)
    _atomic(folder / "draft.json", _json(draft))
    _atomic(folder / "candidate.svg", candidate)
    _atomic(folder / "diff.json", _json({"changes": changes, "impact": draft["impact"]}))
    for filename, data in _preview_documents(original, candidate, draft["impact"]).items():
        _atomic(folder / filename, data)
    report = validate_draft(repo, draft_id)
    return {"draft_id": draft_id, "status": "validated" if report["ok"] else "invalid", "title": request["title"],
            "automatic_repairs": request.get("automatic_repairs", {}),
            "base_hash": draft["base_hash"], "candidate_hash": draft["candidate_hash"], "patch_digest": draft["patch_digest"],
            "impact": draft["impact"], "validation": report, "paths": _draft_paths(folder)}


def _draft_paths(folder):
    return {name: str(folder / filename) for name, filename in (("draft", "draft.json"), ("candidate", "candidate.svg"),
            ("diff", "diff.json"), ("before_preview", "before.svg"), ("after_preview", "after.svg"), ("validation", "validation.json"))}


def inspect_draft(repo: Path, draft_id: str) -> dict:
    """Return the concrete fragment diff and dependency impact for review."""
    repo = _repo(repo)
    folder, draft, digest = _load_draft(repo, draft_id)
    approval_path = _path(repo, str((folder / "approval.json").relative_to(repo)))
    approval = json.loads(approval_path.read_bytes()) if approval_path.exists() else None
    return {**draft, "draft_digest": digest, "current_source_hash": _sha(_path(repo, SOURCE).read_bytes()),
            "current_candidate_hash": _sha(_path(repo, str((folder / "candidate.svg").relative_to(repo))).read_bytes()), "approval": approval,
            "paths": _draft_paths(folder)}


def validate_draft(repo: Path, draft_id: str) -> dict:
    """Rebuild the candidate from its request and check every integrity lease."""
    repo = _repo(repo)
    folder, draft, digest = _load_draft(repo, draft_id)
    original = _path(repo, SOURCE).read_bytes()
    candidate_path = _path(repo, str((folder / "candidate.svg").relative_to(repo)))
    candidate = candidate_path.read_bytes()
    report = _validate(repo, candidate_path, draft["request"].get("operations", []), draft["request"])
    errors = report["errors"]
    if _sha(original) != draft["base_hash"]:
        errors.append({"code": "stale_base", "message": "The authoritative SVG changed; create a new draft"})
    if _sha(candidate) != draft["candidate_hash"]:
        errors.append({"code": "candidate_modified", "message": "Candidate bytes differ from the draft"})
    if _sha(_json(draft["request"])) != draft["request_hash"]:
        errors.append({"code": "draft_modified", "message": "Draft request changed; create a new draft"})
    if _policies(repo) != draft["policy_hashes"]:
        errors.append({"code": "policies_changed", "message": "Registry or rule files changed; review a new draft"})
    expected_digest = _patch_digest(draft)
    if expected_digest != draft.get("patch_digest"):
        errors.append({"code": "patch_digest", "message": "Patch contents no longer match their digest"})
    if _sha(original) == draft["base_hash"]:
        try:
            rebuilt, changes = _build(original, draft["request"])
            if rebuilt != candidate or changes != draft["changes"]:
                errors.append({"code": "rebuild_mismatch", "message": "Candidate or fragments do not match the reviewed operations"})
            impact = _impact(original, rebuilt, changes, _registry(repo))
            if impact != draft["impact"]:
                errors.append({"code": "impact_modified", "message": "Dependency report does not match the actual changed objects"})
            review_files = {"diff.json": _json({"changes": changes, "impact": impact}),
                            **_preview_documents(original, rebuilt, impact)}
            for filename, expected in review_files.items():
                path = _path(repo, str((folder / filename).relative_to(repo)))
                if not path.exists() or path.read_bytes() != expected:
                    errors.append({"code": "review_modified", "message": f"Review file {filename} differs from the actual candidate; create a new draft"})
        except PatchError as exc:
            errors.append({"code": exc.code, "message": str(exc)})
    report.update(ok=not errors, draft_id=draft_id, draft_digest=digest, candidate_hash=_sha(candidate), validated_at=_utc())
    _atomic(folder / "validation.json", _json(report))
    return report


def _attestation(reference):
    if not isinstance(reference, str) or not reference.strip() or len(reference) > 2000:
        raise PatchError("approval_required", "Supply a concrete nonempty operator approval reference (not an automatic consent claim)")
    return reference.strip()


def approve_draft(repo: Path, draft_id: str, approval_reference: str) -> dict:
    """Record an operator attestation for the exact validated candidate."""
    reference = _attestation(approval_reference)
    repo = _repo(repo)
    with _locked(repo):
        report = validate_draft(repo, draft_id)
        if not report["ok"]:
            raise PatchError("validation_failed", "Invalid draft cannot be approved", validation=report)
        folder, draft, digest = _load_draft(repo, draft_id)
        if digest != report["draft_digest"] or _sha((folder / "candidate.svg").read_bytes()) != report["candidate_hash"]:
            raise PatchError("approval_invalidated", "Draft changed during validation; review it again")
        approval = {"schema": SCHEMA, "kind": "operator_attestation", "draft_id": draft_id,
                    "draft_digest": digest, "patch_digest": draft["patch_digest"], "base_hash": draft["base_hash"],
                    "candidate_hash": draft["candidate_hash"], "policy_hashes": draft["policy_hashes"],
                    "approval_reference": reference, "approved_at": _utc()}
        _atomic(folder / "approval.json", _json(approval))
        return {"status": "approved", **approval}


def _read_ledger(repo, raw=None):
    path = _path(repo, LEDGER)
    records, previous = [], None
    if raw is None and not path.exists():
        return records
    for index, line in enumerate((path.read_bytes() if raw is None else raw).splitlines(), 1):
        if not line.strip():
            raise PatchError("ledger_integrity", f"Empty ledger line {index}")
        try:
            record = json.loads(line)
        except ValueError as exc:
            raise PatchError("ledger_integrity", f"Invalid ledger line {index}; do not apply until repaired") from exc
        if not isinstance(record, dict):
            raise PatchError("ledger_integrity", f"Ledger line {index} is not an event object")
        digest = record.pop("record_hash", None)
        if record.get("previous_record_hash") != previous or digest != _sha(_json(record)):
            raise PatchError("ledger_integrity", f"Invalid audit chain at line {index}")
        record["record_hash"] = digest
        records.append(record); previous = digest
    return records


def _append_ledger(repo, record):
    path = _path(repo, LEDGER)
    previous_bytes = path.read_bytes() if path.exists() else b""
    records = _read_ledger(repo, previous_bytes)
    record = {**record, "previous_record_hash": records[-1]["record_hash"] if records else None}
    record["record_hash"] = _sha(_json(record))
    # Atomically extend the transcript. A crash while writing a commit marker
    # must leave the preceding prepared fragments parseable for recovery.
    if (path.read_bytes() if path.exists() else b"") != previous_bytes:
        raise PatchError("ledger_integrity", "Audit transcript changed while preparing an append")
    separator = b"\n" if previous_bytes and not previous_bytes.endswith(b"\n") else b""
    _atomic(path, previous_bytes + separator + _json(record) + b"\n")
    return record


def _events(repo):
    events = {}
    for record in _read_ledger(repo):
        if record.get("record_type") == "change_prepared":
            events[record["event_id"]] = {**record, "status": "prepared"}
        elif record.get("record_type") == "change_committed":
            event = events.get(record.get("event_id"))
            if not event or event["record_hash"] != record.get("prepared_record_hash"):
                raise PatchError("ledger_integrity", "Commit marker has no matching prepared change")
            event["status"] = "committed"
    return events


def history(repo: Path, limit: int = 20) -> dict:
    """List newest audit event summaries without embedding XML fragments."""
    repo = _repo(repo)
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
        raise PatchError("limit", "History limit must be an integer between 1 and 200")
    events = list(_events(repo).values())
    current_hash = _sha(_path(repo, SOURCE).read_bytes())
    summaries = []
    for event in reversed(events[-limit:]):
        summaries.append({key: event.get(key) for key in (
            "event_id", "title", "kind", "status", "created_at", "before_hash", "after_hash", "touched_object_ids")})
        summaries[-1].update(approval_reference=event.get("approval", {}).get("approval_reference"),
                             rollback_lease_matches=current_hash == event["after_hash"])
        if event.get("reverts_event_id"):
            summaries[-1]["reverts_event_id"] = event["reverts_event_id"]
    return {"source": SOURCE, "current_source_hash": current_hash, "total_events": len(events),
            "limit": limit, "events": summaries}


def inspect_event(repo: Path, event_id: str) -> dict:
    """Read a durable event and exact fragments, also after a fresh clone."""
    repo = _repo(repo)
    if not isinstance(event_id, str) or not event_id:
        raise PatchError("event_id", "An event identifier is required")
    event = _events(repo).get(event_id)
    if event is None:
        raise PatchError("event_missing", "No durable change event has that ID")
    current_hash = _sha(_path(repo, SOURCE).read_bytes())
    return {**event, "current_source_hash": current_hash,
            "rollback_lease_matches": current_hash == event["after_hash"],
            "source_matches_before": current_hash == event["before_hash"],
            "approval_note": "This reference records an operator attestation, not independently verified user consent."}


def _commit(repo, before, after, event):
    source = _path(repo, SOURCE)
    if source.read_bytes() != before:
        raise PatchError("stale_base", "Source changed immediately before apply")
    prepared = _append_ledger(repo, {**event, "record_type": "change_prepared", "source": SOURCE,
                                   "before_hash": _sha(before), "after_hash": _sha(after), "created_at": _utc()})
    # Write-ahead fragments survive a crash between the atomic SVG replacement
    # and the final audit marker, and remain usable in a fresh clone.
    if source.read_bytes() != before:
        raise PatchError("stale_base", "Source changed after audit preparation; map was not replaced", event_id=event["event_id"])
    _atomic(source, after)
    try:
        _append_ledger(repo, {"record_type": "change_committed", "event_id": event["event_id"],
                              "prepared_record_hash": prepared["record_hash"], "committed_at": _utc()})
    except Exception as exc:
        raise PatchError("audit_finalize", "SVG changed; prepared fragments are durable. Inspect this event before retrying", event_id=event["event_id"]) from exc
    return {"status": "applied", "event_id": event["event_id"], "source": SOURCE,
            "before_hash": _sha(before), "after_hash": _sha(after), "touched_object_ids": event["touched_object_ids"],
            "approval_reference": event["approval"]["approval_reference"]}


def apply_draft(repo: Path, draft_id: str) -> dict:
    """Apply exactly the approved bytes under source, candidate and policy leases."""
    repo = _repo(repo)
    with _locked(repo):
        folder, draft, digest = _load_draft(repo, draft_id)
        approval_path = _path(repo, str((folder / "approval.json").relative_to(repo)))
        if not approval_path.exists():
            raise PatchError("approval_required", "Draft requires an explicit operator approval")
        approval_raw = approval_path.read_bytes()
        approval = json.loads(approval_raw)
        if approval.get("schema") != SCHEMA or approval.get("kind") != "operator_attestation" or approval.get("draft_id") != draft_id:
            raise PatchError("approval_invalidated", "Approval envelope does not match this draft")
        _attestation(approval.get("approval_reference"))
        for key, expected in (("draft_digest", digest), ("patch_digest", draft["patch_digest"]), ("base_hash", draft["base_hash"]), ("candidate_hash", draft["candidate_hash"]), ("policy_hashes", draft["policy_hashes"])):
            if approval.get(key) != expected:
                raise PatchError("approval_invalidated", f"Reviewed {key} changed; obtain approval for a new draft")
        current = _path(repo, SOURCE).read_bytes()
        for event in _events(repo).values():
            if event.get("draft_id") == draft_id and event.get("patch_digest") == draft["patch_digest"] and _sha(current) == event["after_hash"]:
                return {"status": "already_applied" if event["status"] == "committed" else "applied_audit_pending", "event_id": event["event_id"], "after_hash": event["after_hash"]}
        report = validate_draft(repo, draft_id)
        if not report["ok"]:
            raise PatchError("validation_failed", "Draft failed its final integrity gates", validation=report)
        candidate = (folder / "candidate.svg").read_bytes()
        # Re-read after validation to detect an edited candidate or approval.
        if (_sha(candidate) != approval["candidate_hash"] or _sha((folder / "draft.json").read_bytes()) != digest
                or approval_path.read_bytes() != approval_raw or _policies(repo) != approval["policy_hashes"]):
            raise PatchError("approval_invalidated", "Candidate, approval or policy changed after validation")
        event = {"event_id": _identifier("event"), "kind": "apply", "draft_id": draft_id,
                 "title": draft["request"]["title"], "reason": draft["request"]["reason"], "patch_digest": draft["patch_digest"],
                 "approval": approval, "changes": draft["changes"], "impact": draft["impact"],
                 "zone_id": draft["request"].get("zone_id"),
                 "touched_object_ids": draft["impact"]["touched_object_ids"]}
        return _commit(repo, current, candidate, event)


def rollback(repo: Path, event_id: str, approval_reference: str) -> dict:
    """Revert a durable event only while the whole current SVG equals its after hash.

    A later map edit invalidates this lease. This never performs a blind merge.
    The inverse is itself an explicitly approved, independently audited event.
    """
    reference = _attestation(approval_reference)
    repo = _repo(repo)
    with _locked(repo):
        original_event = _events(repo).get(event_id)
        if original_event is None:
            raise PatchError("event_missing", "No durable change event has that ID")
        original = _path(repo, SOURCE).read_bytes()
        if _sha(original) != original_event["after_hash"]:
            raise PatchError("rollback_lease", "Current SVG differs from that event; later edits will not be overwritten")
        candidate, inverse = original, []
        for change in reversed(original_event["changes"]):
            if _sha(candidate) != change["after_hash"]:
                raise PatchError("ledger_fragment", "Inverse stage hash differs from the durable fragment record")
            start, before, after = change["start"], change["after"].encode("utf-8"), change["before"].encode("utf-8")
            if candidate[start:start + len(before)] != before:
                raise PatchError("ledger_fragment", "Current fragment differs from the durable after fragment")
            updated = candidate[:start] + after + candidate[start + len(before):]
            if _sha(updated) != change["before_hash"]:
                raise PatchError("ledger_fragment", "Restored fragment does not reconstruct the original stage")
            inverse.append({"op": "rollback", "object_id": change["object_id"], "target": change.get("target"),
                            "start": start, "before": before.decode("utf-8"), "after": after.decode("utf-8"),
                            "before_hash": _sha(candidate), "after_hash": _sha(updated)})
            candidate = updated
        if _sha(candidate) != original_event["before_hash"]:
            raise PatchError("ledger_fragment", "Fragments did not reconstruct the original SVG")
        path = _path(repo, ".map-work/rollback/" + _identifier("candidate") + ".svg")
        _atomic(path, candidate)
        operations = [{"op": "rollback", "object_id": c["object_id"]} for c in inverse]
        report = _validate(repo, path, operations, {"operations": operations, "zone_id": original_event.get("zone_id")})
        if not report["ok"]:
            raise PatchError("validation_failed", "Rollback candidate failed current validation rules", validation=report)
        approval = {"kind": "operator_attestation", "approval_reference": reference, "approved_at": _utc(),
                    "base_hash": _sha(original), "candidate_hash": _sha(candidate), "policy_hashes": _policies(repo)}
        event = {"event_id": _identifier("event"), "kind": "rollback", "reverts_event_id": event_id,
                 "title": "Rollback: " + original_event.get("title", event_id), "reason": "Explicitly approved exact-state rollback",
                 "patch_digest": _sha(_json(inverse)), "approval": approval, "changes": inverse,
                 "zone_id": original_event.get("zone_id"),
                 "touched_object_ids": sorted({c["object_id"] for c in inverse}),
                 "impact": _impact(original, candidate, inverse, _registry(repo)),
                 "recovered_prepared_event": original_event["status"] == "prepared"}
        result = _commit(repo, original, candidate, event)
        result["reverts_event_id"] = event_id
        return result
