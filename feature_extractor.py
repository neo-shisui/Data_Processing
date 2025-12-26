from clang.cindex import Index, CursorKind, Config
import clang.cindex as clang
import argparse

# Set libclang if needed:
# Config.set_library_file("/usr/lib/llvm-18/lib/libclang.so.1")

BLOCK_TYPES = {
    CursorKind.IF_STMT: "IF_STMT",
    CursorKind.FOR_STMT: "FOR_STMT",
    CursorKind.WHILE_STMT: "WHILE_STMT",
    CursorKind.DO_STMT: "DO_WHILE",
    CursorKind.SWITCH_STMT: "SWITCH",
    CursorKind.CXX_TRY_STMT: "TRY",
    CursorKind.CXX_CATCH_STMT: "CATCH",
    CursorKind.COMPOUND_STMT: "BLOCK",
}


def get_source(cursor):
    start, end = cursor.extent.start, cursor.extent.end
    with open(start.file.name, "r") as f:
        lines = f.readlines()

    if start.line == end.line:
        return lines[start.line-1][start.column-1:end.column-1].strip()
    else:
        seg = [lines[start.line-1][start.column-1:]]
        seg += lines[start.line:end.line-1]
        seg.append(lines[end.line-1][:end.column-1])
        return "".join(seg).strip()


# def extract_general_blocks(cursor, depth=0, blocks):
#     # blocks = []

#     for child in cursor.get_children():
#         print(child.kind, child.spelling)
#         if child.kind in BLOCK_TYPES:
#             print("  " * depth + f"[+] Found block: {BLOCK_TYPES[child.kind]} at depth {depth}")
#             block = {
#                 "type": BLOCK_TYPES[child.kind],
#                 "depth": depth,
#                 "condition": None,
#                 "body": get_source(child),
#                 "children": []
#             }

#             # Extract condition if available
#             for c in child.get_children():
#                 if c.kind in [
#                     CursorKind.PAREN_EXPR,
#                     CursorKind.BINARY_OPERATOR,
#                     CursorKind.UNARY_OPERATOR,
#                     CursorKind.CALL_EXPR,
#                     CursorKind.DECL_REF_EXPR,
#                     CursorKind.INTEGER_LITERAL
#                 ]:
#                     block["condition"] = get_source(c)
#                     break

#             # Recursive extraction
#             block["children"] = extract_general_blocks(child, depth + 1)
#             blocks.append(block)

#         else:
#             # Explore nested
#             blocks.extend(extract_general_blocks(child, depth))
#     return blocks

# Extract code block from a function
def extract_code_block(cursor, blocks):
    """
    Recursively extract code blocks from a function cursor.
    Blocks include: if, else, else-if, for, while, do-while, switch,
    try-catch, and generic compound blocks.
    Appends block info into `blocks` (which is passed from outside).
    """

    BLOCK_KINDS = {
        clang.CursorKind.IF_STMT,
        clang.CursorKind.FOR_STMT,
        clang.CursorKind.WHILE_STMT,
        clang.CursorKind.DO_STMT,
        clang.CursorKind.SWITCH_STMT,
        # clang.CursorKind.TRY_STMT,
        clang.CursorKind.CXX_TRY_STMT,
        clang.CursorKind.CXX_CATCH_STMT,
        clang.CursorKind.COMPOUND_STMT,  # { ... }
    }

    # If current cursor is a block → record it
    if cursor.kind in BLOCK_KINDS:
        block = {
            "kind": cursor.kind.name,
            "line": cursor.location.line,
            "extent": (cursor.extent.start.line, cursor.extent.end.line),
        }
        blocks.append(block)

    # Recurse into children
    for child in cursor.get_children():
        extract_code_block(child, blocks)

def process_file(path):
    index = clang.Index.create()
    tu = index.parse(
        path,
        args=[
            "-I/usr/lib/llvm-18/include",
            "-D__attribute__(x)=",
        ]
    )
    
    for cursor in tu.cursor.walk_preorder():
        if cursor.kind == CursorKind.FUNCTION_DECL and cursor.is_definition():
            print(f"\nFUNCTION: {cursor.spelling}")
            blocks = []
            extract_code_block(cursor, blocks)

            print("[*] Length of blocks extracted:", len(blocks))

            for b in blocks:
                print(b["kind"], "Lines:", b["extent"])
                # pass
                # print(f"\n=== BLOCK ({b['type']}) ===")
                # print("Depth :", b["depth"])
                # print("Condition:", b["condition"])
                # print("Code:\n", b["body"], "...")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract general code blocks from C/C++ source files.")
    parser.add_argument("input_file", type=str, help="Path to the input C/C++ source file.")
    args = parser.parse_args()

    process_file(args.input_file)

    # Read input file and print its content
    # with open(args.input_file, "r", encoding="utf8") as f:
    #     content = f.read()
    #     print("\n\n[+] Source Code Content:\n")
    #     print(content)