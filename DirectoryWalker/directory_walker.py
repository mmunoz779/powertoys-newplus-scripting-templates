import argparse
import functools
import logging
import os
import platform
import re
from pathlib import Path
from typing import Generator, Optional

from ScriptUtils import ItemType, setup_logging, walk_dir

# Setup logging for the script
logger: logging.Logger = logging.getLogger()


def replace_contents(
        item: ItemType,
        file_filter: re.Pattern = re.compile(".*"),
        search_pattern: Optional[re.Pattern] = None,
        replacement: str = "",
        verbose: bool = False,
        ) -> Optional[bool]:
    """
    Replace text content in a file based on a search pattern.

    :param item: ItemType object representing the file to process.
    :param file_filter: Regex pattern to match filenames. Only files matching this pattern will be processed.
    :param search_pattern: Regex pattern to search for in the file contents. If None, no replacement is performed.
    :param replacement: String to replace matches with. Defaults to empty string.
    :param verbose: If True, opens the file in the Fleet editor after a successful replacement.
    :return: True if a replacement was performed, False if no changes were made, None if a file didn't match filter.
    """
    result = None

    # Check if the file matches the filter pattern
    if file_filter.match(item.name) is not None:
        result = False

        # Open file for reading and writing
        try:
            with open(item.path, "r+", encoding="utf-8") as fp:
                logger.info(f"Updating {item.path}")

                # Read the current file contents
                old_contents = fp.read()

                # Perform regex substitution
                new_contents = re.sub(search_pattern, replacement, old_contents)

                # Check if any substitution was made
                if new_contents == old_contents:
                    logger.warning(f"Did not perform substitution for {item.path}")
                else:
                    # Reset to the beginning of the file and write new contents
                    fp.seek(0)
                    fp.truncate()
                    fp.write(new_contents)
                    logger.info(f"Successfully replaced {item.name}")
                    result = True

                    # Open in the Fleet editor if verbose mode is enabled
                    if verbose:
                        os.system(f'fleet "{item.path}"')
        except UnicodeDecodeError as ude:
            # Handle encoding errors for non-text files
            logger.error(f"Unicode decode error for {item.path}: {ude}")
            raise
        except IOError as ioe:
            # Handle file I/O errors
            logger.error(f"I/O error for {item.path}: {ioe}")
            raise

    return result


def main(args: argparse.Namespace = argparse.Namespace()) -> None:
    """
    Main entry point for the directory walker script.

    Walks through a directory tree and processes files by removing null bytes.

    :param args: Command-line arguments containing a path to search and verbose flag.
    """
    # Create a partial function for removing null bytes from files
    remove_null = functools.partial(
            replace_contents,
            file_filter=re.compile(r".*"),
            search_pattern=re.compile(r'\x00'),
            replacement="",
            verbose=args.verbose,
            )

    # Walk the directory tree and collect results
    walker: Generator = walk_dir(path=args.path, callback=remove_null)
    items = []
    for item in walker:
        items.append(item)

    # Log summary of processing results
    logger.info(
            f"\nDone processing:\n\treplaced {items.count(True)} items\n\t"
            f"left {items.count(False)} items unchanged\n\t"
            f"checked a total of {len(items)} items",
            )


def check_platform() -> None:
    """
    Verify platform compatibility at script startup.

    Raises OSError if the current platform is not Windows, as this script
    depends on Windows-specific features like the Fleet editor.

    :raises OSError: If the current platform is not Windows.
    """
    # Verify platform compatibility at script startup
    if platform.system() != "Windows":
        raise OSError(
                f"This script is designed for Windows platforms only. "
                f"Current platform: {platform.system()}. "
                f"The 'fleet' editor command used in verbose mode is Windows-specific.",
                )


def init() -> None:
    """
    Handles parsing command-line arguments and initializing the script if run directly.

    :return: None
    """
    # Verify platform compatibility
    check_platform()

    # Setup logging for the script
    setup_logging(Path(__file__).stem)

    # Parse command-line arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", "--path", type=str, default=".", help="Path to search for files")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")

    # Execute main function with parsed arguments
    main(args=parser.parse_args())


# Initialize the script and run if main
if __name__ == "__main__":
    init()