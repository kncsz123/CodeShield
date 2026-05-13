import os
from tree_sitter import Language, Parser

LANGUAGE_MODULES = {}
PARSERS = {}

_LANG_MAP = {
    '.py': ('tree_sitter_python', 'python'),
    '.java': ('tree_sitter_java', 'java'),
    '.js': ('tree_sitter_javascript', 'javascript'),
    '.jsx': ('tree_sitter_javascript', 'javascript'),
    '.ts': ('tree_sitter_javascript', 'javascript'),
    '.tsx': ('tree_sitter_javascript', 'javascript'),
    '.c': ('tree_sitter_c', 'c'),
    '.h': ('tree_sitter_c', 'c'),
    '.cpp': ('tree_sitter_cpp', 'cpp'),
    '.cc': ('tree_sitter_cpp', 'cpp'),
    '.cxx': ('tree_sitter_cpp', 'cpp'),
    '.hpp': ('tree_sitter_cpp', 'cpp'),
    '.go': ('tree_sitter_go', 'go'),
}

_IMPORT_TYPES = {
    'python': ['import_statement', 'import_from_statement'],
    'java': ['import_declaration', 'package_declaration'],
    'javascript': ['import_statement'],
    'c': ['preproc_include'],
    'cpp': ['preproc_include', 'using_declaration'],
    'go': ['import_declaration', 'import_spec'],
}

_CLASS_TYPES = {
    'python': ['class_definition'],
    'java': ['class_declaration', 'interface_declaration', 'enum_declaration'],
    'javascript': ['class_declaration'],
    'c': ['struct_specifier'],
    'cpp': ['class_specifier', 'struct_specifier'],
    'go': ['type_declaration'],
}

_FUNCTION_TYPES = {
    'python': ['function_definition'],
    'java': ['method_declaration', 'constructor_declaration'],
    'javascript': ['function_declaration', 'method_definition', 'arrow_function'],
    'c': ['function_definition'],
    'cpp': ['function_definition'],
    'go': ['function_declaration', 'method_declaration'],
}

_CALL_TYPES = {
    'python': ['call'],
    'java': ['method_invocation'],
    'javascript': ['call_expression'],
    'c': ['call_expression'],
    'cpp': ['call_expression'],
    'go': ['call_expression'],
}


def _load_parser(lang_key):
    if lang_key in PARSERS:
        return PARSERS[lang_key]
    module_name, _ = None, None
    for ext, (mod, key) in _LANG_MAP.items():
        if key == lang_key:
            module_name = mod
            break
    if not module_name:
        return None
    try:
        mod = __import__(module_name)
        language = Language(mod.language())
        try:
            p = Parser(language)
        except TypeError:
            p = Parser()
            if hasattr(p, 'set_language'):
                p.set_language(language)
            else:
                p.language = language
        PARSERS[lang_key] = p
        return p
    except Exception as e:
        print(f"Warning: Failed to load tree-sitter parser for {lang_key}: {e}")
        PARSERS[lang_key] = None
        return None


