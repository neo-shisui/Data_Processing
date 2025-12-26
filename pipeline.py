# Pipeline:
# 1. Preprocessing: handle includes, macros, etc.
# 2. Normalization: rename variables/functions/types to generic names
# 3. Tokenization: convert source code into token sequences
import os
from preprocess import preprocess_source_code
from normalization import normalize_source_code
# from tokenization import tokenize_source_code
import argparse

def pipeline(input_file, preprocessed_file, normalized_file):
    # Step 1: Preprocessing
    preprocess_source_code(input_file, preprocessed_file)

    # Step 2: Normalization
    normalize_source_code(preprocessed_file, normalized_file)

    # Step 3: Tokenization (if needed)
    # tokenize_source_code(normalized_file, tokenized_file)
    print("[*] Pipeline completed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="C/C++ Source Code Processing Pipeline.")
    parser.add_argument("input_file", type=str, help="Path to the input C/C++ source file.")
    parser.add_argument("preprocessed_file", type=str, help="Path to the output preprocessed file.")
    parser.add_argument("normalized_file", type=str, help="Path to the output normalized file.")
    # parser.add_argument("tokenized_file", type=str, help="Path to the output tokenized file.")
    args = parser.parse_args()

    pipeline(args.input_file, args.preprocessed_file, args.normalized_file)
    # , args.tokenized_file)