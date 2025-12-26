import os
import argparse
import subprocess

def run_clang_preprocess_linux(input_file, output_file):
    """Preprocess using clang -E -P."""
    try:
        res = subprocess.run(
            [
                "clang", "-E", "-P",
                "-include", "Preprocess/pch.h",
                "-isystem", "Preprocess/include/x86_64-linux-gnu",
                "-isystem", "Preprocess/include/linux",
                input_file,
                "-o", output_file
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
            text=True
        )
    except subprocess.CalledProcessError as e:
        print("Error during preprocessing:", e.stderr)
        raise   

def run_clang_preprocess_windows(input_file, output_file):
    """Preprocess using clang -E -P on Windows."""
    try:
        res = subprocess.run(
            [
                "clang", "-E", "-P",
                "-D_WIN32",
                "-include", "Preprocess/pch.h",
                input_file,
                "-o", output_file
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
            text=True
        )
    except subprocess.CalledProcessError as e:
        print("Error during preprocessing:", e.stderr)
        raise

# Input: File C/C++ source code
# Output : Preprocessed source code with comments removed and macros expanded
# Syntax: clang -E -P

def preprocess_source_code(input_file, output_file, os_type="linux"):
    print("[*] Preprocessing source code...")
    print("  [+] Input File: ", input_file)

    if os_type == "linux":
        run_clang_preprocess_linux(input_file, output_file)
    elif os_type == "windows":
        run_clang_preprocess_windows(input_file, output_file)
    else:
        raise ValueError("Unsupported OS type for preprocessing.")

    print("  [+] Output is saved to: ", output_file)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Preprocess C/C++ source files.")
    parser.add_argument("input_file", type=str, help="Path to the input C/C++ source file.")
    parser.add_argument("output_file", type=str, help="Path to the output preprocessed file.")
    args = parser.parse_args()

    preprocess_source_code(args.input_file, args.output_file)