def _get_lang_key(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    entry = _LANG_MAP.get(ext)
    if entry:
        return entry[1]
    return None


def _get_parser_for_file(file_path):
    lang_key = _get_lang_key(file_path)
    if not lang_key:
        return None, None
    return _load_parser(lang_key), lang_key


for ext, (mod, key) in _LANG_MAP.items():
    _load_parser(key)

_default_parser = PARSERS.get('python')


class TreeSitterUtil:
    @staticmethod
    def _get_text(node, code_bytes):
        if node is None:
            return ""
        return code_bytes[node.start_byte:node.end_byte].decode('utf-8', errors='replace')

    @staticmethod
    def parse_code(code_content: str, file_path: str = ""):
        lang_key = _get_lang_key(file_path) if file_path else 'python'
        if not lang_key:
            lang_key = 'python'
        active_parser = PARSERS.get(lang_key) or _default_parser
        if not active_parser:
            raise RuntimeError("Tree-sitter parser is not initialized.")

        code_bytes = bytes(code_content, "utf8")
        tree = active_parser.parse(code_bytes)
        root_node = tree.root_node

        structures = {"classes": [], "functions": [], "imports": []}

        import_types = set(_IMPORT_TYPES.get(lang_key, []))
        class_types = set(_CLASS_TYPES.get(lang_key, []))
        function_types = set(_FUNCTION_TYPES.get(lang_key, []))
        call_types = set(_CALL_TYPES.get(lang_key, []))

        def _extract_name(node):
            name_node = node.child_by_field_name('name')
            if name_node:
                return TreeSitterUtil._get_text(name_node, code_bytes)
            for child in node.children:
                if child.type == 'identifier' or child.type == 'type_identifier':
                    return TreeSitterUtil._get_text(child, code_bytes)
            return ""

        def _extract_bases(node):
            bases = []
            super_node = (node.child_by_field_name('superclasses')
                          or node.child_by_field_name('superclass')
                          or node.child_by_field_name('interfaces'))
            if super_node:
                for child in super_node.children:
                    if child.type in ('identifier', 'type_identifier', 'dotted_name', 'scoped_identifier'):
                        bases.append(TreeSitterUtil._get_text(child, code_bytes))
            if lang_key == 'java':
                for child in node.children:
                    if child.type == 'superclass':
                        for sc in child.children:
                            if sc.type in ('identifier', 'type_identifier', 'scoped_type_identifier'):
                                bases.append(TreeSitterUtil._get_text(sc, code_bytes))
                    elif child.type == 'super_interfaces':
                        for sc in child.children:
                            if sc.type in ('identifier', 'type_identifier', 'type_list'):
                                bases.append(TreeSitterUtil._get_text(sc, code_bytes))
            return bases

        def _extract_params(node):
            params_node = (node.child_by_field_name('parameters')
                           or node.child_by_field_name('formal_parameters'))
            if not params_node:
                return []
            params = []
            for child in params_node.children:
                if child.type in ('identifier', 'formal_parameter', 'parameter',
                                  'parameter_declaration', 'typed_parameter',
                                  'typed_default_parameter'):
                    name = child.child_by_field_name('name')
                    if name:
                        params.append(TreeSitterUtil._get_text(name, code_bytes))
                    elif child.type == 'identifier':
                        params.append(TreeSitterUtil._get_text(child, code_bytes))
            return params

        def _extract_call_name(node):
            func_node = node.child_by_field_name('function') or node.child_by_field_name('name')
            if func_node:
                return TreeSitterUtil._get_text(func_node, code_bytes)
            for child in node.children:
                if child.type in ('identifier', 'field_expression', 'member_expression',
                                  'field_access', 'method_invocation', 'selector_expression'):
                    return TreeSitterUtil._get_text(child, code_bytes)
            return None

        def traverse(node, current_class=None, current_function=None):
            if node.type in import_types:
                stmt_text = TreeSitterUtil._get_text(node, code_bytes)
                if lang_key == 'python':
                    if node.type == 'import_statement':
                        for child in node.children:
                            if child.type in ('dotted_name', 'aliased_import'):
                                structures["imports"].append({
                                    "type": "import",
                                    "statement": TreeSitterUtil._get_text(child, code_bytes)
                                })
                    elif node.type == 'import_from_statement':
                        module_name_node = node.child_by_field_name('module_name')
                        module_name = TreeSitterUtil._get_text(module_name_node, code_bytes)
                        structures["imports"].append({
                            "type": "from_import",
                            "module": module_name,
                            "statement": stmt_text
                        })
                else:
                    module_name = stmt_text.replace('import ', '').replace('package ', '').replace('#include ', '').replace('using ', '').strip().rstrip(';').strip('"').strip('<').rstrip('>')
                    structures["imports"].append({
                        "type": "from_import",
                        "module": module_name,
                        "statement": stmt_text.strip()
                    })
                return

            if node.type in class_types:
                class_name = _extract_name(node)
                if class_name:
                    bases = _extract_bases(node)
                    structures["classes"].append({
                        "name": class_name,
                        "bases": bases,
                        "start_point": node.start_point[0],
                        "end_point": node.end_point[0]
                    })
                    for child in node.children:
                        traverse(child, current_class=class_name, current_function=current_function)
                    return

            if node.type in function_types:
                func_name = _extract_name(node)
                if func_name:
                    params = _extract_params(node)
                    func_info = {
                        "name": func_name,
                        "class_name": current_class,
                        "params": params,
                        "calls": [],
                        "start_point": node.start_point[0],
                        "end_point": node.end_point[0]
                    }
                    structures["functions"].append(func_info)
                    for child in node.children:
                        traverse(child, current_class, current_function=func_info)
                    return

            if node.type in call_types:
                call_target = _extract_call_name(node)
                if call_target and current_function is not None:
                    if call_target not in current_function["calls"]:
                        current_function["calls"].append(call_target)

            for child in node.children:
                traverse(child, current_class, current_function)

        traverse(root_node)
        return structures

    @staticmethod
    def chunk_code_semantically(code_content: str, max_lines=100, file_path: str = ""):
        lang_key = _get_lang_key(file_path) if file_path else 'python'
        active_parser = PARSERS.get(lang_key) or _default_parser if lang_key else _default_parser
        if not active_parser:
            lines = code_content.split('\n')
            return ['\n'.join(lines[i:i + max_lines]) for i in range(0, len(lines), max_lines)]

        code_bytes = bytes(code_content, "utf8")
        tree = active_parser.parse(code_bytes)

        chunks = []
        current_chunk = []
        current_lines = 0

        for node in tree.root_node.children:
            node_text = TreeSitterUtil._get_text(node, code_bytes)
            node_line_count = node.end_point[0] - node.start_point[0] + 1

            if node_line_count > max_lines:
                if current_chunk:
                    chunks.append('\n'.join(current_chunk))
                    current_chunk = []
                    current_lines = 0
                chunks.append(node_text)
                continue

            if current_lines + node_line_count > max_lines:
                chunks.append('\n'.join(current_chunk))
                current_chunk = [node_text]
                current_lines = node_line_count
            else:
                current_chunk.append(node_text)
                current_lines += node_line_count

        if current_chunk:
            chunks.append('\n'.join(current_chunk))

        return chunks
